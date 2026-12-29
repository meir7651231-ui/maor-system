/**
 * שליחה-מרובה — טהור, ‏ללא רשת/DOM.
 * נבנה לבקשת-בעלים 25.8: "אפשרות לשליחה מרובה של וואטסאפ ומיילים".
 *
 * הכללים:
 * - מייל: דדופ לפי כתובת מנורמלת (lowercase+trim); שורות בלי מייל מסוננות.
 * - וואטסאפ: דדופ לפי-ספרות (‏waDigits) — שני-תורמים-אותו-טלפון = הודעה-אחת;
 *   שורות בלי טלפון-תקין (`waDigits==null`) מסוננות.
 * - הסינון-קודם-דדופ ⇒ הספירה שמוצגת בכפתור/במודאל = מספר-הנמענים בפועל
 *   (לא מספר-המסומנים) ⇒ המזכירה רואה אמת ולא צריכה לנחש כמה יישלח.
 */
import { waDigits } from './wa';

export interface BulkMailRow {
  id: string;
  name: string;
  email: string;
}
export interface BulkWaRow {
  id: string;
  name: string;
  phone: string;
  digits: string; // '972…' — מוכן ל-wa.me
}

/** מנרמל כתובת-מייל להשוואת-דדופ (case-insensitive, ‏trim). */
export function normEmail(s: string): string {
  return (s || '').trim().toLowerCase();
}

/** נמעני-מייל מרוכזים — מסונן ומדוד. שומר את השם/מזהה של ה**ראשון** באותה כתובת. */
export function bulkMailRecipients<T extends { id: string; name: string; email?: string }>(
  sups: readonly T[],
): BulkMailRow[] {
  const seen = new Set<string>();
  const out: BulkMailRow[] = [];
  for (const sp of sups) {
    const e = normEmail(sp.email || '');
    if (!e || !e.includes('@')) continue;
    if (seen.has(e)) continue;
    seen.add(e);
    out.push({ id: sp.id, name: sp.name || '', email: sp.email!.trim() });
  }
  return out;
}

/** המספר שאליו נשלח הוואטסאפ: הראשי אם תקין (ביט-זהה להיום); אחרת מתוך "טלפונים נוספים" —
 *  קודם מספר שסומן וואטסאפ, אחרת הראשון התקין. אין מספר תקין ⇒ null. טהור. */
export function bulkWaPhone(sp: { phone?: string; phones?: readonly { num?: string; wa?: boolean }[] }): { phone: string; digits: string } | null {
  const main = (sp.phone || '').trim();
  const mainDigits = waDigits(main);
  if (mainDigits) return { phone: main, digits: mainDigits };
  const extras = (sp.phones ?? []).filter((x) => !!x && typeof x.num === 'string');
  for (const x of [...extras.filter((e) => e.wa), ...extras.filter((e) => !e.wa)]) {
    const num = (x.num || '').trim();
    const digits = waDigits(num);
    if (digits) return { phone: num, digits };
  }
  return null;
}

/** נמעני-וואטסאפ מרוכזים — מסונן ומדוד לפי-ספרות.
 *  🐛 עד 19.12: רק `phone` הראשי — תורם שהמספר שלו שמור רק ב"טלפונים נוספים" (phones[], 13.10)
 *  נשר בשקט מהשליחה-המרוכזת. עכשיו נופלים ל-phones[] דרך bulkWaPhone. */
export function bulkWaRecipients<T extends { id: string; name: string; phone?: string; phones?: readonly { num?: string; wa?: boolean }[] }>(
  sups: readonly T[],
): BulkWaRow[] {
  const seen = new Set<string>();
  const out: BulkWaRow[] = [];
  for (const sp of sups) {
    const hit = bulkWaPhone(sp);
    if (!hit) continue;
    if (seen.has(hit.digits)) continue;
    seen.add(hit.digits);
    // הראשי התקין נשמר כפי-שהוא (בלי trim) — ביט-זהה לפלט ההיסטורי.
    out.push({ id: sp.id, name: sp.name || '', phone: waDigits(sp.phone || '') ? sp.phone! : hit.phone, digits: hit.digits });
  }
  return out;
}
