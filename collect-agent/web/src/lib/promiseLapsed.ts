/**
 * גבייה עיצוב (מבקר 333 — חלק העיצוב): הלקוח/ה הבטיח/ה לשלם, המועד עבר בלי תשלום והתזכורות חזרו לתור. השרת
 * מסמן את התזכורת ב-`promise_lapsed` (סוף ההשהיה, ISO) — רק כשזה נכון — וב-`promise_said` (התאריך **שהלקוח/ה
 * נקב/ה**) רק כשנאמר תאריך. סוף ההשהיה הוא התאריך+1, או תקרה/ברירת-מחדל של «עד מתי?» (מבקר 741/743), ולכן לבעלים
 * מציגים את מה שנאמר, בדיוק כמו בנוסח ללקוח; בלי תאריך שנאמר ⇒ «ההשהיה נגמרה ב-…».
 * הנוסח ללקוח (מנוע 18858748 + 17b3ac90): בידידותית/פריסה מזכיר בנימוס את המועד שנאמר (או «בהמשך להודעתך» בלי
 * תאריך); בתזכורת האחרונה הנוסח לא מוחלף. ההערה לבעלים אומרת בדיוק את זה.
 */
export const LAPSED_ICON = '💔';

/** 2026-11-13 ⇒ 13.11 ; קלט לא תקין ⇒ null (אין סימון ולא נוסח שבור) */
export function lapsedDay(iso: string | null | undefined): string | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? '');
  if (!m) return null;
  return `${Number(m[3])}.${Number(m[2])}`;
}

/** תבניות ({d} = יום.חודש). /ui מקבל אותן דרך sync-ui-notices ⇒ NT.lapsed — נוסח אחד לשני הממשקים.
 *  מפתח = סוג (chip/note/noteFinal) + «NoDate» כשהלקוח/ה לא נקב/ה בתאריך ({d} = סוף ההשהיה). */
const SAID = `${LAPSED_ICON} הלקוח/ה הבטיח/ה לשלם עד {d} — המועד עבר בלי תשלום.`;
const NODATE = `${LAPSED_ICON} הלקוח/ה הבטיח/ה לשלם — ההשהיה נגמרה ב-{d} בלי תשלום.`;
const FINAL = ' זו התזכורת האחרונה, והיא לא מזכירה את ההבטחה.';
export const LAPSED_TPL = {
  chip: `${LAPSED_ICON} הבטיח/ה לשלם עד {d} — עבר בלי תשלום`,
  chipNoDate: `${LAPSED_ICON} הבטיח/ה לשלם — ההשהיה נגמרה ב-{d} בלי תשלום`,
  note: `${SAID} התזכורת מזכירה בנימוס את המועד שציין/ה, בלי האשמה.`,
  noteNoDate: `${NODATE} התזכורת שואלת בנימוס אם הכול בסדר, בלי תאריך ובלי האשמה.`,
  noteFinal: SAID + FINAL,
  noteFinalNoDate: NODATE + FINAL,
} as const;
export type LapsedKey = keyof typeof LAPSED_TPL;

/** איזו תבנית: סוג + האם נאמר תאריך. אותה הכרעה ב-/ui (lapsedTxt) — נעול ב-promise-lapsed.check */
export function lapsedKey(kind: 'chip' | 'note', step: string | null | undefined, said: string | null | undefined): LapsedKey {
  const base = kind === 'chip' ? 'chip' : step === 'final' ? 'noteFinal' : 'note';
  return (lapsedDay(said) ? base : `${base}NoDate`) as LapsedKey;
}

function render(kind: 'chip' | 'note', lapsed: string | null | undefined, said: string | null | undefined, step?: string | null): string | null {
  const end = lapsedDay(lapsed);
  if (!end) return null;   // אין הבטחה שפגה ⇒ אין סימון, גם אם נשלח said
  return LAPSED_TPL[lapsedKey(kind, step, said)].replace('{d}', lapsedDay(said) ?? end);
}

/** צ׳יפ קצר בשורת התור */
export const lapsedChip = (lapsed: string | null | undefined, said?: string | null) => render('chip', lapsed, said);

/** הערה בתצוגה המקדימה, לפני האישור — לפי השלב (באחרונה המנוע לא מחליף את הנוסח) */
export const lapsedNote = (lapsed: string | null | undefined, step?: string | null, said?: string | null) => render('note', lapsed, said, step);
