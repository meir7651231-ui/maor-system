/** מנהל 623 (STATUS «הבא» 3 של 621–622): תגי מנוע מוצגים כצ׳יפ בראש הכרטיס (inbox._CARD_TAGS).
 *  ⛔ owner_hold_money — הלקוח מסומן (קטין/ה · פטירה · חדלות פירעון) ולכן תשובת גבייה לא נוסחה.
 *  ⚠ hard_pause_money — הלקוח בהשהיה (מצוקה · עו״ד · מחלוקת) והטיוטה כוללת גבייה.
 *  עד כה ההסבר הופיע רק בתוך שורת הסיכום — בתור עמוס הכרטיס נראה כמו כל בקשת תשלום.
 *  טהור — נבדק ב-tests/card-tags.check.ts. סדר קבוע (חמור ראשון), תג לא מוכר ⇒ מושמט (שרת חדש מול ממשק ישן). */
export const HOLD_TAG = 'owner_hold_money';
export const PAUSE_TAG = 'hard_pause_money';

/** מנהל 697 (STATUS «הבא» 4 של 696): ארבעה תגי מנוע שהשרת כבר מחזיר (691/697) ולא היה להם צ׳יפ — הכרטיס נראה
 *  «לא ברור» רגיל: 🌐 הלקוח כתב באנגלית (הטיוטה לא יוצאת לבד) · ✏️ תיקון פרט אישי (לא מחלוקת) ·
 *  👤 שאלה על איש הקשר שבמסמך · ❓ «אם אשלם, תפסיקו?». 🌐 = warn (יש מה לעשות לפני אישור); השאר = info. */
export const EN_TAG = 'en_free_text';
export const DETAIL_TAG = 'detail_correction';
export const CONTACT_TAG = 'doc_contact';
export const STOP_Q_TAG = 'stop_after_pay_q';
/** מנהל 730: 🗣 מחסום שפה (מנוע 725/727 — האוטומציה נעצרה, אין טיוטה) · 💳 ניסיון תשלום שנכשל (מבקר 478 — הטיוטה
 *  עם הקישור לא יוצאת לבד). שניהם warn: יש מה לעשות לפני שממשיכים. */
export const LANG_TAG = 'language_barrier';
export const PAY_FAILED_TAG = 'payment_failed';

/** גבי עיצוב 16.12 (מנהל 839 «נשאר פתוח» א): ⚠️ הלקוח נקב בסכום **מעל** החוב («שילמתי 2400» על 1,200 ₪).
 *  warn: יש מה לבדוק לפני «✓ שולם» (תשלום-יתר, טעות בסכום או תשלום על חוב אחר). */
export const OVER_TAG = 'overpaid_claim';

export type CardBadge = { tag: string; label: string; title: string; tone: 'critical' | 'warn' | 'info' };

/** גבי עיצוב 9.12: מוזרק גם ל-/ui (web/scripts/sync-ui-notices.ts ⇒ NT.badges) — טבלה אחת לשני הממשקים. */
export const BADGES: readonly CardBadge[] = [
  { tag: HOLD_TAG, label: '⛔ מסומן — בלי גבייה', tone: 'critical',
    title: 'הלקוח מסומן (קטין/ה, פטירה או חדלות פירעון): לא שולחים קישור תשלום, סכום או הצעה. אפשר לענות בלי גבייה, או «חידוש» בכרטיס הלקוח אם הסימון שגוי.' },
  { tag: PAUSE_TAG, label: '⚠ בהשהיה — כולל גבייה', tone: 'warn',
    title: 'הלקוח בהשהיה (מצוקה, עו״ד או מחלוקת) והטיוטה כוללת גבייה. בדקו שמתאים לשלוח לפני האישור, או ערכו לתשובה בלי גבייה.' },
  { tag: EN_TAG, label: '🌐 כתב/ה באנגלית', tone: 'warn',
    title: 'הלקוח כתב באנגלית ואין עדיין תבנית אנגלית מאושרת, לכן התשובה לא נשלחת לבד. תרגמו או ערכו את הטיוטה לפני האישור.' },
  { tag: LANG_TAG, label: '🗣 מחסום שפה', tone: 'warn',
    title: 'הלקוח כתב שהעברית קשה לו או ביקש שפה אחרת. התזכורות האוטומטיות נעצרו: ענו אישית בשפה שהלקוח מבין, וחדשו תזכורות רק אחרי בירור.' },
  { tag: PAY_FAILED_TAG, label: '💳 התשלום לא הצליח', tone: 'warn',
    title: 'הלקוח ניסה לשלם ונתקל בתקלה (כרטיס שנדחה, שגיאה או דף שלא נטען). בדקו שקישור התשלום עובד לפני האישור, או הציעו דרך תשלום אחרת.' },
  { tag: OVER_TAG, label: '⚠️ סכום גבוה מהחוב', tone: 'warn',
    title: 'הלקוח כתב ששילם יותר מהחוב הפתוח. ייתכן תשלום-יתר, טעות בסכום או תשלום על חוב אחר. בדקו בבנק כמה נכנס בפועל לפני שמסמנים «שולם»; עודף — מטפלים בנפרד (החזר או זיכוי).' },
  { tag: DETAIL_TAG, label: '✏️ תיקון פרט', tone: 'info',
    title: 'הלקוח ביקש לתקן פרט אישי (כתובת, מייל, טלפון או שם). זו לא מחלוקת על החוב: עדכנו את הפרט במקור החשבוניות. הבקשה נרשמה במרשם הבקשות.' },
  { tag: CONTACT_TAG, label: '👤 שאלה על איש הקשר', tone: 'info',
    title: 'הלקוח שאל מי האדם ששמו מופיע במסמך. ענו מי זה מטעם העסק.' },
  { tag: STOP_Q_TAG, label: '❓ «אם אשלם, תפסיקו?»', tone: 'info',
    title: 'הלקוח שאל אם התזכורות ייפסקו אחרי התשלום. זו שאלה, לא בקשת הסרה.' },
];

export const cardBadges = (d: { tags?: readonly string[] | null }): CardBadge[] =>
  Array.isArray(d.tags) ? BADGES.filter(b => d.tags!.includes(b.tag)) : [];

export const BADGE_CLASS: Record<CardBadge['tone'], string> = {
  critical: 'bg-red-50 text-red-800 ring-red-300',
  warn: 'bg-amber-50 text-amber-800 ring-amber-300',
  info: 'bg-sky-50 text-sky-900 ring-sky-300',
};
