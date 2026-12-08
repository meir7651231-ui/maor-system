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

/** גבי עיצוב 8.12 (מקשר; גבי חיבורים 3a8f8b1a): כותרת עמומה כמו «תאריך תשלום» — מועד, או היום שבו כבר שולם? השרת
 *  מפרש אותה כמועד רק כשהנתונים מראים זאת (ערך בעתיד, אחרי תאריך המסמך, אין עמודת מועד/סטטוס/שולם) ומחזיר את שם
 *  העמודה ב-`due_guessed`. בעל העסק צריך לראות שזו פרשנות, ולוודא לפני שמאשר תזכורות. null ⇒ אין מה להציג. */
export interface DueGuessedNotice { column: string; headline: string; hint: string }
export function dueGuessedNotice(column: unknown): DueGuessedNotice | null {
  const c = typeof column === 'string' ? column.trim().replace(/\s+/g, ' ').slice(0, 60) : '';
  if (!c) return null;
  return {
    column: c,
    headline: `העמודה «${c}» נקראה כמועד התשלום — התאריך שעד אליו הלקוח צריך לשלם`,
    hint: 'לפני שמאשרים תזכורות, בדקו שזה אכן המועד לתשלום ולא התאריך שבו כבר שולם. כדי שלא יהיה ספק, בייבוא הבא קראו לעמודה «תאריך לתשלום».',
  };
}
