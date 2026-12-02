/** מנהל 562 (STATUS «הבא» עיצוב): אות 💱 בכרטיס «טוען/ת ששילם/ה» — הלקוח כתב שהעביר במטבע שאינו מטבע החוב
 *  («שילמתי 300 דולר» על 1,200 ₪). המנוע לא ממיר (540/541); הכרטיס הציע «✓ שולם · 1,200 ₪» כאילו הכול נסגר.
 *  עכשיו: תווית בולטת + הכפתור מבקש לבדוק כמה התקבל בפועל לפני סגירה. טהור — נבדק ב-tests/paid-claim.check.ts. */
export const FOREIGN_TAG = 'paid_foreign_currency';

export const FOREIGN_BADGE = '💱 שולם במטבע זר';
export const FOREIGN_NOTE =
  'הלקוח/ה כתב/ה שהעביר/ה במטבע שאינו מטבע החוב. גבי לא ממיר — בדקו בבנק כמה התקבל בפועל בשקלים (או במטבע החוב) לפני שמסמנים «שולם». אם התקבל רק חלק — עדכנו את היתרה במקום לסגור.';
export const PAID_HEAD = 'בדקת והכסף נכנס? סמנו «שולם» — החשבונית נסגרת והתזכורות שלה מתבטלות.';
export const PAID_HEAD_FOREIGN = 'נכנס הסכום המלא אחרי ההמרה? רק אז סמנו «שולם» — החשבונית נסגרת והתזכורות שלה מתבטלות.';

export const isForeignPaid = (d: { tags?: readonly string[] | null }): boolean =>
  Array.isArray(d.tags) && d.tags.includes(FOREIGN_TAG);

/** כותרת אזור הסימון: מטבע זר ⇒ «הסכום המלא אחרי ההמרה», אחרת הנוסח הקיים (ביט-זהה). */
export const paidClaimHead = (foreign: boolean): string => (foreign ? PAID_HEAD_FOREIGN : PAID_HEAD);

/** תווית הכפתור בשלב החימוש: מטבע זר ⇒ מזכירים שהסכום שנכתב אינו מטבע החוב. */
export const armLabel = (number: string, foreign: boolean): string =>
  foreign ? `לאשר: #${number} שולם במלואו (אחרי המרה)?` : `לאשר: #${number} שולם?`;
