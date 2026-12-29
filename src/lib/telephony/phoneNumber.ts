/** מספרים ישראליים: ‎972-52-…‎, ‎+97252…‎ ו-‎052-…‎ הופכים לאותה צורה מקומית. טהור. */
export function normalizeDial(input: string): string {
  const d = (input ?? '').replace(/\D/g, '').replace(/^00(?=972)/, '');
  return d.startsWith('972') ? '0' + d.slice(3).replace(/^0/, '') : d;
}

/** נייד, 07X או קו-עיר. מספרי-פרימיום (1-900 וכד') וחו"ל אינם עוברים — הם לא יחויגו מהדפדפן. */
export const isIsraeliDial = (n: string): boolean => /^0(5\d{8}|7\d{8}|[23489]\d{7})$/.test(n);

/** המספר לחיוג מתוך קישור ‎tel:‎, או null כשהקישור צריך להמשיך לעבוד כמו היום. טהור. */
export function dialFromHref(href: string | null): string | null {
  if (!href || !/^tel:/i.test(href)) return null;
  let raw = href.slice(4);
  try { raw = decodeURIComponent(raw); } catch { /* רצף-אחוזים שבור — ממשיכים עם הגולמי */ }
  const n = normalizeDial(raw);
  return isIsraeliDial(n) ? n : null;
}
