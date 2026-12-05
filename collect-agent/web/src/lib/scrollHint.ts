// מנהל 546 (מבקר 348ℹ️): רמז-גלילה לטבלה רחבה במובייל צר. ב-RTL ‏scrollLeft מתחיל ב-0 ויורד לשלילי כשגוללים
// שמאלה (Chrome/Firefox/Safari העדכניים); ישנים מחזירים חיובי ⇒ ערך מוחלט. טהור — נבדק ב-tests/scroll-hint.check.ts.
export const SCROLL_HINT_SLACK = 4;
/** כמה פיקסלים עוד מוסתרים בצד הסוף (שמאל ב-RTL). 0 = אין מה לגלול / הגענו לסוף. */
export function hiddenAhead(scrollWidth: number, clientWidth: number, scrollLeft: number): number {
  const rest = scrollWidth - clientWidth - Math.abs(scrollLeft);
  return rest > SCROLL_HINT_SLACK ? Math.round(rest) : 0;
}
/** האם להציג «עוד עמודות ←» — רק כשיש תוכן מוסתר שלא נגלל אליו עדיין. */
export const showScrollHint = (scrollWidth: number, clientWidth: number, scrollLeft: number): boolean =>
  hiddenAhead(scrollWidth, clientWidth, scrollLeft) > 0;
