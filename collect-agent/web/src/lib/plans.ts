/** מנהל 334: כרטיס «הסדרי תשלומים» — אחרי שבעל העסק אישר הסדר, הוא נעלם מהמסך (רק `proposed` הוצג), וגם הסדר
 *  שהוחמץ (332) נראה רק בכרטיס חד-פעמי. טהור: בלי React/רשת — נבדק ב-tests/lib.check.ts. */
import { draftQueuedAge, queueReasonText } from './draftQueue.ts';
export type PlanProgress = {
  total_agorot: number; paid_agorot: number; open_agorot: number; done: number; count: number;
  next: { n: number; due: string; amount_agorot: number } | null;
  /** מבקר 185 🔴: מטבע ההסדר (חסר ⇒ ILS, תאימות לשרת ישן) */
  currency?: string;
};
export type PlanRow = {
  id: number; status: string; progress?: PlanProgress | null; currency?: string;
  /** מנהל 447 (מבקר 273🟡): ההסדר אושר אבל ההצעה עדיין בתור (שירות עצור / מחוץ לחלון / עצירת שחזור) */
  offer_queued?: boolean; queued_reason?: string;
  /** מנהל 450: בתור מאז (YYYY-MM-DD) + ימים שלמים עד ביטול. חסר בשרת ישן. */
  queued_since?: string | null; queued_days_left?: number | null;
  /** מנהל 608 (מבקר 394 · HHHHH): installments פגום ב-DB (599) ⇒ progress=null. חסר בשרת ישן. */
  corrupt?: boolean;
  /** מנהל 686: הסדר שהוחמץ והתזכורות **לא** חזרו — הלקוח הוסר / מושהה (או במחלוקת) / הבטיח מועד. חסר ⇒ חזרו. */
  reminders_held?: string;
};

export type PlanTone = 'good' | 'warn' | 'done';
/** תג מצב. רק המצבים שמוצגים בכרטיס; `proposed` (ב«דורש טיפול»), `superseded`/`rejected`/אחר ⇒ null. */
export const PLAN_BADGE: Record<string, { label: string; tone: PlanTone; hint: string }> = {
  approved: { label: 'פעיל', tone: 'good', hint: 'גבי לא שולח תזכורות על החוב הזה כל עוד משלמים לפי הלוח' },
  missed: { label: 'תשלום לא התקבל', tone: 'warn', hint: 'התזכורות הרגילות חזרו — ממתינות לאישורכם' },
  completed: { label: 'הושלם', tone: 'done', hint: 'כל התשלומים בהסדר התקבלו' },
};
export const planBadge = (status: string) => PLAN_BADGE[status] ?? null;
/** מנהל 686: הרמז של «הוחמץ» הבטיח «התזכורות הרגילות חזרו» גם כשכרטיס plan_missed של אותו לקוח אמר «לא חוזרות»
 *  (מחלוקת / «שילמתי» / סימון רגיש / הסרה). ערך לא מוכר משרת חדש ⇒ הנוסח הזהיר («paused»). */
export const MISSED_HELD_HINT: Record<string, string> = {
  opted_out: 'הלקוח ביקש הסרה — לא נשלחות אליו תזכורות',
  promise: 'הלקוח הבטיח מועד תשלום — התזכורות עצורות עד אז, ואז חוזרות לאישורכם',
  paused: 'ללקוח יש השהיה נוספת — התזכורות לא חוזרות עד שתבדקו ותחדשו אותן',
  /** מנהל 687 (מבקר 442): הסולם מוצה — אין מה שיחזור. */
  exhausted: 'כל התזכורות על החוב הזה כבר נשלחו — גבי לא ישלח נוספות; אפשר להציע הסדר חדש',
};

/** גבי עיצוב 23.12 (מנהל 686 → מעצב): הרמז «לא חוזרות עד שתבדקו ותחדשו» היה טקסט אפור בלבד, בלי דרך לשם.
 *  עכשיו שורת ההסדר מקבלת גלולות כמו כרטיסי «דורש טיפול»: 📜 יומן הלקוח/ה תמיד, ו-⏸️ «לחידוש התזכורות» רק כשיש
 *  מה לחדש. בלי חידוש: הסרה (לא מחדשים מי שביקש/ה הסרה), הבטחה (חוזרות לבד במועד), סולם שמוצה (אין מה שיחזור). */
export const HELD_NO_RESUME: readonly string[] = ['opted_out', 'promise', 'exhausted'];
export const HELD_RESUME_LABEL = 'לחידוש התזכורות';
export const HELD_AUDIT_LABEL = 'יומן הלקוח/ה';
export function heldActions(p: Pick<PlanRow, 'status' | 'reminders_held'>): { resume: boolean; audit: boolean } | null {
  if (p.status !== 'missed' || !p.reminders_held) return null;
  return { resume: !HELD_NO_RESUME.includes(p.reminders_held), audit: true };
}

/** מנהל 447 (מבקר 273🟡): הסדר שההצעה שלו בתור — לא «פעיל»: ללקוח עוד לא נשלח דבר, ואם תחכה יותר מ-4 ימים
 *  היא תבוטל (inbox._withdraw_if_stale) וההסדר ייעלם מהלוח. */
export function planBadgeFor(p: Pick<PlanRow, 'status' | 'offer_queued' | 'queued_reason' | 'queued_since' | 'queued_days_left' | 'corrupt' | 'reminders_held'>) {
  if (p.corrupt) return PLAN_CORRUPT_BADGE;
  if (p.status === 'approved' && p.offer_queued) {
    return { label: '⏳ ההצעה טרם נשלחה', tone: 'warn' as PlanTone,
      hint: `ללקוח עוד לא נשלח דבר. ההצעה ${queueReasonText(p.queued_reason)}. `
        + (draftQueuedAge(p, 'plan') ?? 'אם תחכה יותר מ-4 ימים, היא תבוטל ותצטרכו לאשר הצעה חדשה.') };
  }
  if (p.status === 'missed' && p.reminders_held) {
    return { ...PLAN_BADGE.missed, hint: MISSED_HELD_HINT[p.reminders_held] ?? MISSED_HELD_HINT.paused };
  }
  return planBadge(p.status);
}

/** מנהל 608 (מבקר 394 · HHHHH): הסדר שהנתונים השמורים שלו פגומים — אי אפשר להציג התקדמות, אבל הוא לא נעלם. */
export const PLAN_CORRUPT_BADGE = {
  label: '⚠ נתונים פגומים', tone: 'warn' as PlanTone,
  hint: 'פרטי ההסדר השמורים פגומים, ולכן גבי לא יכול להציג אותו או לעקוב אחרי התשלומים. פנו לתמיכה.',
};
/** הצעת פריסה פגומה (`proposed` + corrupt): אין לוח תשלומים להציג, והשרת ידחה אישור (603) ⇒ הכפתור כבוי. */
export const PLAN_OFFER_CORRUPT = 'נתוני ההצעה פגומים — אי אפשר לאשר אותה. אם הלקוח עדיין מבקש פריסה, תיווצר הצעה חדשה.';

const ORDER: Record<string, number> = { missed: 0, approved: 1, completed: 2 };
/** מה מוצג: פגומים (שאינם «הושלם») ראשונים, אחריהם הוחמצו, פעילים לפי מועד התשלום הבא, ובסוף עד `doneCap` שהושלמו
 *  (החדשים). שורה בלי progress מוצגת רק כשהשרת סימן אותה `corrupt` (שרת ישן בלי progress ⇒ לא מוצג). */
export function plansVisible<T extends PlanRow>(plans: readonly T[], doneCap = 3): T[] {
  const shown = plans.filter(p => p.status in ORDER && (p.progress || p.corrupt === true));
  const done = shown.filter(p => p.status === 'completed').sort((a, b) => b.id - a.id).slice(0, doneCap);
  const rank = (p: T) => (p.progress ? ORDER[p.status] : -1);
  const rest = shown.filter(p => p.status !== 'completed').sort((a, b) =>
    rank(a) - rank(b) || (a.progress?.next?.due ?? '9').localeCompare(b.progress?.next?.due ?? '9') || a.id - b.id);
  return [...rest, ...done];
}

/** אחוז ששולם (0–100, מעוגל מטה — «100%» רק כששולם הכול). */
export function paidPct(p: PlanProgress): number {
  if (p.total_agorot <= 0) return 0;
  return Math.max(0, Math.min(100, Math.floor((p.paid_agorot * 100) / p.total_agorot)));
}

const dmy = (iso: string) => iso.split('-').reverse().join('.');
/** שורת «הבא»: מה התשלום הבא ומתי; באיחור — כמה ימים. */
export function nextLine(p: PlanProgress, today: string, fmt: (ils: number) => string): string {
  if (!p.next) return 'כל התשלומים התקבלו';
  const late = Math.round((Date.parse(`${today}T12:00:00`) - Date.parse(`${p.next.due}T12:00:00`)) / 86_400_000);
  const base = `תשלום ${p.next.n} מתוך ${p.count} · ${fmt(p.next.amount_agorot / 100)} · ${dmy(p.next.due)}`;
  return late > 0 ? `${base} (באיחור של ${late} ימים)` : base;
}
