// מועד מוערך (d018a41, גבי חיבורים): במסמך במקור לא היה מועד תשלום ⇒ השרת חישב הנפקה + 30 יום ומסמן due_estimated.
// גלוי בדשבורד, ברשימת הפתוחות ובתצוגת התזכורת, וניתן לתיקון ברשימת הפתוחות (POST /open-list/confirm due:{id}).
// טהור — נבדק ב-tests/lib.check.ts.
export const DUE_ESTIMATED_LABEL = 'מועד מוערך';
export const DUE_ESTIMATED_HELP = 'במסמך לא היה מועד; חושב: הנפקה + 30 יום';

/** תאריך תקין YYYY-MM-DD (תאריך אמיתי בלוח, לא רק בתבנית). */
export function validDue(v: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(v)) return false;
  const d = new Date(`${v}T12:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === v;
}

/** גוף ה-due לאישור: רק לחשבוניות שסומנו «עדיין פתוח», שהמועד שלהן שונה ממה שהשרת שלח ותקין. */
export function dueCorrections(stillOpen: number[], edits: Record<number, string>, original: Record<number, string | null>):
  Record<string, string> {
  const out: Record<string, string> = {};
  for (const id of stillOpen) {
    const v = (edits[id] ?? '').trim();
    if (v && v !== (original[id] ?? '') && validDue(v)) out[String(id)] = v;
  }
  return out;
}

/** הודעת 409 מהשרת מציינת מזהה פנימי («חשבונית 13») ⇒ מציגים את מספר החשבונית שבעל העסק מכיר («חשבונית 9303»). */
export function humanizeOpenListError(msg: string, items: { id: number; number: string }[]): string {
  return msg.replace(/חשבונית (\d+)/g, (m, id) => {
    const it = items.find(i => i.id === Number(id));
    return it ? `חשבונית ${it.number}` : m;
  });
}

/** מנהל 491 (הבא של 488/490): הטוסט אחרי אישור רשימת הפתוחות — כולל כמה תזכורות הוכנו לאישור (`planned` מהשרת,
 *  מנהל 488). אין `planned` (שרת ישן) או 0 ⇒ ביט-זהה לנוסח הקודם. לא נשלח דבר — רק טיוטות שממתינות לאישור. */
export function openListSavedToast(open: number, paid: number, fixed: number, planned?: number,
  closed: readonly string[] = []): string {
  const base = `נשמר: ${open} פתוחות${paid ? ` · ${paid} סומנו כשולמו` : ''}${fixed ? ` · ${fixed} מועדים תוקנו` : ''}`;
  const tail = closedMeanwhileNote(closed);
  if (!planned) return base + tail;
  return `${base} · ${planned === 1 ? 'הוכנה תזכורת אחת שמחכה' : `הוכנו ${planned} תזכורות שמחכות`} לאישור שלך (עוד לא נשלח דבר)${tail}`;
}

// מנהל 596 («הבא (3)» של 593–595): השרת מחזיר already_closed — חשבוניות שנסגרו בין הצגת הרשימה לאישור
// («שולם» ממכשיר אחר / המקור סגר בסנכרון). היה: הטוסט ספר אותן כ«נשמר … פתוחות/סומנו כשולמו» ובעל העסק לא ידע
// שהסימון שלו לא נרשם. עכשיו: הן לא נספרות, ומופיעות בשמן (מספר חשבונית, עד 3 + «ועוד N»). ריק ⇒ ''.
export function closedMeanwhileNote(numbers: readonly string[]): string {
  if (!numbers.length) return '';
  const shown = numbers.slice(0, 3).map(n => `#${n}`).join(', ');
  const more = numbers.length > 3 ? ` ועוד ${numbers.length - 3}` : '';
  return ` · ${numbers.length === 1 ? 'חשבונית אחת נסגרה' : `${numbers.length} חשבוניות נסגרו`} בינתיים במקום אחר ולא שונו: ${shown}${more}`;
}

/** מנהל 596: פיצול המסומנות לפי תשובת השרת — מה באמת נשמר ומה נסגר בינתיים (שרת ישן בלי already_closed ⇒ הכול נשמר). */
export function splitConfirmResult(open: readonly number[], paid: readonly number[],
  alreadyClosed: readonly number[] | undefined, numberOf: (id: number) => string | undefined) {
  const gone = new Set(alreadyClosed ?? []);
  const closed = [...new Set([...open, ...paid].filter(id => gone.has(id)))].map(id => numberOf(id) ?? String(id));
  return { open: open.filter(id => !gone.has(id)).length, paid: paid.filter(id => !gone.has(id)).length, closed };
}
