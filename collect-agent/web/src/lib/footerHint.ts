/**
 * גבי עיצוב 24.12 (מנהל 698 → מעצב): בכרטיס 🌐 (הלקוח/ה כתב/ה באנגלית) בעל העסק רואה בתיבה «להפסקה: …» בעברית,
 * ולא יודע שהשורה תוחלף. השרת (`_drop_hebrew_footer` + `_with_footer`) מוריד את השורה העברית כשהגוף באנגלית ומוסיף
 * «To opt out: …» / «Reply STOP to opt out». הרמז אומר את זה מתחת לתיבה — רק כשיש שורה כזו בסוף הטיוטה.
 * /ui מקבל את הנוסח ב-NT.footerHint.
 */
export const FOOTER_HINT = 'שורת ההסרה בעברית בסוף הטיוטה תוחלף אוטומטית בשורת הסרה באנגלית כשהמענה באנגלית — אין צורך לתרגם אותה.';
/** אותם נוסחים כמו `_with_footer` (inbox.py), בסוף הטקסט בלבד */
export const HE_FOOTER_RX = /(?:(?:להפסקה|להפסקת הודעות):\s*\S+|להפסקה השיבו הסר|להפסקת הודעות השיבו "הסר"\.?)\s*$/;
export function footerHint(tags: readonly string[] | null | undefined, body: string | null | undefined): string | null {
  return (tags ?? []).includes('en_free_text') && HE_FOOTER_RX.test(body ?? '') ? FOOTER_HINT : null;
}
