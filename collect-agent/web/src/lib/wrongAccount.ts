/**
 * גבי עיצוב 23.12 (משפט 23.12 §6, «מומלץ — עיצוב»): «שילמתי לחשבון שגוי». ההשהיה קצרה, ואחרי שבעל העסק בודק
 * התזכורות חוזרות — מותר משפטית, אבל אישור מרוכז של התור לא צריך להיות עיוור. השרת מסמן את התזכורת **הבאה**
 * (`wrong_account_claim` = יום הטענה), ו-/app + /ui מציגים צ׳יפ בשורת התור והערה בתצוגה המקדימה. הנוסח לא מאשים
 * (§6 תנאי 2) ומזכיר את החריג: חשבון ישן/אחר של העסק עצמו ⇒ ייתכן שהחוב סולק. /ui מקבל אותו דרך NT.wrongAccount.
 */
import { lapsedDay } from './promiseLapsed.ts';

export const WRONG_ACCOUNT_TPL = {
  chip: '💸 כתב/ה ב-{d} שהתשלום הועבר לחשבון שגוי — לבדוק לפני האישור',
  note: '💸 ב-{d} הלקוח/ה כתב/ה שהתשלום הועבר לחשבון או לנמען שגוי. אם זה חשבון ישן או אחר של העסק — ייתכן שהחוב כבר סולק. בדקו בבנק לפני שמאשרים את התזכורת.',
} as const;

const render = (k: keyof typeof WRONG_ACCOUNT_TPL, iso: string | null | undefined): string | null => {
  const d = lapsedDay(iso);
  return d ? WRONG_ACCOUNT_TPL[k].replace('{d}', d) : null;
};
export const wrongAccountChip = (iso: string | null | undefined) => render('chip', iso);
export const wrongAccountNote = (iso: string | null | undefined) => render('note', iso);
