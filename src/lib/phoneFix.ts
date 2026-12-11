/**
 * «📞 תיקון טלפונים אוטומטי» (הגדרות ← בדיקת תקינות) — ליבה טהורה.
 *
 * 🐛 עד 5.12.2026: הכפתור תיקן רק phone/phone2 של המשפחה ושל בני-המשפחה. מספר שנשמר
 * ב"טלפונים נוספים" (Family.phones[], בקשת-בעלים 13.10) לא תוקן — אף שבדיקת-התקינות
 * (#547) כבר מדווחת עליו. ⇒ המשתמש ראה ממצא, לחץ "תיקון", והממצא נשאר.
 *
 * עכשיו גם phones[].num עובר את אותו formatIsraeliPhone. מספר בינ"ל מפורש (+… / 00…)
 * שאינו ישראלי (972) מדולג — כמו בבדיקת-התקינות; אחרת מספר זר קצר היה "מקבל 0" ונהרס.
 * phone/phone2 — ביט-זהה להתנהגות הקודמת.
 */
import type { Family } from '../types/domain';
import { formatIsraeliPhone } from './validate';

/** מספר בינ"ל מפורש שאינו ישראלי — לא נוגעים. */
function isForeign(v: string): boolean {
  const s = String(v || '').trim();
  if (!/^(\+|00)/.test(s)) return false;
  const d = s.replace(/\D/g, '');
  return !(d.startsWith('972') || d.startsWith('00972'));
}

/** מחזיר את המשפחה המתוקנת ומספר הטלפונים ששונו. אם לא שונה דבר — אותו אובייקט. */
export function fixFamilyPhones(f: Family): { family: Family; changed: number } {
  let n = 0;
  const fix = (v: string) => {
    const nv = formatIsraeliPhone(v);
    if (nv !== String(v || '').trim() && nv) n++;
    return nv || v;
  };
  const phone = fix(f.phone);
  const phone2 = fix(f.phone2);
  const members = f.members.map((m) => ({ ...m, phone: fix(m.phone), phone2: fix(m.phone2) }));
  let phones = f.phones;
  if (Array.isArray(f.phones)) {
    let touched = false;
    const next = f.phones.map((p) => {
      if (!p || typeof p.num !== 'string' || isForeign(p.num)) return p;
      const num = fix(p.num);
      if (num === p.num) return p;
      touched = true;
      return { ...p, num };
    });
    if (touched) phones = next;
  }
  // אותו אובייקט רק כשאין שום שינוי-ערך (גם לא קיצוץ-רווחים, שהקוד הקודם ביצע תמיד)
  const same =
    phone === f.phone && phone2 === f.phone2 && phones === f.phones &&
    members.every((m, i) => m.phone === f.members[i].phone && m.phone2 === f.members[i].phone2);
  if (same) return { family: f, changed: n };
  const family: Family = { ...f, phone, phone2, members };
  if (phones !== undefined) family.phones = phones;
  return { family, changed: n };
}
