// הפעלה 143: הודעת כשל אחת לכל פעולה מול השרת. עד עכשיו כשל רשת הציג «Failed to fetch» באנגלית,
// ו-5xx בלי גוף JSON הציג את קוד ה-HTTP הגולמי («לא בוצע: 502»). טהור (נבדק ב-tests/lib.check.ts).
const HEBREW = /[֐-׿]/;

export const NO_CONNECTION = 'אין חיבור לשרת גבי. בדקו את החיבור ונסו שוב';
export const SERVER_DOWN = 'השרת לא זמין כרגע. נסו שוב בעוד רגע';

// הפעלה 144: פעולת כתיבה שנקטעה (רשת / 5xx בלי הסבר) ⇒ לא ידוע אם השרת רשם אותה. לא מזמינים «נסו שוב» עיוור:
// הממשק מרענן לבד כשהחיבור חוזר (store.tsx), והמשתמש רואה את המצב האמיתי לפני ניסיון חוזר.
const NO_CONNECTION_SHORT = 'אין חיבור לשרת גבי';
const SERVER_DOWN_SHORT = 'השרת לא זמין כרגע';
export const WRITE_UNKNOWN = 'לא ידוע אם הפעולה נרשמה. בדקו אחרי שהנתונים יתרעננו, לפני שמנסים שוב';

/** «לא בוצע: <סיבה>». כשהתוצאה לא ידועה לא כותבים «לא בוצע» (אולי כן בוצע) ⇒ ההודעה בלי הקידומת. */
export function failPrefix(prefix: string, msg: string): string {
  return msg.includes(WRITE_UNKNOWN) ? msg : `${prefix}: ${msg}`;
}

/** מנהל 755: «טופל» שהשרת סירב לו מגיע כ-200 עם `done: false` + `reason` (עצירת שחזור 177א · מייל חוזר 192 ·
 *  בדיקת זיכוי 754). זה סירוב, לא הצלחה: הממשק מציג את הסיבה והכרטיס נשאר. null = לא סירוב. טהור. */
export const DONE_REFUSED_FALLBACK = 'הכרטיס נשאר פתוח — יש עוד פעולה שצריך להשלים לפני «טופל»';
export function doneRefusal(res: unknown): string | null {
  const x = res as { done?: unknown; reason?: unknown } | null;
  if (!x || typeof x !== 'object' || x.done !== false) return null;
  const why = typeof x.reason === 'string' ? x.reason.trim() : '';
  return why || DONE_REFUSED_FALLBACK;
}

/** האם תוצאת פעולת כתיבה לא ידועה (הבקשה אולי הגיעה לשרת ונרשמה). הסבר בעברית מהשרת = סירוב מפורש, לא «לא ידוע». */
export function writeOutcomeUnknown(status: number, detail?: string | null): boolean {
  return status === 0 || (status >= 500 && !HEBREW.test((detail ?? '').trim()));
}

/** הפעלה 144: המתנה לפני ניסיון רענון אוטומטי מספר n (0 = הראשון) כשהנתונים לא עדכניים. גדל עד 15 שניות. */
const RETRY_MS = [2000, 4000, 8000, 15000];
export function retryDelayMs(n: number): number {
  return RETRY_MS[Math.max(0, Math.min(Math.floor(n) || 0, RETRY_MS.length - 1))];
}

/** מנהל 403 (ממצא QA 401): מכשיר שני שמציג את הדשבורד לא התרענן אחרי שינוי ממכשיר אחר (ייבוא קובץ) עד פתיחה
 *  מחדש. חזרה ללשונית אחרי ≥60 ש׳ מהרענון המוצלח האחרון ⇒ רענון שקט. lastOkMs=0 ⇒ אין רענון מוצלח עדיין ⇒ לא. טהור. */
export const RETURN_REFRESH_MS = 60_000;
export function refreshOnReturn(lastOkMs: number, nowMs: number): boolean {
  return lastOkMs > 0 && nowMs - lastOkMs >= RETURN_REFRESH_MS;
}

/** status 0 = הבקשה לא הגיעה לשרת (רשת). detail = השדה detail מתשובת השרת, אם היה.
 *  write = פעולת כתיבה (לא GET): כשל בלי הסבר מהשרת ⇒ מוסיפים «לא ידוע אם הפעולה נרשמה».
 *  הסבר בעברית מהשרת נשמר כמו שהוא (גם ב-5xx: «אין מפתח הצפנה…»); קוד או טקסט טכני לא מוצגים למשתמש ב-5xx. */
export function failureText(status: number, detail?: string | null, write = false): string {
  const d = (detail ?? '').trim();
  if (status === 0) return write ? `${NO_CONNECTION_SHORT}. ${WRITE_UNKNOWN}` : NO_CONNECTION;
  if (status >= 500) return HEBREW.test(d) ? d : write ? `${SERVER_DOWN_SHORT}. ${WRITE_UNKNOWN}` : SERVER_DOWN;
  if (status === 429 && !HEBREW.test(d)) return 'יותר מדי בקשות בזמן קצר. המתינו רגע ונסו שוב';
  return d || `הבקשה נכשלה (שגיאה ${status})`;
}

/** מנהל 785: 422 של בדיקת הקלט בשרת מגיע כרשימה (`[{type, loc, msg, input, ctx}]`), לא כטקסט. עד עכשיו הרשימה
 *  הוצגה למשתמש כ-JSON גולמי באנגלית, כולל מה שהוא הקליד («הבקשה לא נסגרה: [{"type":"string_too_short",…}]»).
 *  כאן: משפט עברי קצר לכל שדה (עד 3), בלי `input` ובלי הטקסט האנגלי. שדה או סוג לא מוכרים ⇒ נוסח כללי. טהור. */
export const INVALID_INPUT = 'הפרטים שהוזנו לא תקינים. בדקו ונסו שוב';
/** גבי עיצוב 15.12: מיוצא — /ui מקבל את אותה טבלה (NT.validation, scripts/sync-ui-notices.ts) */
export const VALIDATION_FIELD_HE: Record<string, string> = {
  note: 'ההערה', reason: 'הסיבה', body: 'הנוסח', kind: 'סוג הבקשה', text: 'הטקסט', sender: 'השולח',
  email: 'המייל', password: 'הסיסמה', code: 'קוד האימות', org: 'שם הארגון', role: 'התפקיד', confirm: 'האישור',
};
function validationProblem(type: string, ctx: Record<string, unknown> | null): string {
  const n = (k: string): number | null => { const v = ctx?.[k]; return typeof v === 'number' && Number.isFinite(v) ? v : null; };
  if (type === 'missing') return 'חסר';
  if (type === 'string_too_short') { const m = n('min_length'); return m == null ? 'קצר מדי' : `קצר מדי (לפחות ${m} תווים)`; }
  if (type === 'string_too_long') { const m = n('max_length'); return m == null ? 'ארוך מדי' : `ארוך מדי (עד ${m} תווים)`; }
  if (type === 'literal_error' || type === 'enum') return 'ערך לא מוכר';
  return 'ערך לא תקין';
}
export function validationText(detail: unknown): string {
  if (!Array.isArray(detail) || detail.length === 0) return INVALID_INPUT;
  const out: string[] = [];
  for (const raw of detail) {
    if (!raw || typeof raw !== 'object') continue;
    const e = raw as { type?: unknown; loc?: unknown; ctx?: unknown };
    const loc = Array.isArray(e.loc) ? e.loc : [];
    const last = loc.length ? loc[loc.length - 1] : null;
    const field = typeof last === 'string' && Object.hasOwn(VALIDATION_FIELD_HE, last) ? VALIDATION_FIELD_HE[last] : null;
    if (!field) continue;   // שדה לא מוכר ⇒ לא מציגים מפתח פנימי; אם לא נשאר כלום ⇒ הנוסח הכללי
    const ctx = e.ctx && typeof e.ctx === 'object' && !Array.isArray(e.ctx) ? e.ctx as Record<string, unknown> : null;
    const line = `${field}: ${validationProblem(typeof e.type === 'string' ? e.type : '', ctx)}`;
    if (!out.includes(line)) out.push(line);
    if (out.length === 3) break;
  }
  return out.length ? out.join(' · ') : INVALID_INPUT;
}

/** הפעלה 146: ניסיון חוזר של הכרעה שכבר נרשמה בשרת (409 + X-Gabi-Already). `want` = ההכרעה שביקשנו.
 *  true רק כשהשרת אישר שאותה הכרעה כבר נרשמה; 409 אחר (חסימה, תזכורת שנדחתה) נשאר סירוב. טהור. */
export const ALREADY_APPROVED = '✓ התזכורת הזו כבר אושרה קודם';
/** הפעלה 147: אותו דבר להצעת פריסה ולטיוטת מענה (אישור / סגירה בלי מענה). */
export const ALREADY_PLAN = '✓ הצעת הפריסה הזו כבר אושרה קודם';
export const ALREADY_DRAFT = '✓ המענה הזה כבר אושר קודם';
export const ALREADY_DRAFT_CLOSED = '✓ הכרטיס הזה כבר נסגר קודם';
export type Already = { want: 'approved' | 'rejected'; msg: string };
export function alreadyDone(e: unknown, want: 'approved' | 'rejected'): boolean {
  const x = e as { status?: unknown; already?: unknown } | null;
  return !!x && x.status === 409 && x.already === want;
}

/** הפעלה 149 (המלצת critic סבב 56): האישור נשלח על נוסח ישן (409 + X-Gabi-Stale: preview). הממשק טוען את
 *  התצוגה המקדימה מחדש ומציג מה השתנה, במקום «לא אושר» ו«פתחו שוב». 409 אחר נשאר סירוב רגיל. טהור. */
export function stalePreview(e: unknown): boolean {
  const x = e as { status?: unknown; stale?: unknown } | null;
  return !!x && x.status === 409 && x.stale === true;
}
/** הנוסח שמוצג מעל התצוגה שנטענה מחדש. was/now = הסכום הכולל שהוצג קודם ועכשיו (total_text מהשרת). */
export function staleChangeText(was?: string | null, now?: string | null): string {
  const a = (was ?? '').trim(), b = (now ?? '').trim();
  const what = a && b && a !== b ? `הסכום השתנה מ-${a} ל-${b}.` : 'הנוסח השתנה מאז שפתחתם.';
  return `${what} זה הנוסח המעודכן. שום דבר לא נשלח. בדקו ואשרו שוב`;
}
