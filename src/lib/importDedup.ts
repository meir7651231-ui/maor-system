/**
 * מפתחות-כפילות לייבוא (גיבוי-JSON · CSV-משפחות · אנשי-קשר VCF) — טהור.
 *
 * מפתח = שם מנורמל + טלפון מנורמל (normalizePhone). לכל רשומה קיימת נבנה מפתח
 * **לכל אחד מהטלפונים שלה** — ראשי, נוסף (phone2) ו"טלפונים נוספים" (phones[],
 * בקשת-בעלים 13.10).
 * 🐛 עד 4.12.2026: מסלולי-הייבוא בנו מפתח רק מ-phone הראשי ⇒ איש-קשר/משפחה
 * שהמספר שלהם שמור אצל הקיימת כטלפון-נוסף (למשל אחרי מיזוג-כפולים) יובאו שוב ככפילות.
 * הרחבה בלבד: כל מפתח ישן עדיין נוצר; השם נשאר תנאי-חובה.
 */
import type { Family, Supporter } from '../types/domain';
import { normalizePhone, normSearch } from './validate';
import { allFamilyPhones } from '../components/families/lib';
import { allSupPhones } from '../components/supporters/lib';

/** מפתח זיהוי כפילויות: שם מנורמל + טלפון מנורמל (זהה למפתח ההיסטורי famKey/contactKey). */
export function namePhoneKey(name: string, phone: string): string {
  return normSearch(name) + '|' + normalizePhone(phone);
}

/** כל המפתחות של משפחה — מפתח פר-טלפון (ראשי/נוסף/phones[]); טלפונים ריקים מדולגים. */
export function familyDupKeys(f: Pick<Family, 'name' | 'phone' | 'phone2' | 'phones'>): string[] {
  return allFamilyPhones(f)
    .filter((p) => normalizePhone(p))
    .map((p) => namePhoneKey(f.name, p));
}

/** כל המפתחות של תורם — הראשי + phones[]. */
export function supporterDupKeys(sp: Supporter): string[] {
  return allSupPhones(sp)
    .filter((r) => normalizePhone(r.num))
    .map((r) => namePhoneKey(sp.name, r.num));
}

/** קבוצת-המפתחות של כל הרשומות הקיימות. */
export function existingFamilyKeys(families: Family[]): Set<string> {
  return new Set(families.flatMap(familyDupKeys));
}
export function existingSupporterKeys(supporters: Supporter[]): Set<string> {
  return new Set(supporters.flatMap(supporterDupKeys));
}
