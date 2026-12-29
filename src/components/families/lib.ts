/**
 * עזרי מודול המשפחות — פורמט תאריכים, גיל, דרגות אמינות ותוויות משותפות.
 * עזרים מקומיים בלבד — אין כאן גישה ל-store או ל-DOM.
 */
import type { CSSProperties } from 'react';
import type { Db, Enrollment, Family, FamilyStatus } from '../../types/domain';
import { DEFAULT_CONFIG, type OrgConfig } from '../../types/config';
import { termOf } from '../../lib/config';
import { isoToday as isoTodayLocal } from '../../lib/date-util';

/**
 * כל הטלפונים של משפחה — ראשי, נוסף, ואז phones[] (בקשת-בעלים 13.10). ריקים מסוננים, סדר יציב.
 * מקור-אמת אחד לזיהוי-כפילויות ולזיהוי-מתקשר — אף מספר לא נשכח.
 */
export function allFamilyPhones(f: Pick<Family, 'phone' | 'phone2' | 'phones'>): string[] {
  // Array.isArray: רשומה פגומה אחת (מהענן/ייבוא) לא תפיל סריקה על כל המשפחות.
  const extra = Array.isArray(f.phones) ? f.phones.map((p) => p?.num) : [];
  return [f.phone, f.phone2, ...extra].map((p) => (typeof p === 'string' ? p.trim() : '')).filter(Boolean);
}

/**
 * טלפון-הקשר של חבר/ה במשפחה — להודעת-כיתה ולמרכז-הגבייה בחוגים.
 * הסדר: ראשי-המשפחה → של החבר/ה (כמו תמיד, ביט-זהה) → ואז נוסף/phones[].
 * 🐛 עד 18.12: משפחה שהמספר שלה נשמר רק ב"טלפון נוסף" או ב"טלפונים נוספים"
 * (phones[], 13.10 / מיזוג-כפולים) הופיעה "בלי טלפון" — בלי וואטסאפ ובלי תזכורת-חוב.
 */
export function familyContactPhone(f: Pick<Family, 'phone' | 'phone2' | 'phones'>, m?: { phone?: string }): string {
  return f.phone || m?.phone || allFamilyPhones(f)[0] || '';
}

/**
 * כל הטלפונים של משפחה כספרות-בלבד — מונחי-חיפוש (מסך-המשפחות, הפלטה, שיבוץ-לחוג).
 * 🐛 עד 13.11: החיפוש הכיר רק phone/phone2 ⇒ מספר שנשמר ב"טלפונים נוספים" (phones[], 13.10)
 * או שהגיע ממיזוג-כפולים לא מצא את המשפחה. ריקים מסוננים, כפולים מאוחדים, סדר יציב.
 */
export function familyPhoneDigits(f: Pick<Family, 'phone' | 'phone2' | 'phones'>): string[] {
  return [...new Set(allFamilyPhones(f).map((p) => p.replace(/\D/g, '')).filter(Boolean))];
}

/**
 * סינון-עמודת-הטלפון: האם אחד ממספרי-המשפחה מכיל את הספרות שהוקלדו.
 * שאילתה בלי ספרות ⇒ false (כמו קודם). ההתאמה פר-מספר — לא על שרשור המספרים
 * (שרשור התאים בטעות רצף שחוצה את הגבול בין שני מספרים).
 */
export function familyPhoneMatches(f: Pick<Family, 'phone' | 'phone2' | 'phones'>, query: string): boolean {
  const q = (query || '').replace(/\D/g, '');
  return !!q && familyPhoneDigits(f).some((d) => d.includes(q));
}

/** תצוגת תאריך DD/MM/YYYY (פנימית נשמר ISO). */
export function fmtDate(iso: string): string {
  if (!iso) return '—';
  const [y, m, d] = iso.slice(0, 10).split('-');
  if (!y || !m || !d) return '—';
  return `${d}/${m}/${y}`;
}

export function isoToday(): string {
  return isoTodayLocal();
}

/** גיל בשנים מלאות מתאריך לידה, או null אם אין תאריך. */
export function ageOf(birth: string): number | null {
  if (!birth) return null;
  // צהריים מקומי — new Date('YYYY-MM-DD') הוא חצות UTC, ובאזור זמן ממערב ל-UTC
  // הוא נופל ליום הקודם מקומית וגורם לגיל לסטות ביום סביב יום ההולדת.
  const d = new Date(birth.slice(0, 10) + 'T12:00:00');
  if (isNaN(d.getTime())) return null;
  const n = new Date();
  let a = n.getFullYear() - d.getFullYear();
  const md = n.getMonth() - d.getMonth();
  if (md < 0 || (md === 0 && n.getDate() < d.getDate())) a--;
  return a;
}

export const STATUS_META: Record<FamilyStatus, { label: string; bg: string; c: string }> = {
  active: { label: 'פעילה', bg: '#e4f5ea', c: '#12803c' },
  pending: { label: 'ממתינה', bg: '#fdf1d4', c: '#9a6414' },
  inactive: { label: 'לא פעילה', bg: '#eceae2', c: '#8b8474' },
};

export interface Tier {
  key: 'titan' | 'lion' | 'pale' | 'red';
  label: string;
  bg: string;
  c: string;
  dot: string;
}

/** סף מדד-אמינות "סיכון" — יישור ללגאסי (tierOf red). ratchet: legacy tier red <500. */
export const CRED_RED_THRESHOLD = 500;

/** כללי הניקוד — "איך משפרים?" (P3 פריט 8) — מילה-במילה מהלגאסי (markup:961). */
export const CRED_HELP_TEXT =
  'נוכחות +5 · דיוק +2 · פעולה קהילתית +15 · ביטול מוקדם 0 · ' +
  'ביטול מאוחר (‎<48ש׳) ‎-10 · No-Show ‎-20 · אי-פעילות ‎-2/יום · ' +
  'מוכפל ב-TrendFactor (0.8–1.2) לפי 3 הפעולות האחרונות';

/** דרגת מדד האמינות — זהה לחלוקה במקור (950/800/500). */
export function tierOf(score: number): Tier {
  if (score >= 950) return { key: 'titan', label: 'טיטאן', bg: '#fdf3dd', c: '#9a6414', dot: '#f3c76b' };
  if (score >= 800) return { key: 'lion', label: 'לביאה', bg: '#e4f5ea', c: '#12803c', dot: '#16a34a' };
  if (score >= CRED_RED_THRESHOLD) return { key: 'pale', label: 'טעון שיפור', bg: '#fdf1d4', c: '#9a6414', dot: '#d97706' };
  return { key: 'red', label: 'סיכון נטישה', bg: '#fdeaea', c: '#b91c1c', dot: '#dc2626' };
}

/** כל השיבוצים של בני המשפחה (כולל שהסתיימו/ברשימת-המתנה — להיסטוריה/דוחות). */
export function famEnrollments(db: Db, fam: Family): Enrollment[] {
  const ids = new Set(fam.members.map((m) => m.id));
  return db.enrollments.filter((e) => ids.has(e.memberId));
}

/**
 * השיבוצים ה"חיים" של המשפחה — פעילים+מוקפאים בלבד. 'ended' כבר לא משתתף,
 * ו-'wait' (רשימת-המתנה) עדיין לא — ספירתם כ"השתתפות" ניפחה את עמודת/ציר
 * ה"חוגים" והציגה משפחה עם היסטוריה-בלבד כמשתתפת.
 */
export function famLiveEnrollments(db: Db, fam: Family): Enrollment[] {
  return famEnrollments(db, fam).filter((e) => e.status !== 'ended' && e.status !== 'wait');
}

/* ── מאתר המשפחות (גלגל הסינון) — עזרים טהורים (הועברו מ-FamilyFinder כדי
   שקובץ הרכיב יישאר רכיבים בלבד; משמש גם את FamiliesView) ── */

/** צירי הצלילה — לפי סדר הקדימות במקור. תוויות הצירים נגזרות מהמילון (config). */
export function finderAxes(config: OrgConfig): [string, string][] {
  return [
    ['city', 'עיר'],
    ['comm', 'קהילה'],
    ['marital', 'מצב משפחתי'],
    ['status', 'סטטוס'],
    ['cred', termOf(config, 'entity.cred', 'אמינות')],
    ['kids', 'ילדים'],
    ['enrolled', termOf(config, 'nav.courses', 'חוגים')],
    ['sefach', 'ספח מלא'],
    ['lang', 'שפה'],
  ];
}

/** ערך המשפחה בציר נתון — תוויות עבריות כמו במקור. */
export function finderAxisValue(db: Db, f: Family, axis: string, config?: OrgConfig): string {
  const T = (k: string, fb: string) => (config ? termOf(config, k, fb) : fb);
  switch (axis) {
    case 'city': return f.city || '';
    case 'comm': return f.community || '';
    case 'marital': return f.maritalStatus || 'לא ידוע';
    case 'status': return (STATUS_META[f.status] ?? STATUS_META.active).label;
    case 'cred': return tierOf(f.cred?.score ?? 700).label;
    case 'kids': return f.members.some((m) => !m.isParent) ? 'עם ילדים' : 'בלי ילדים';
    case 'enrolled': return famLiveEnrollments(db, f).length ? 'משתתפות ב' + T('nav.courses', 'חוגים') : 'לא משתתפות';
    case 'sefach': return f.fullSefach ? 'קיים' : 'חסר';
    case 'lang': return f.language || '';
    default: return '';
  }
}

/** המשפחות העוברות את נעילות הגלגל — משמש גם לסינון הטבלה החי. */
export function finderMatches(db: Db, locks: Record<string, string>): Family[] {
  return db.families.filter((f) =>
    Object.entries(locks).every(([k, v]) => finderAxisValue(db, f, k) === v),
  );
}

/**
 * התאמת מספר לתחביר סינון עמודות — "3" בדיוק, "3+" לפחות, "2-4" טווח.
 * קלט לא-מספרי אינו מסנן (מחזיר true), כמו במקור.
 */
export function numMatch(q: string, n: number): boolean {
  q = String(q || '').trim();
  if (!q) return true;
  let m = q.match(/^(\d+)\s*\+$/);
  if (m) return n >= +m[1];
  m = q.match(/^(\d+)\s*-\s*(\d+)$/);
  if (m) return n >= +m[1] && n <= +m[2];
  if (/^\d+$/.test(q)) return n === +q;
  return true;
}

/** רשומת היסטוריה משפחתית — נגזרת מהנתונים הקיימים, לא נשמרת בנפרד. */
export interface FamHistoryEntry {
  date: string;
  tag: string;
  bg: string;
  c: string;
  text: string;
}

/**
 * היסטוריית הפעולות של המשפחה (כמו famHistoryOf במקור) — נגזרת מהנתונים:
 * הצטרפות · אירועי הלוח של המשפחה (P3 פריט 9) · לוג מדד האמינות · מסמכים ·
 * שיבוצים · תשלומים · היעדרויות. ממוינת מהחדש לישן, עד 40 הפעולות האחרונות.
 */
export function famHistoryOf(db: Db, fam: Family, config: OrgConfig = DEFAULT_CONFIG): FamHistoryEntry[] {
  const out: FamHistoryEntry[] = [];
  const push = (date: string, tag: string, bg: string, c: string, text: string) => {
    if (date) out.push({ date, tag, bg, c, text });
  };
  if (fam.createdAt) push(fam.createdAt, 'הצטרפות', '#e7edf5', '#3a5a86', 'ה' + termOf(config, 'entity.family', 'משפחה') + ' הצטרפה');
  // אירועי הלוח של המשפחה (P3 פריט 9) — נשזרים בציר, כולל סימון ✓ בוצע
  for (const ev of db.events) {
    if (ev.famId !== fam.id || !ev.date) continue;
    push(ev.date, 'אירוע', '#efe7f3', '#7c3aed', ev.title + (ev.time ? ' · ' + ev.time : '') + (ev.done ? ' · ✓ בוצע' : ''));
  }
  for (const l of fam.cred?.log ?? []) {
    push(l.date, termOf(config, 'entity.cred', 'אמינות'), '#f6ead1', '#9a6414', l.reason + ' (' + (l.delta > 0 ? '+' : '') + l.delta + ' נק׳)');
  }
  for (const d of fam.docs) push(d.addedAt, 'מסמך', '#eceae2', '#4d463c', 'מסמך נוסף: ' + d.name);
  const ids = new Set(fam.members.map((m) => m.id));
  for (const e of db.enrollments) {
    if (!ids.has(e.memberId)) continue;
    const first = fam.members.find((x) => x.id === e.memberId)?.first ?? '';
    const cname = db.courses.find((x) => x.id === e.courseId)?.name ?? '';
    push(
      e.enrolledAt,
      termOf(config, 'entity.enrollment', 'שיבוץ'),
      '#eef7e6',
      '#3f6212',
      // 'wait' מסומן — אחרת שיבוץ-בהמתנה נראה בהיסטוריה/בתדפיס כרישום רגיל
      'נרשמ/ה ' + first + ' ל' + cname + (e.group ? ' · ' + e.group : '') + (e.status === 'wait' ? ' · ברשימת-המתנה' : ''),
    );
    for (const p of e.payments) {
      push(p.date, 'תשלום', '#e4f5ea', '#12803c', 'תשלום ₪' + p.amount + ' (' + p.method + ') — ' + cname + ' · ' + p.rid);
    }
    for (const a of e.absences) {
      push(
        a.date,
        a.noshow ? 'No-Show' : 'היעדרות',
        '#fdeaea',
        '#b91c1c',
        'היעדרות — ' + cname + (a.reason ? ' · ' + a.reason : '') + (a.makeup ? ' · זכאי/ת השלמה' : ''),
      );
    }
  }
  return out.sort((a, b) => b.date.localeCompare(a.date)).slice(0, 40);
}

/** ערכי הבחירה בטופס — verbatim מהמקור; '__other' פותח הקלדה חופשית. */
export const MARITAL_OPTIONS = ['נשואים', 'גרושים', 'אלמן/ה', 'פרודים'];
export const LANGUAGE_OPTIONS = ['עברית', 'יידיש', 'רוסית', 'צרפתית', 'אנגלית'];
export const OTHER = '__other';
export const OTHER_LABEL = 'אחר — הקלדה חופשית…';

/** תוויות/צבעי סוגי אירועים — מקור-אמת יחיד ב-lib/eventMeta (בשם EVENT_META לתאימות). */
export { EV_META as EVENT_META } from '../../lib/eventMeta';

/** צ'יפ סטטוס/דרגה קטן בסגנון אחיד. */
export function chipStyle(bg: string, c: string): CSSProperties {
  return {
    display: 'inline-block',
    padding: '3px 10px',
    borderRadius: 999,
    fontSize: 12,
    fontWeight: 700,
    background: bg,
    color: c,
    whiteSpace: 'nowrap',
  };
}

/** צבע-שבב למצב-המשפחתי (הצגה בכרטיס/רשימה). ערך לא-מוכר ⇒ שבב ניטרלי. */
const MARITAL_CHIP: Record<string, [string, string]> = {
  נשואים: ['#e6f4ea', '#1e7a3a'],
  'אלמן/ה': ['#eef1f5', '#4a5568'],
  גרושים: ['#fdecec', '#b4433a'],
  פרודים: ['#fff4e5', '#a15c00'],
};
export function maritalChipStyle(status: string): CSSProperties {
  const [bg, c] = MARITAL_CHIP[status] ?? ['#eef1f5', '#4a5568'];
  return chipStyle(bg, c);
}
