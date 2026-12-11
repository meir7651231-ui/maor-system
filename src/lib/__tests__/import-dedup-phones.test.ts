/**
 * ratchet — דדופ-הייבוא מכיר את כל טלפוני-הקיימות (לילה 4.12.2026).
 *
 * 🐛 הבאג: שלושה מסלולי-ייבוא (גיבוי-JSON, CSV-משפחות, אנשי-קשר VCF) בנו את
 * קבוצת-הקיימים רק מ-phone הראשי. מספר שנשמר אצל משפחה/תורם כ"טלפון נוסף"
 * (phone2 / phones[] — למשל אחרי מיזוג-כפולים) לא זוהה ⇒ אותו אדם יובא שוב ככפילות.
 */
import { describe, expect, it } from 'vitest';
import { existingFamilyKeys, existingSupporterKeys, familyDupKeys, namePhoneKey } from '../importDedup';
import { emptyFamily, type Family, type Supporter } from '../../types/domain';
import importSrc from '../../components/settings/ImportSection.tsx?raw';

const fam = (over: Partial<Family>): Family => ({ ...emptyFamily(), id: 'f', createdAt: '2024-01-01', ...over });

describe('importDedup', () => {
  it('משפחה: מפתח לכל טלפון — ראשי, phone2, phones[]; ריקים מדולגים', () => {
    const f = fam({ name: 'כהן', phone: '050-1111111', phone2: '', phones: [{ id: 'a', num: '054-3333333' }, { id: 'b', num: ' ' }] });
    expect(familyDupKeys(f)).toEqual([namePhoneKey('כהן', '050-1111111'), namePhoneKey('כהן', '054-3333333')]);
    expect(familyDupKeys(fam({ name: 'לוי', phone: '' }))).toEqual([]);
  });

  it('🐛 מספר-נוסף של קיימת (גם בצורת ‎+972‎) מזוהה ככפילות', () => {
    const keys = existingFamilyKeys([fam({ name: 'כהן', phone: '050-1111111', phones: [{ id: 'a', num: '054-3333333' }] })]);
    expect(keys.has(namePhoneKey('כהן', '0543333333'))).toBe(true);
    expect(keys.has(namePhoneKey('כהן', '+972 54-3333333'))).toBe(true);
    // המפתח הישן (ראשי) עדיין קיים — הרחבה בלבד
    expect(keys.has(namePhoneKey('כהן', '050-1111111'))).toBe(true);
    // שם אחר עם אותו טלפון — לא כפילות (השם נשאר תנאי-חובה)
    expect(keys.has(namePhoneKey('לוי', '054-3333333'))).toBe(false);
  });

  it('🐛 תורם: phones[] נכנסים לקבוצת-הקיימים', () => {
    const sp = { id: 's', name: 'ישראל ישראלי', phone: '050-2222222', phones: [{ id: 'p', num: '052-9999999' }] } as unknown as Supporter;
    const keys = existingSupporterKeys([sp]);
    expect(keys.has(namePhoneKey('ישראל ישראלי', '052-9999999'))).toBe(true);
    expect(keys.has(namePhoneKey('ישראל ישראלי', '050-2222222'))).toBe(true);
  });
});

describe('🔒 הגנת-מקור — שלושת מסלולי-הייבוא משתמשים במפתחות-כל-הטלפונים', () => {
  it('JSON + CSV-משפחות + VCF', () => {
    expect(importSrc.match(/existingFamilyKeys\(/g)?.length).toBe(3);
    expect(importSrc).toMatch(/existingSupporterKeys\(db\.supporters\)/);
    expect(importSrc).toMatch(/familyDupKeys\(f\)\.some/);
    expect(importSrc).not.toMatch(/\.map\(\(f\) => famKey\(f\.name, f\.phone\)\)/);
    expect(importSrc).not.toMatch(/contactKey\(e\.name, e\.phone\)/);
  });
});
