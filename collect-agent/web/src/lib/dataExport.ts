// מנהל 310: ייצוא כל המידע על לקוח אחד (בקשת עיון, סעיף 13) — מעל GET /customers/{cid}/data (מנהל 309).
// החלק הטהור: שם הקובץ ותוכנו. ההורדה עצמה (DOM) ב-downloadJson.
import type { Me } from '../api.ts';

/** הכרעת ראש צוות 20.11: ייצוא = בעל העסק בלבד. עובד/ת מחובר/ת ⇒ במקום הכפתור הסבר (השרת מחזיר 403).
 *  me=null (מוק/לפני טעינה) ⇒ לא חוסמים במסך; השרת אוכף. אותו דפוס כמו holdOwnerOnly/settingsOwnerOnly. */
export const exportOwnerOnly = (me: Me | null) => me?.kind === 'user' && me.owner !== true;

/** שם קובץ ASCII בלבד: מזהה הלקוח והתאריך, בלי השם.
 *  1) Chromium מתעלם מ-download="…" עם עברית ושומר «download» בלי סיומת (נתפס ב-e2e/live.mjs).
 *  2) שם לקוח בתיקיית ההורדות הוא מידע אישי גלוי; השם נמצא בתוך הקובץ. */
export function dataExportFileName(cid: number, today: string): string {
  const day = /^\d{4}-\d{2}-\d{2}$/.test(today) ? today : 'export';
  const id = Math.trunc(Number(cid));
  return `gabi-data-request-customer-${Number.isFinite(id) && id > 0 ? id : 0}-${day}.json`;
}

/** מנהל 429 (מבקר 259🟡): ייצוא כל נתוני העסק (GET /export, TERMS §9 / DPA 4.3). שם קובץ ASCII: תאריך בלבד. */
export function businessExportFileName(today: string): string {
  return `gabi-business-export-${/^\d{4}-\d{2}-\d{2}$/.test(today) ? today : 'export'}.json`;
}

/** תוכן הקובץ: JSON קריא (הזחה), כפי שהשרת החזיר — בלי להוסיף או להסיר שדות. */
export const dataExportText = (data: unknown): string => `${JSON.stringify(data, null, 2)}\n`;

/** הורדה בדפדפן (לא נבדק ב-node; מכוסה ב-e2e/live.mjs). */
export function downloadJson(fileName: string, data: unknown): void {
  downloadText(fileName, dataExportText(data), 'application/json;charset=utf-8');
}
/** מנהל 635: אותה הורדה לכל טקסט (CSV של יומן הפעולות). */
export function downloadText(fileName: string, text: string, type: string): void {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement('a');
  a.href = url; a.download = fileName;
  document.body.appendChild(a); a.click(); a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** מנהל 585 (מבקר 375 🟡 RRRR): השרת (582) מחזיר ב-`review_before_handover` הודעות שנשארו גלויות בעיון אבל ייתכן
 *  שנכתבו ע״י צד שלישי (לפני שהכתובת סומנה «מספר שגוי»). בעל העסק חייב לראות אותן **לפני** שהוא מוסר את הקובץ —
 *  האזהרה בתוך הקובץ מגיעה גם ללקוחה. קלט לא תקין ⇒ רשימה ריקה (לא מפילים את ההורדה). */
/*  מנהל 587: `hidden: true` = ההודעה **הוסתרה** בקובץ (טלפון/מייל זר) — ייתכן שהלקוחה כתבה אותה בעצמה ⇒ «לוודא». */
/*  מנהל 636 (KKKKKK): `owner_note: true` = הערה פנימית של בעל העסק (סימון/עצירת מחיקה) — הוסתרה בקובץ. */
/*  מנהל 776: `pending: true` = שורת «בדרך» (775) — נמסרה לספק ולא התקבל אישור שיצאה; גלויה בקובץ, לבדוק מול הספק. */
export type ReviewItem = { messageId: number; createdAt: string; hidden: boolean; ownerNote: boolean; pending: boolean };
export function reviewBeforeHandover(data: unknown): ReviewItem[] {
  const raw = (data as { review_before_handover?: unknown } | null)?.review_before_handover;
  if (!Array.isArray(raw)) return [];
  return raw.flatMap(r => {
    const id = Math.trunc(Number((r as { message_id?: unknown })?.message_id));
    const at = (r as { created_at?: unknown })?.created_at;
    const hidden = (r as { hidden?: unknown })?.hidden === true;
    const ownerNote = (r as { owner_note?: unknown })?.owner_note === true;
    const pending = (r as { pending?: unknown })?.pending === true;
    return Number.isFinite(id) && id > 0 ? [{ messageId: id, createdAt: typeof at === 'string' ? at : '', hidden, ownerNote, pending }] : [];
  });
}

/** מנהל 715 (מ-714): `privacy_requests_withheld` = כמה בקשות פרטיות (עיון / תיקון / מחיקה) **לא נמסרו** בקובץ כי הגיעו
 *  מהכתובת שענתה «מספר שגוי» (של אדם אחר). המספר היה רק בתוך הקובץ — בעל העסק לא ידע שחסרה שורה.
 *  רק מספר שלם חיובי אמיתי (לא "2" / true / שבר / שלילי); כל השאר ⇒ 0 (שרת ישן ⇒ המסך ביט-זהה). */
export function privacyRequestsWithheld(data: unknown): number {
  const n = (data as { privacy_requests_withheld?: unknown } | null)?.privacy_requests_withheld;
  return typeof n === 'number' && Number.isInteger(n) && n > 0 ? n : 0;
}
export function withheldCountText(n: number): string {
  return n === 1 ? 'בקשת פרטיות אחת לא נכללה' : `${n} בקשות פרטיות לא נכללו`;
}

/** הודעת הסיום אחרי ההורדה: «זה כל המידע» רק כשאין מה לבדוק; אחרת — אזהרה לפני מסירה. */
export function dataExportDoneText(name: string, reviewCount: number): string {
  if (reviewCount <= 0) return `הקובץ של ${name} ירד — זה כל המידע ששמור עליו/ה בגבי`;
  const n = reviewCount === 1 ? 'הודעה אחת' : `${reviewCount} הודעות`;
  return `הקובץ של ${name} ירד — לפני שמוסרים אותו: ${n} לבדיקה ידנית`;
}
/** מנהל 715: יש בקשות שלא נמסרו ⇒ לעולם לא «זה כל המידע». בלי בקשות כאלה — הטקסט של `dataExportDoneText` כמו שהוא. */
export function dataExportToast(name: string, reviewCount: number, withheld: number): string {
  if (withheld <= 0) return dataExportDoneText(name, reviewCount);
  const w = withheldCountText(withheld);
  if (reviewCount <= 0) return `הקובץ של ${name} ירד — לפני שמוסרים אותו: ${w} בקובץ`;
  return `${dataExportDoneText(name, reviewCount)}; ${w} בקובץ`;
}
