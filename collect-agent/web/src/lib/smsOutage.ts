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

// גבי עיצוב 9.12: הניקוי של כרטיסים ישנים (נוסח עם שמות ספקים) עבר לשרת — app/channels.py → owner_safe_card,
// בקריאת /owner/inbox. הממשק לא מחזיק טבלת שמות (סריקה קפדנית: tests/no-sms-provider-names.check.ts).
