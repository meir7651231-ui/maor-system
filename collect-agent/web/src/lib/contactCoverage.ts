/** גבי עיצוב 20.12 — H10 · R4 (מחקר אונבורדינג, G6): כיסוי פרטי הקשר של החשבוניות הפתוחות.
 *  השרת (גבי חיבורים a9fa8f7f): `GET /contact-coverage` ו-`contacts` בתוצאת ייבוא ה-CSV — {invoices, sms, email_only, none}.
 *  בלי זה בעל העסק רואה «פחות תזכורות» ולא יודע למה. ספירה לפי חשבונית; SMS רק לנייד ישראלי (קווי ⇒ לא).
 *  טהור — נבדק ב-tests/contact-coverage.check.ts. */
export type ContactCoverage = { invoices: number; sms: number; email_only: number; none: number };

export type CoverageNotice = { line: string; hint: string | null; tone: 'ok' | 'warn' };

const n = (v: unknown): number => (typeof v === 'number' && Number.isFinite(v) && v > 0 ? Math.floor(v) : 0);
const invoicesHe = (k: number) => (k === 1 ? 'חשבונית פתוחה אחת' : `${k} חשבוניות פתוחות`);

/** null ⇒ אין מה להציג (שרת ישן, תשובה פגומה, או אין חשבוניות פתוחות). */
export function coverageNotice(c: Partial<ContactCoverage> | null | undefined): CoverageNotice | null {
  if (!c || typeof c !== 'object') return null;
  const total = n(c.invoices);
  if (!total) return null;
  const sms = n(c.sms), mail = n(c.email_only), none = n(c.none);
  const line = `מתוך ${invoicesHe(total)}: ${sms} עם נייד · ${mail} מייל בלבד · ${none} בלי פרטי קשר`;
  if (!none) return { line, hint: null, tone: 'ok' };
  const who = none === 1 ? 'לחשבונית אחת בלי פרטי קשר' : `ל-${none} החשבוניות בלי פרטי קשר`;
  const hint = `${who} לא תצא תזכורת. כדי להשלים: מוסיפים ללקוח נייד או מייל במערכת החשבוניות `
    + '(בקובץ CSV — בעמודות טלפון/מייל, ומייבאים שוב). טלפון קווי לא מספיק ל-SMS. '
    + 'אחרי הסנכרון או הייבוא הבא הספירה כאן מתעדכנת.';
  return { line, hint, tone: 'warn' };
}
