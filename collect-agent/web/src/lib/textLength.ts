/** גבי עיצוב 15.12 (הכרעת Grok, המשך 785): אורך טקסט **כמו בשרת** — Python `len` ו-pydantic `min_length`/`max_length`
 *  סופרים code points; `String.length` של הדפדפן סופר יחידות UTF-16 ⇒ אימוג׳י נספר כפול. «👍👍👍» היה 6 בדפדפן (≥5,
 *  הכפתור נפתח) ו-3 בשרת (422). כל בדיקת אורך שמקבילה לבדיקה בשרת עוברת דרך כאן. טהור. */
export const cpLen = (s: string): number => { let n = 0; for (const _ of s) n++; return n; };
/** חיתוך ל-max code points — במקום `maxLength` של HTML (שסופר UTF-16 ומחמיר מהשרת). לא שובר זוג surrogate. */
export const cpClamp = (s: string, max: number): string => (cpLen(s) <= max ? s : [...s].slice(0, max).join(''));
