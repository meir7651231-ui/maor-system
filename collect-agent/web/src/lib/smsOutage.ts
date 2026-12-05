// גבי עיצוב (משימת מקשר על 2902654a, team/integrations §26): כששני ספקי ה-SMS נכשלים מעל שעה השרת מחזיר
// `/dashboard.sms_outage` (null כשאין). בבית: באנר בשפה של בעל עסק — בלי שמות ספקים ובלי מונחים טכניים.
// טהור — נבדק ב-tests/sms-outage.check.ts.
export interface SmsOutage { since: string; last_failure?: string; failures?: number; hours?: number; over_threshold?: boolean; alerted?: boolean }

export const SMS_OUTAGE_TEXT = 'שליחת SMS לא זמינה כרגע — התזכורות ממתינות ויישלחו כשהשירות יחזור';

/** הטקסט לבאנר, או null (אין השבתה / מתחת לסף — השרת כבר מסנן, ובכל זאת לא סומכים על false מפורש). */
export function smsOutageText(o: SmsOutage | null | undefined): string | null {
  if (!o || typeof o !== 'object' || o.over_threshold === false) return null;
  return SMS_OUTAGE_TEXT;
}

/** «מאז 05.12 18:40» בשעון ישראל, או null כשהזמן לא תקין. */
export function smsOutageSince(o: SmsOutage | null | undefined): string | null {
  const t = o?.since ? Date.parse(o.since) : NaN;
  if (!Number.isFinite(t)) return null;
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Jerusalem', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
    .formatToParts(new Date(t)).map(x => [x.type, x.value]));
  return `${p.day}.${p.month} ${p.hour}:${p.minute}`;
}
