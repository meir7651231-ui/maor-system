// מסך ההגדרות מול השרת (GET/PUT /settings, חוזה DESIGN.md §3ב). טהור — נבדק ב-tests.
import type { SourceSystem } from './domain.ts';
import { cpLen } from './textLength.ts';
import type { Me } from '../api.ts';
export type PayProvider = 'greeninvoice' | 'meshulam' | 'bit';
export type { SourceSystem };
export const RIVHIT_NOTE = 'סנכרון אוטומטי בתשלום נוסף לרווחית, או ייבוא קובץ';
export const EZCOUNT_NOTE = 'ייבוא קובץ בלבד';
/** הסבר גלוי מתחת לבחירה (ה-note הוא רק title — לא נראה במגע). */
export const SOURCE_EXPLAIN: Partial<Record<SourceSystem, string>> = {
  rivhit: 'ℹ️ ברווחית החיבור האוטומטי הוא תוסף בתשלום לספק (לפי המחירון של רווחית, נכון ל-12.2026: ₪199 + מע״מ לחודש). בלי התוסף — מייבאים קובץ CSV (למטה).',
  ezcount: 'ל-EZcount אין דרך שמאפשרת לגבי לקרוא חשבוניות פתוחות (לפי התיעוד הרשמי שלהם), ולכן אין סנכרון אוטומטי. מייבאים קובץ CSV (למטה).',
};
/** גבי עיצוב 21.12 (גבי בדיקות 20.12 🟠, Grok): מקור שעובד רק בייבוא קובץ ⇒ קופסת הסטטוס כמו CSV — בלי 🔌, בלי
 *  «לא מחובר / יתעדכן אחרי שמירה» ובלי «מפתח… בגרסה הבאה» (הבטחה לחיבור שלא יגיע, market.md §2.7). */
export const FILE_ONLY_SOURCES: readonly SourceSystem[] = ['ezcount'];
export const isFileOnlySource = (k: SourceSystem | undefined) => !!k && FILE_ONLY_SOURCES.includes(k);
export const FILE_ONLY_HEAD = 'ייבוא קובץ CSV בלבד';
export const CONFIRM_OPEN_LINE = 'לפני כל תזכורת תתבקשו לאשר שהסכום עדיין פתוח.';
export const CSV_CONFIRM_LINE = `אין סנכרון אוטומטי, ולכן ${CONFIRM_OPEN_LINE}`;
export const SOURCE_SYSTEMS: { key: SourceSystem; label: string; note: string }[] = [
  { key: 'greeninvoice', label: 'חשבונית ירוקה (morning)', note: 'מומלץ · סנכרון אוטומטי' },
  { key: 'icount', label: 'iCount', note: 'סנכרון אוטומטי' },
  // גבי עיצוב 20.12 (שיווק edcae939 · market.md §2.6–§2.7): רווחית — החיבור האוטומטי הוא תוסף בתשלום לספק (₪199 + מע״מ
  // לחודש); EZcount — אין להם דרך לקרוא חשבוניות פתוחות (נשלל סופית בתיעוד הרשמי). נעול ב-tests/source-labels.check.ts.
  // literal (לא קבוע): tests/test_marketing_sources.py קורא את התוויות ב-regex מהמקור
  { key: 'rivhit', label: 'רווחית', note: 'סנכרון אוטומטי בתשלום נוסף לרווחית, או ייבוא קובץ' },
  { key: 'ezcount', label: 'EZcount', note: 'ייבוא קובץ בלבד' },
  { key: 'csv', label: 'קובץ CSV', note: 'ייבוא ידני' },
];
export const sourceLabel = (k: SourceSystem | undefined) => SOURCE_SYSTEMS.find(x => x.key === k)?.label ?? 'חשבונית ירוקה (morning)';
/** מנהל 506 (עיצוב, פתוח מאז 492): הודעת מעבר מקור — **לפני** השמירה, כמה חשבוניות פתוחות יושפעו ומה יקרה להן
 *  (492 API⇒CSV: עוברות לקובץ ותזכורות ממתינות לאישור · 493/495 ⇒ API: נבדקות מול המקור החדש, מה שלא נמצא נשאר
 *  פתוח ומסומן — שום דבר לא נסגר לבד). אין מעבר / אין ספירה מהשרת / 0 ⇒ null (בלי הודעה). טהור. */
export function sourceSwitchNotice(from: SourceSystem, to: SourceSystem, preview: Partial<Record<SourceSystem, number>> | undefined): string | null {
  if (from === to || !preview) return null;
  const n = preview[to];
  if (!n || n <= 0) return null;
  const many = n === 1 ? 'חשבונית פתוחה אחת' : `${n} חשבוניות פתוחות`;
  const prev = from === 'csv' ? 'מהקובץ' : `מ${/^[A-Za-z]/.test(sourceLabel(from)) ? '-' : ''}${sourceLabel(from)}`;
  if (to === 'csv') {
    return `${many} ${prev} ${n === 1 ? 'תעבור' : 'יעברו'} לניהול דרך הקובץ. תזכורות ${n === 1 ? 'עליה ימתינו לאישורכם עד שתופיע' : 'עליהן ימתינו לאישורכם עד שיופיעו'} בקובץ שתעלו, או עד שתסמנו «שולם». שום חשבונית לא תיסגר לבד.`;
  }
  const lbl = sourceLabel(to);
  const to_ = `${/^[A-Za-z]/.test(lbl) ? '-' : ''}${lbl}`;
  return `${many} שלא ${n === 1 ? 'הגיעה' : 'הגיעו'} מ${to_} ${n === 1 ? 'תיבדק' : 'ייבדקו'} מול ${lbl} בסנכרון הראשון. מה שלא יימצא שם יישאר פתוח, יסומן לבדיקה, ותזכורות עליו יחזרו לאישורכם. שום חשבונית לא תיסגר לבד.`;
}
/** מנהל 488 (מבקר 305🟡 I): כותרת המשנה במסך החשבוניות — לפי מקור העסק, לא «חשבונית ירוקה» קבוע.
 *  עסק CSV (או מקור ‎type=csv‎ אחרי ייבוא בלי API) ⇒ «מיובא מקובץ CSV»; מערכת API ⇒ «מסונכרן מ<המערכת>».
 *  בדמו ⇒ נוסח הדמו הקודם (ביט-זהה). חי בלי הגדרות מהשרת (sys חסר) ⇒ חשבונית ירוקה, כמו `sourceLabel`. טהור. */
export function invoicesSourceLine(live: boolean, sys: SourceSystem | undefined, type?: 'api' | 'csv'): string {
  if (!live) return 'מסונכרן מחשבונית ירוקה (דמו)';
  if (sys === 'csv' || type === 'csv') return 'מיובא מקובץ CSV — מתעדכן כשמעלים קובץ חדש';
  const label = sys === 'greeninvoice' || sys === undefined ? 'חשבונית ירוקה' : sourceLabel(sys);
  return `מסונכרן ${/^[A-Za-z]/.test(label) ? 'מ-' : 'מ'}${label} (sandbox מדומה)`;   // «מ-iCount», «מרווחית»
}
export interface DesignSettings {
  business_name: string; owner_name: string; vat_id: string; reply_email: string;
  /** גבי עיצוב 25.12 (Grok · H10 R5; שרת: חיבורים §37 `33af809a`): `sender_verified` — האם השם הנוכחי הוא השם שספק
   *  ה-SMS אישר. לא מאומת ⇒ מייל במקום SMS, ובלי מייל התזכורת ממתינה. החלפת שם מבטלת את האימות. שרת ישן ⇒ חסר ⇒ בלי תגית. */
  sms: { primary: string; backup: string; sender: string; sender_verified?: boolean;
    /** גבי עיצוב 28.12 (הכרעת Grok: מאומת / ממתין / נכשל; שרת: `fd6a9ee3`, team/spec-sms-sender-status.md): מקור הסטטוס.
     *  `"failed"` מגיע **יחד עם** `sender_verified:true` (השם סומן מאומת והספק דחה אותו) ⇒ הסטטוס גובר על הבוליאני.
     *  חסר (שרת ישן) ⇒ נופלים ל-`sender_verified` כמו קודם. */
    sender_status?: string };
  pay: { provider: PayProvider; page_url: string; is_mock?: boolean };
  source: {
    type: 'api' | 'csv'; api_connected: boolean;
    // מהשרת (DESIGN.md §3ב). אופציונלי — שרת ישן בלי הבחירה ⇒ חשבונית ירוקה
    system?: SourceSystem; system_label?: string; docs_verified?: string;
    secrets?: Record<string, 'set' | 'missing'>; key_intake?: string;
    /** מנהל 506: כמה חשבוניות פתוחות יושפעו ממעבר לכל מקור אחר (ספירה בלבד). שרת ישן ⇒ חסר ⇒ בלי הודעה. */
    switch_preview?: Partial<Record<SourceSystem, number>>;
  };
  cadence_days: number[];
  rules: { max_reminders: number; window: string; friday_and_holiday_eve?: string; approval: string };
  pricing?: { month_ils: number; year_ils: number; trial_days: number; card_required: boolean };
  /** מנהל 565: מקור השם (manual/greeninvoice/default) ושער האישור החד-פעמי לשם שסומן כפרסומי. שרת ישן ⇒ חסר. */
  business_name_source?: string;
  business_name_promo?: { needs_ack: boolean; acked: { name: string; by: string; at: string } | null; explain: string };
  /** מנהל 606: הגדרות שמורות שנפגמו ואופסו לברירת המחדל (מפתחות). חסר כשאין / בשרת ישן. */
  corrupt_settings?: string[];
}
/** מנהל 609 (מבקר 395 · JJJJJ): שמות עבריים להגדרות שהשרת עלול לאפס (settings_api.EDITABLE + holidays). */
export const SETTING_LABEL: Record<string, string> = {
  business_name: 'שם העסק', sms_sender_id: 'שם השולח ב-SMS', payment_provider: 'ספק התשלום',
  payment_link: 'קישור התשלום', email_reply_to: 'כתובת התשובה (Reply-To)', extra_holidays: 'ימי חג נוספים',
  holidays: 'ימי חג נוספים', sms_two_way: 'תשובות ב-SMS', owner_name: 'שם בעל העסק', vat_id: 'מספר עוסק/ח.פ.',
  source_system: 'מקור הנתונים',
};
/** מנהל 609: 606 איפס הגדרה פגומה לברירת המחדל בשקט מבחינת המסך ⇒ הודעה גלויה. אין ⇒ null. */
export function corruptSettingsText(keys: readonly string[] | undefined | null): string | null {
  const names = [...new Set((keys ?? []).map(k => SETTING_LABEL[k] ?? k))];
  if (!names.length) return null;
  const head = names.length === 1 ? 'הגדרה שמורה אחת נפגמה ואופסה' : `${names.length} הגדרות שמורות נפגמו ואופסו`;
  return `${head} לברירת המחדל: ${names.join(', ')}. בדקו את הערכים למטה ושמרו אותם מחדש.`;
}
/** מנהל 565: השרת דחה שם שסומן כפרסומי וממתין לאישור חד-פעמי (לא חסימה). */
export const PROMO_ACK_FIELD = 'business_name_promo_ack';
/** מנהל 574: ההודעה הקצרה ליד «שמירה» כשהשרת דורש אישור לשם (במקום ההסבר המלא עם שם השדה הטכני). */
export const PROMO_ACK_ERR = 'שם העסק צריך אישור חד-פעמי — סמנו «זה השם האמיתי של העסק» בתיבה למעלה ושמרו שוב';
export const needsPromoAck = (s: DesignSettings | null, err: string | null) =>
  !!s?.business_name_promo?.needs_ack || !!err?.includes(PROMO_ACK_FIELD) || !!err?.includes(PROMO_ACK_ERR);
export interface SettingsForm {
  business_name: string; owner_name: string; vat_id: string; reply_email: string;
  sender: string; pay_provider: PayProvider; pay_url: string;
  source_system: SourceSystem;
}
/** מבקר 194: שדות הטופס שרק בעל העסק משנה. השרת (service._OWNER_ONLY_LABELS, d081d0d2) דוחה 403 על כל אחד מהם
 *  — וגם על כל השמירה. כרגע זה כל שדות הטופס; ייבוא CSV וחגים נשארים לעובד/ת. */
export const OWNER_ONLY_FIELDS: readonly (keyof SettingsForm)[] = [
  'business_name', 'owner_name', 'vat_id', 'reply_email', 'sender', 'pay_provider', 'pay_url', 'source_system',
];
/** עובד/ת מחובר/ת שאינו/ה בעל העסק ⇒ השדות נעולים במסך. me=null (מוק/לפני טעינה) ⇒ לא נועלים; השרת אוכף. */
export const settingsOwnerOnly = (me: Me | null) => me?.kind === 'user' && me.owner !== true;
/** שדה נעול לעובד/ת? */
export const fieldLocked = (me: Me | null, k: keyof SettingsForm) => settingsOwnerOnly(me) && OWNER_ONLY_FIELDS.includes(k);
export const toForm = (s: DesignSettings): SettingsForm => ({
  business_name: s.business_name ?? '', owner_name: s.owner_name ?? '', vat_id: s.vat_id ?? '', reply_email: s.reply_email ?? '',
  sender: s.sms?.sender ?? '', pay_provider: s.pay?.provider ?? 'greeninvoice', pay_url: s.pay?.page_url ?? '',
  source_system: s.source?.system ?? 'greeninvoice',
});

/** הפעלה 144: ההגדרות נטענו מחדש מהשרת בזמן שהטופס פתוח (ייבוא CSV, שינוי מלשונית אחרת, רענון רקע).
 *  שדה שהמשתמש לא נגע בו (שווה למקור) מקבל את ערך השרת; שדה שנערך נשאר כמו שהוקלד. המקור החדש = השרת,
 *  ולכן השמירה שולחת רק את מה שהמשתמש שינה. טופס שלא נערך ⇒ מתרענן כולו. טהור. */
export function mergeServerForm(orig: SettingsForm, f: SettingsForm, server: SettingsForm): { orig: SettingsForm; f: SettingsForm } {
  const out: Record<string, unknown> = { ...server };
  for (const k of Object.keys(server) as (keyof SettingsForm)[]) if (f[k] !== orig[k]) out[k] = f[k];
  return { orig: server, f: out as unknown as SettingsForm };
}

/** הפעלה 145: 401 באמצע עריכת ההגדרות מעביר למסך הכניסה, ומה שהוקלד אבד. עכשיו השדות שנערכו נשמרים
 *  בזיכרון הלשונית בלבד (לא ב-storage, נעלמים ברענון הדף) ומוחזרים לטופס אחרי כניסה מחדש.
 *  keep נדלק רק כשהסשן פג (store.dropSession עם הסבר); יציאה יזומה או מעבר מסך רגיל מוחקים את הטיוטה. */
export const settingsDraft: { value: Partial<SettingsForm> | null; keep: boolean; owner: string | null } = { value: null, keep: false, owner: null };
/** הפעלה 146: הטיוטה שייכת למי שהקליד אותה (`owner` = המזהה מ-/auth/me). אחרי סשן שפג היא מוחזרת רק אם
 *  אותו משתמש נכנס שוב; עובד אחר של אותו עסק באותה לשונית לא מקבל אותה. זהות לא ידועה (בזמן ההקלדה או
 *  בכניסה) ⇒ לא מחזירים. טהור. */
export function draftFor(d: { value: Partial<SettingsForm> | null; keep: boolean; owner: string | null }, actor: string | null | undefined): Partial<SettingsForm> | null {
  return d.keep && d.value && d.owner && actor && d.owner === actor ? d.value : null;
}
const FORM_KEYS = ['business_name', 'owner_name', 'vat_id', 'reply_email', 'sender', 'pay_provider', 'pay_url', 'source_system'] as const;
/** השדות שהמשתמש שינה מול המקור; null כשאין שינוי. טהור. */
export function formDiff(orig: SettingsForm, f: SettingsForm): Partial<SettingsForm> | null {
  const out: Record<string, unknown> = {};
  for (const k of FORM_KEYS) if (f[k] !== orig[k]) out[k] = f[k];
  return Object.keys(out).length ? out as Partial<SettingsForm> : null;
}
/** טופס השרת + השדות מהטיוטה. רק מפתחות מוכרים עם ערך מחרוזת; המקור נשאר השרת ⇒ השדות מסומנים כלא שמורים. טהור. */
export function restoreDraft(server: SettingsForm, draft: Partial<SettingsForm> | null): SettingsForm {
  const out: Record<string, unknown> = { ...server };
  for (const k of FORM_KEYS) { const v = draft?.[k]; if (typeof v === 'string') out[k] = v; }
  return out as unknown as SettingsForm;
}

/** רק מה שהשתנה — PUT חלקי. שדות קבועים (rules/cadence/pricing) לעולם לא נשלחים.
 *  ממקור החשבוניות נשלחת רק הבחירה (`source.system`) ורק כשהשתנתה — לעולם לא מפתח/סוד. */
export function diffPatch(a: SettingsForm, b: SettingsForm): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const k of ['business_name', 'owner_name', 'vat_id', 'reply_email'] as const) if (a[k] !== b[k]) out[k] = b[k].trim();
  if (a.sender !== b.sender) out.sms = { sender: b.sender.trim() };
  const pay: Record<string, string> = {};
  if (a.pay_provider !== b.pay_provider) pay.provider = b.pay_provider;
  if (a.pay_url !== b.pay_url || (a.pay_provider !== b.pay_provider)) pay.page_url = b.pay_url.trim();
  if (Object.keys(pay).length) out.pay = pay;
  if (a.source_system !== b.source_system) out.source = { system: b.source_system };
  return out;
}

/** אותם כללים כמו השרת (app/settings_api.py SettingsIn) — כדי שהמשתמש יראה שגיאה לפני השליחה. */
export function validate(f: SettingsForm): Partial<Record<keyof SettingsForm, string>> {
  const e: Partial<Record<keyof SettingsForm, string>> = {};
  const name = f.business_name.trim();
  if (cpLen(name) < 2 || cpLen(name) > 40) e.business_name = '2–40 תווים';   // code points, כמו SettingsIn
  else if (/[<>{}\\]|https?:\/\//.test(name)) e.business_name = 'בלי קישורים או תווים מיוחדים';
  if (f.owner_name && (cpLen(f.owner_name.trim()) < 2 || /[<>{}\\]|https?:\/\//.test(f.owner_name))) e.owner_name = 'שם לא תקין';
  if (f.vat_id && !vatOk(f.vat_id)) e.vat_id = '9 ספרות עם ספרת ביקורת תקינה';
  if (f.reply_email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.reply_email)) e.reply_email = 'כתובת מייל לא תקינה';
  if (!/^[A-Za-z0-9]{1,11}$/.test(f.sender)) e.sender = 'עד 11 אותיות לועזיות/ספרות, בלי רווחים';
  if (f.pay_url && !/^https:\/\/\S+$/.test(f.pay_url)) e.pay_url = 'כתובת https מלאה';
  return e;
}
/** מנהל 624: למה «שמירה» כבויה — רשימת סיבות קבועה (busy · clean · owner · err:<שדה>). ריק ⇒ זמינה.
 *  היה: תנאי inline ב-disabled; הבהוב live.mjs שלב 25 (323ℹ️, 623) הראה «כבויה, יש שינויים, אין שגיאה גלויה» ולא אמר
 *  איזה מהשלושה. הכפתור חושף data-block ⇒ saveDiag ב-e2e מדווח את הסיבה. */
export function saveBlockers(s: { busy: boolean; dirty: boolean; ownerOnly: boolean; errs: Partial<Record<string, string>> }): string[] {
  const r: string[] = [];
  if (s.busy) r.push('busy');
  if (!s.dirty) r.push('clean');
  if (s.ownerOnly) r.push('owner');
  for (const k of Object.keys(s.errs).sort()) if (s.errs[k]) r.push('err:' + k);
  return r;
}
/** ספרת ביקורת של מספר עוסק/ח.פ. (כמו בשרת). */
export function vatOk(v: string): boolean {
  if (!/^\d{9}$/.test(v)) return false;
  let tot = 0;
  for (let i = 0; i < 9; i++) { const x = Number(v[i]) * (i % 2 === 0 ? 1 : 2); tot += Math.floor(x / 10) + (x % 10); }
  return tot % 10 === 0;
}

const FIELD_HE: Record<string, string> = {
  sms_sender_id: 'שם השולח', business_name: 'שם העסק', owner_name: 'שם לחתימה', vat_id: 'ע.מ./ח.פ.',
  email_reply_to: 'מייל לתשובות', payment_link: 'קישור התשלום', payment_provider: 'ספק התשלום',
  source_system: 'מערכת החשבוניות',
};
/** הודעת 422 מהשרת ⇒ עברית (קודי שדה של pydantic מתורגמים; טקסט עברי נשאר כמו שהוא). */
export function explainSettingsError(detail: string): string {
  // מנהל 574 (נמצא ב-e2e app-promo-ack): שם שסומן כפרסומי ⇒ ההסבר המלא כבר בתיבת האישור. כאן היה משוכפל כולו,
  // עם שם השדה הטכני «(business_name_promo_ack)» ⇒ שורה קצרה שמפנה לתיבה.
  if (detail.includes(PROMO_ACK_FIELD)) return PROMO_ACK_ERR;
  return detail.split('; ').map(part => {
    const m = /^(\w+): (.*)$/.exec(part);
    if (!m) return part;
    const field = FIELD_HE[m[1]] ?? m[1];
    const msg = /should match pattern|String should have/.test(m[2]) ? 'ערך לא תקין' : m[2];
    return `${field}: ${msg}`;
  }).join(' · ');
}

/** כשל ייבוא CSV ⇒ עברית ברורה. 403 = שער הבטא (נתוני דמו בלבד), לא תקלה; לא יובאה אף שורה. */
export function explainImportError(status: number | undefined, detail: string): string {
  if (status === 403) return 'הייבוא נחסם: בשלב הבטא (dry-run) מותר לייבא רק נתוני דמו מסומנים (טלפון 05X-000XXXX, מייל בדומיין example.*). לא יובאה אף שורה, ושום הודעה לא נשלחת.';
  if (status === 400) return `הקובץ לא נקלט: ${detail}`;
  return `הייבוא נכשל: ${detail}`;
}

/** גבי עיצוב 25.12 (Grok · H10 R5): מצב אימות שם השולח ב-SMS, לתגית מתחת לשדה בהגדרות.
 *  שרת בלי השדה ⇒ null (לא מנחשים). השם נערך ועוד לא נשמר ⇒ 'changed' (המצב שהשרת החזיר שייך לשם הקודם). */
export type SenderState = 'verified' | 'pending' | 'failed' | 'changed' | null;
/** סדר עדיפויות: שם ששונה ולא נשמר ⇒ «חדש» (מצב מקומי של הטופס); `sender_status` מהשרת (verified/pending/failed) ⇒ הוא;
 *  אחרת (שרת ישן) ⇒ `sender_verified`; שניהם חסרים ⇒ אין תגית (המפרט §4). */
const SERVER_STATES = ['verified', 'pending', 'failed'] as const;
export function senderState(verified: boolean | undefined | null, current: string, saved: string, status?: string | null): SenderState {
  const st = (SERVER_STATES as readonly string[]).includes(status ?? '') ? status as 'verified' | 'pending' | 'failed' : null;
  if (!st && typeof verified !== 'boolean') return null;
  if (current.trim() !== saved.trim()) return 'changed';
  return st ?? (verified ? 'verified' : 'pending');
}
export const SENDER_STATE_TEXT: Record<Exclude<SenderState, null>, { label: string; note: string; tone: 'ok' | 'warn' | 'info' | 'bad' }> = {
  verified: { label: '✅ שם השולח אומת', note: 'ספק ה-SMS אישר את השם. תזכורות ה-SMS יוצאות בשם הזה.', tone: 'ok' },
  pending: { label: '⏳ שם השולח ממתין לאימות',
    note: 'ספק ה-SMS עוד לא אישר את השם. עד שיאשר, התזכורות יוצאות במייל במקום ב-SMS. ללקוחות בלי כתובת מייל הן ממתינות עד האימות.', tone: 'warn' },
  failed: { label: '❌ אימות שם השולח נכשל',
    note: 'ספק ה-SMS דחה את שם השולח. עד שהשם יאושר, התזכורות יוצאות במייל במקום ב-SMS. ללקוחות בלי כתובת מייל הן ממתינות עד האישור. אפשר לבחור שם אחר ולשמור — האימות יתחיל מחדש.', tone: 'bad' },
  changed: { label: '✏️ שם שולח חדש', note: 'אחרי השמירה ספק ה-SMS יצטרך לאשר את השם החדש. מצב האימות יתעדכן כאן.', tone: 'info' },
};
/** גבי עיצוב 26.12 (Grok · R5/H3, חיבורים §37 «שער המעבר»: `golive.real_send_blockers` חוסם שם שלא אומת): בכל מצב שאינו
 *  «אומת» — שורה מפורשת שהמעבר לשליחה אמיתית חסום עד האימות. נוסח בלי שמות ספקים (הכרעה 8.12). */
export const SENDER_GOLIVE_BLOCK = '🚫 העלייה לאוויר חסומה עד האימות: גבי לא עובר לשליחת SMS אמיתית בשם שספק ה-SMS לא אישר.';
export const senderGoliveBlocked = (st: SenderState): boolean => st === 'pending' || st === 'failed' || st === 'changed';
