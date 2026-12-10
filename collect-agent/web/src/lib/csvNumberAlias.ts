// מנהל 744 (743 → frontend): תוצאת ייבוא ה-CSV מחזירה `number_aliases` — מספרי מסמך בקובץ שזוהו כחשבונית שכבר קיימת
// למרות אפסים מובילים שונים («1001» בקובץ אחרי שמירה ב-Excel מול «01001» הקיימת). השרת מעדכן את הקיימת ולא יוצר
// חוב כפול, אבל המסך לא הראה את זה ⇒ בעל העסק לא ידע שגבי קישרה בין שני מספרים, ולא יכול היה לתפוס קישור שגוי.
// טהור — נבדק ב-tests/csv-number-alias.check.ts.
export interface NumberAliasPair { file: string; existing: string }
export interface NumberAliasNotice {
  count: number;
  /** כותרת (יחיד / רבים) */
  headline: string;
  /** הזוגות שמוצגים (עד `max`) */
  shown: NumberAliasPair[];
  /** כמה לא הוצגו */
  more: number;
  /** מה לעשות אם הקישור שגוי */
  hint: string;
}

export const NUMBER_ALIAS_MAX_SHOWN = 8;
const MAX_LEN = 40;

const str = (v: unknown): string => (typeof v === 'string' || typeof v === 'number' ? String(v).trim().slice(0, MAX_LEN) : '');

/** null כשאין מה להציג (שדה חסר משרת ישן / רשימה ריקה / אף זוג תקין). זוג חסר-צד, או ששני צדדיו זהים, מדולג. */
export function numberAliasNotice(aliases: unknown, max = NUMBER_ALIAS_MAX_SHOWN): NumberAliasNotice | null {
  if (!Array.isArray(aliases)) return null;
  const pairs: NumberAliasPair[] = [];
  for (const a of aliases) {
    if (!a || typeof a !== 'object') continue;
    const file = str((a as { file?: unknown }).file), existing = str((a as { existing?: unknown }).existing);
    if (!file || !existing || file === existing) continue;
    pairs.push({ file, existing });
  }
  const count = pairs.length;
  if (!count) return null;
  const headline = count === 1
    ? 'חשבונית אחת בקובץ זוהתה כחשבונית שכבר קיימת אצל גבי — היא עודכנה, ולא נוסף חוב חדש'
    : `${count} חשבוניות בקובץ זוהו כחשבוניות שכבר קיימות אצל גבי — הן עודכנו, ולא נוסף חוב חדש`;
  const hint = 'המספרים זהים חוץ מאפסים בהתחלה (Excel מוחק אותם בשמירה). אם אלה בכל זאת חשבוניות שונות — תקנו את המספר בקובץ וייבאו שוב.';
  const cap = Math.max(1, Math.floor(Number.isFinite(max) ? max : NUMBER_ALIAS_MAX_SHOWN));
  return { count, headline, shown: pairs.slice(0, cap), more: Math.max(0, count - cap), hint };
}
