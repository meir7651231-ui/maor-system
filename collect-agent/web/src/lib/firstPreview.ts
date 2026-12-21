// R6 (research-onboarding-friction §R6, Grok 21.12): המסך הראשון אחרי חיבור מערכת החשבוניות = תצוגה מקדימה,
// בלי שליחה. «ככה ייראו התזכורות. שום דבר לא נשלח עד שתאשר/י כל אחת.» השרת כבר מבטיח שאין שליחה בלי אישור
// (integrations §36ב); כאן רק מראים את זה לבעל העסק ברגע שבו הוא הכי חושש. לוגיקה טהורה — נבדקת ב-node --test.

export const FIRST_PREVIEW_HEAD = '👀 ככה ייראו התזכורות';
export const FIRST_PREVIEW_PROMISE = 'שום דבר לא נשלח עד שתאשר/י כל אחת.';
export const FIRST_PREVIEW_WAIT = 'קודם מסמנים למעלה אילו חשבוניות עדיין פתוחות — ואז יופיעו כאן התזכורות לתצוגה.';
export const FIRST_PREVIEW_CTA = 'לתצוגה ואישור';
export const FIRST_PREVIEW_SAMPLE = 'דוגמה — התזכורת הראשונה בתור:';

export type FirstPreviewMode = 'preview' | 'waiting' | null;

/** מתי מוצג: רק במצב חי, רק כל עוד לא יצאה אף תזכורת. יש תור ⇒ דוגמה אמיתית; אין תור אבל יש רשימת
 *  פתוחות לאישור ⇒ הסבר מה הצעד הבא. שרת ישן בלי reminders_sent ⇒ לא מוצג (לא מנחשים «עוד לא נשלח»). */
export function firstPreviewMode(o: { live: boolean; remindersSent?: number; queueLen: number; openUnreviewed?: number }): FirstPreviewMode {
  if (!o.live || o.remindersSent !== 0) return null;
  if (o.queueLen > 0) return 'preview';
  if ((o.openUnreviewed ?? 0) > 0) return 'waiting';
  return null;
}

export interface SampleMsg { channel: 'sms' | 'email'; to: string; body: string }

/** ההודעה שמוצגת כדוגמה: SMS קודם (זה מה שהלקוח רואה ראשון), אחרת מייל; הודעה ריקה לא נחשבת. */
export function pickSample(messages: readonly SampleMsg[] | undefined): SampleMsg | null {
  const ok = (messages ?? []).filter(m => m.body && m.body.trim());
  return ok.find(m => m.channel === 'sms') ?? ok[0] ?? null;
}

export const channelLabel = (c: 'sms' | 'email') => (c === 'sms' ? 'SMS אל' : 'מייל אל');
