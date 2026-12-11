/**
 * ratchet — באג #15 (הכרעת בעלים "הכי הרבה תמורה" = אפס אובדן): ייבוא JSON דילג
 * בשקט על משפחה באותו שם *בלי טלפון* (famKey='שם|') וכך איבד משפחות. התיקון:
 * מדלגים רק על כפילות מאומתת (שם+טלפון); בלי טלפון ⇒ מוסיפים (כמו מסלול ה-CSV).
 * הגנת-מקור על התנאי במסלול ה-JSON.
 */
import { describe, expect, it } from 'vitest';
import importSrc from '../ImportSection.tsx?raw';
import { familyDupKeys } from '../../../lib/importDedup';
import { emptyFamily } from '../../../types/domain';

describe('🛡 ratchet — ייבוא JSON: משפחה בלי טלפון מתווספת (לא מדולגת)', () => {
  it('הדילוג מותנה ב-normalizePhone (רק כפילות מאומתת מדולגת)', () => {
    // התנאי: מוסיפים אם אין כפילות מאומתת. מ-4.12.2026 הכפילות נבדקת על **כל** טלפוני-המשפחה
    // (familyDupKeys — ראשי/נוסף/phones[]); משפחה בלי שום טלפון ⇒ אין מפתחות ⇒ .some=false ⇒ מתווספת.
    expect(importSrc).toContain('parsed.families.filter((f) => !familyDupKeys(f).some((k) => existing.has(k)))');
    expect(familyDupKeys({ ...emptyFamily(), name: 'כהן', phone: '', phone2: '' })).toEqual([]);
    // הבאג הישן — סינון גורף לפי famKey בלבד — לא קיים יותר
    expect(importSrc).not.toContain('parsed.families.filter((f) => !existing.has(famKey(f.name, f.phone)))');
  });
});

describe('🛡 ratchet — ייבוא JSON: ברירת-מחדל מדד-אמינות = 700 הקנונית', () => {
  it('משפחה מיובאת בלי cred נזרעת 700 (emptyFamily) — לא 500', () => {
    // הבאג: המסלול זרע {score:500} בעוד הקנון בכל המשטחים (emptyFamily/כרטיס/finder/
    // בית) הוא 700 — בסיס-לקוחות מהגר שלם נולד "טעון שיפור", נקודה אחת בלבד מעל
    // סף-הסיכון (CRED_RED_THRESHOLD=500), במקום בדרגה הניטרלית.
    expect(importSrc).toContain('cred: f.cred ?? { score: 700, log: [] }');
    expect(importSrc).not.toContain('score: 500');
  });
});
