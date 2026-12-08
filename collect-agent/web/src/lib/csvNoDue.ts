// מנהל 682 (BACKLOG 681 → מעצב): תוצאת ייבוא ה-CSV מחזירה `no_due` — מספרי החשבוניות שנקלטו **בלי מועד תשלום**
// (עמודת מועד לא מזוהה, או תא ריק). עליהן לא תצא תזכורת, וקודם המסך הציג רק «✓ יובאו N חשבוניות» ⇒ בעל העסק חשב
// שהכול בסדר וגילה רק מהתראה פר-חשבונית אחרי התכנון. טהור — נבדק ב-tests/csv-no-due.check.ts.
export interface NoDueNotice {
  count: number;
  /** כותרת האזהרה (יחיד/רבים) */
  headline: string;
  /** המספרים שמוצגים (עד `max`); מספר ריק ⇒ «(ללא מספר)» */
  shown: string[];
  /** כמה לא הוצגו */
  more: number;
  /** מה לעשות — שונה כשנראה שהעמודה כולה לא זוהתה */
  hint: string;
}

export const NO_DUE_MAX_SHOWN = 8;

/** null כשאין מה להציג (שדה חסר משרת ישן / רשימה ריקה). `imported` — כמה חשבוניות נקלטו בסך הכול. */
export function noDueNotice(numbers: readonly unknown[] | null | undefined, imported = 0, max = NO_DUE_MAX_SHOWN): NoDueNotice | null {
  if (!Array.isArray(numbers) || numbers.length === 0) return null;
  const all = numbers.map(n => (typeof n === 'string' || typeof n === 'number' ? String(n).trim() : '') || '(ללא מספר)');
  const count = all.length;
  const headline = count === 1
    ? 'חשבונית אחת נקלטה בלי מועד תשלום — לא תצא עליה תזכורת'
    : `${count} חשבוניות נקלטו בלי מועד תשלום — לא תצא עליהן תזכורת`;
  // כל מה שנקלט בלי מועד (ויותר משורה אחת) ⇒ כמעט בוודאות שם העמודה, לא תאים ריקים
  const wholeColumn = count >= 2 && count >= imported;
  const hint = wholeColumn
    ? 'נראה שעמודת המועד בקובץ לא זוהתה. קראו לה «תאריך לתשלום» (או «תאריך פירעון») וייבאו את הקובץ שוב.'
    : 'מלאו בשורות האלה את עמודת «תאריך לתשלום» (או «תאריך פירעון») וייבאו את הקובץ שוב.';
  const cap = Math.max(1, Math.floor(max));
  return { count, headline, shown: all.slice(0, cap), more: Math.max(0, count - cap), hint };
}
