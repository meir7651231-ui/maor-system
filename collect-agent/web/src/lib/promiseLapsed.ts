/**
 * גבייה עיצוב (מבקר 333 — חלק העיצוב בלבד): הלקוח/ה הבטיח/ה לשלם עד תאריך, המועד עבר בלי תשלום
 * והתזכורות חזרו לתור. השרת מסמן את התזכורת ב-`promise_lapsed` (תאריך ההבטחה, ISO) — רק כשזה נכון.
 * כאן רק נוסח לבעלים. הנוסח ללקוח לא משתנה: התזכורת שתצא היא תזכורת רגילה (שינוי שלו = החלטת מוצר).
 */
export const LAPSED_ICON = '💔';

/** 2026-11-13 ⇒ 13.11 ; קלט לא תקין ⇒ null (אין סימון ולא נוסח שבור) */
export function lapsedDay(iso: string | null | undefined): string | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? '');
  if (!m) return null;
  return `${Number(m[3])}.${Number(m[2])}`;
}

/** תבניות ({d} = יום.חודש). /ui מקבל אותן דרך sync-ui-notices ⇒ NT.lapsed — נוסח אחד לשני הממשקים */
export const LAPSED_CHIP_TPL = `${LAPSED_ICON} הבטיח/ה לשלם עד {d} — עבר בלי תשלום`;
export const LAPSED_NOTE_TPL = `${LAPSED_ICON} הלקוח/ה הבטיח/ה לשלם עד {d} — המועד עבר בלי תשלום. התזכורת שתצא היא תזכורת רגילה ולא מזכירה את ההבטחה.`;

/** צ׳יפ קצר בשורת התור */
export function lapsedChip(iso: string | null | undefined): string | null {
  const d = lapsedDay(iso);
  return d ? LAPSED_CHIP_TPL.replace('{d}', d) : null;
}

/** הערה בתצוגה המקדימה, לפני האישור */
export function lapsedNote(iso: string | null | undefined): string | null {
  const d = lapsedDay(iso);
  return d ? LAPSED_NOTE_TPL.replace('{d}', d) : null;
}
