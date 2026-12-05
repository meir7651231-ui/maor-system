// מבקר 319ℹ️: עם 2,000 חשבוניות רשימת הפתוחות (221,206px) ותור האישורים (2,007 כרטיסים) רונדרו במלואם —
// «הכול עדיין פתוח» הקפיא ~2.6 שנ׳ ב-390px. מציגים דף ראשון ו«הצג עוד»; הפעולות (אישור הכול, חיפוש) עדיין
// על כל הרשימה — רק הרינדור מוגבל. טהור, נבדק ב-tests/paging.check.ts.
export const PAGE_SIZE = 50;

export type Page<T> = { visible: T[]; hidden: number; next: number };

/** `shown` שורות ראשונות (לפחות דף אחד); `next` = כמה ייחשפו בלחיצה הבאה. */
export function pageOf<T>(items: readonly T[], shown: number, step = PAGE_SIZE): Page<T> {
  const n = Math.max(step, Math.floor(Number.isFinite(shown) ? shown : step));
  const visible = items.slice(0, n);
  const hidden = items.length - visible.length;
  return { visible, hidden, next: Math.min(step, hidden) };
}

/** «הצג עוד 50 (נותרו 1,950)» — או «הצג את 7 הנותרות» כשהשארית קטנה מדף. */
export function showMoreLabel(hidden: number, next: number): string {
  const f = (x: number) => x.toLocaleString('he-IL');
  return next >= hidden ? `הצג את ${f(hidden)} הנותרות` : `הצג עוד ${f(next)} (נותרו ${f(hidden)})`;
}
