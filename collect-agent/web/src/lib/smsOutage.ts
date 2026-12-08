// גבי עיצוב (משימת מקשר על 2902654a, team/integrations §26): כששני ספקי ה-SMS נכשלים מעל שעה השרת מחזיר
// `/dashboard.sms_outage` (null כשאין). בבית: באנר בשפה של בעל עסק — בלי שמות ספקים ובלי מונחים טכניים.
// טהור — נבדק ב-tests/sms-outage.check.ts.
export interface SmsOutage { since: string; last_failure?: string; failures?: number; hours?: number; over_threshold?: boolean; alerted?: boolean; account?: boolean }

export const SMS_OUTAGE_TEXT = 'שליחת SMS לא זמינה כרגע — התזכורות ממתינות ויישלחו כשהשירות יחזור';
// מנהל 657 (מבקר 424 HHHHHHH): הספק דחה את **החשבון** (יתרה/הרשאה/שם שולח) — לא יחזור לבד, בעל העסק צריך לפעול.
export const SMS_ACCOUNT_TEXT = 'חשבון ה-SMS חסום — כנראה נגמרה היתרה או פגה ההרשאה. התזכורות ממתינות ויישלחו כשהחשבון יחזור לפעול';

/** הטקסט לבאנר, או null (אין השבתה / מתחת לסף — השרת כבר מסנן, ובכל זאת לא סומכים על false מפורש). */
export function smsOutageText(o: SmsOutage | null | undefined): string | null {
  if (!o || typeof o !== 'object' || o.over_threshold === false) return null;
  return o.account === true ? SMS_ACCOUNT_TEXT : SMS_OUTAGE_TEXT;
}

/** «מאז 05.12 18:40» בשעון ישראל, או null כשהזמן לא תקין. */
export function smsOutageSince(o: SmsOutage | null | undefined): string | null {
  const t = o?.since ? Date.parse(o.since) : NaN;
  if (!Number.isFinite(t)) return null;
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Jerusalem', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
    .formatToParts(new Date(t)).map(x => [x.type, x.value]));
  return `${p.day}.${p.month} ${p.hour}:${p.minute}`;
}

/** גבי עיצוב 8.12 (Grok: «לא לנקוב בשמות ספקים, רק ספק ה-SMS — עד שהאינטגרציות יכריעו»): כרטיס sms_outage
 *  ב«דורש טיפול שלך» מגיע עם גוף שהשרת כתב (app/service.py check_sms_outage) ובו «שני ספקי ה-SMS (019 והגיבוי
 *  InforU)». בתצוגה (/app וגם /ui — אותה טבלה, מוזרקת ל-ui.html) ⇒ «ספק ה-SMS» בלי שמות. נתונים בלבד (מקור+החלפה)
 *  כדי שאותה טבלה תרוץ גם ב-/ui בלי build. סדר חשוב: הספציפי לפני הכללי. */
export const SMS_PROVIDER_REWRITES: readonly (readonly [string, string])[] = [
  ['שני ספקי ה-SMS\\s*\\([^)]*\\)\\s*נכשלים', 'ספק ה-SMS נכשל'],
  ['כשהספקים\\s+יחזרו', 'כשספק ה-SMS יחזור'],
  ['\\s*\\([^)]*(?:019|InforU)[^)]*\\)', ''],
  ['ספקי ה-SMS', 'ספק ה-SMS'],
  ['(?:InforU|\\b019\\b)', 'ספק ה-SMS'],
];
/** גוף כרטיס תקלת ה-SMS בלי שמות ספקים. */
export function neutralSmsProviders(body: string): string {
  return SMS_PROVIDER_REWRITES.reduce((s, [re, to]) => s.replace(new RegExp(re, 'gi'), to), String(body ?? ''));
}
