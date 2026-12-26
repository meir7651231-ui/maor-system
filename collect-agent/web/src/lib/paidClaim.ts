/** מנהל 562 (STATUS «הבא» עיצוב): אות 💱 בכרטיס «טוען/ת ששילם/ה» — הלקוח כתב שהעביר במטבע שאינו מטבע החוב
 *  («שילמתי 300 דולר» על 1,200 ₪). המנוע לא ממיר (540/541); הכרטיס הציע «✓ שולם · 1,200 ₪» כאילו הכול נסגר.
 *  עכשיו: תווית בולטת + הכפתור מבקש לבדוק כמה התקבל בפועל לפני סגירה. טהור — נבדק ב-tests/paid-claim.check.ts. */
export const FOREIGN_TAG = 'paid_foreign_currency';

export const FOREIGN_BADGE = '💱 שולם במטבע זר';
export const FOREIGN_NOTE =
  'הלקוח/ה כתב/ה שהעביר/ה במטבע שאינו מטבע החוב. גבי לא ממיר — בדקו בבנק כמה התקבל בפועל בשקלים (או במטבע החוב) לפני שמסמנים «שולם». אם התקבל רק חלק — עדכנו את היתרה במקום לסגור.';
export const PAID_HEAD = 'בדקת והכסף נכנס? סמנו «שולם» — החשבונית נסגרת והתזכורות שלה מתבטלות.';
export const PAID_HEAD_FOREIGN = 'נכנס הסכום המלא אחרי ההמרה? רק אז סמנו «שולם» — החשבונית נסגרת והתזכורות שלה מתבטלות.';

/** גבי עיצוב 16.12 (מנהל 839 א): הלקוח נקב בסכום מעל החוב ⇒ הכותרת והחימוש אומרים שהסימון סוגר את סכום
 *  החשבונית בלבד, לא את מה שנכתב. */
export const OVER_TAG = 'overpaid_claim';
export const PAID_HEAD_OVER = 'הלקוח/ה כתב/ה סכום גבוה מהחוב. בדקו בבנק כמה נכנס: «שולם» סוגר רק את סכום החשבונית — עודף או תשלום על חוב אחר מטפלים בנפרד.';

/** גבי עיצוב 23.12 (מנהל 860 → עיצוב): חלק חזר ושולם מחדש ⇒ הכותרת והחימוש מבקשים לאמת את התשלום החוזר. */
export const REPAID_TAG = 'paid_part_repaid';
export const PAID_HEAD_REPAID = 'חלק מהתשלום חזר ושולם מחדש. בדקו בבנק או בסליקה שגם התשלום החוזר נכנס — רק אז סמנו «שולם».';
export const isRepaid = (d: { tags?: readonly string[] | null }): boolean =>
  Array.isArray(d.tags) && d.tags.includes(REPAID_TAG);

export const isOverPaid = (d: { tags?: readonly string[] | null }): boolean =>
  Array.isArray(d.tags) && d.tags.includes(OVER_TAG);

export const isForeignPaid = (d: { tags?: readonly string[] | null }): boolean =>
  Array.isArray(d.tags) && d.tags.includes(FOREIGN_TAG);

/** כותרת אזור הסימון: מטבע זר ⇒ «הסכום המלא אחרי ההמרה»; סכום מעל החוב ⇒ «סוגר רק את סכום החשבונית»;
 *  אחרת הנוסח הקיים (ביט-זהה). מטבע זר קודם — שני התגים לא נוצרים יחד במנוע, אבל ההמרה היא הבדיקה הראשונה. */
export const paidClaimHead = (foreign: boolean, over = false, repaid = false): string =>
  (foreign ? PAID_HEAD_FOREIGN : over ? PAID_HEAD_OVER : repaid ? PAID_HEAD_REPAID : PAID_HEAD);

/** תווית הכפתור בשלב החימוש: מטבע זר ⇒ מזכירים שהסכום שנכתב אינו מטבע החוב. */
export const armLabel = (number: string, foreign: boolean, over = false, repaid = false): string =>
  foreign ? `לאשר: #${number} שולם במלואו (אחרי המרה)?`
    : over ? `לאשר: #${number} שולם — סכום החשבונית בלבד?`
      : repaid ? `לאשר: #${number} שולם — כולל התשלום החוזר?` : `לאשר: #${number} שולם?`;

/** גבי עיצוב 25.12 (הכרעת Grok, תצפית 905 ג): הלקוח/ה נקב/ה כמה **נשאר** («שילמתי, לא הכל — חסר 300») ו«✓ שולם»
 *  סגר בלחיצה את כל החשבונית. עכשיו: אזהרה עם הסכום שנכתב + אישור מפורש (תיבת «בדקתי») לפני שהכפתורים נפתחים,
 *  וחימוש שאומר «את כל החשבונית למרות היתרה». השרת לא משתנה כאן (הועבר ל-backend לבדיקת תמיכה בצד שרת). */
export const REMAINDER_TAG = 'stated_remainder';
export const isStatedRemainder = (d: { tags?: readonly string[] | null }): boolean =>
  Array.isArray(d.tags) && d.tags.includes(REMAINDER_TAG);
const nb = (t: string) => t.trim().replace(/ /g, '\u00a0');
export const remainderPaidHead = (amt?: string | null): string =>
  `⚠️ הלקוח/ה כתב/ה שנשארו ${amt && amt.trim() ? nb(amt) : 'עוד'} לתשלום. «שולם» סוגר את כל החשבונית — סמנו רק אם בדקתם בבנק שנכנס הסכום המלא. נכנס רק חלק? עדכנו את היתרה במקור החשבוניות במקום לסגור.`;
export const REMAINDER_CONFIRM = 'בדקתי: נכנס הסכום המלא של החשבונית, למרות מה שהלקוח/ה כתב/ה';
export const remainderArmLabel = (number: string): string => `לסגור את כל #${number} למרות היתרה שנכתבה?`;
/** גבי עיצוב 26.12 (905 ג, backend 1b765589): השרת עצר «שולם» (409 needsConfirm) ⇒ מה עושים עכשיו. */
export const NEED_FULL_HINT = 'נכנס הסכום המלא? לחצו שוב «שולם» ואשרו סגירה מלאה. נכנס רק חלק — עדכנו את היתרה במקור החשבוניות.';
