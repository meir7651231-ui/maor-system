/**
 * ratchet (לילה 5.12.2026) — «📞 תיקון טלפונים אוטומטי» מתקן גם את הטלפונים-הנוספים.
 *
 * 🐛 הבאג: `fixAllPhones` תיקן רק phone/phone2 (משפחה + בני-משפחה). מספר ב-`Family.phones[]`
 * (13.10) נשאר חסר-0 — אף שבדיקת-התקינות (#547) מדווחת עליו ⇒ "תיקון" לא מעלים את הממצא.
 * מספר זר מפורש (+1/+44/00…) לא נוגעים — אחרת מספר זר קצר היה "מקבל 0" ונהרס.
 */
import { describe, expect, it } from 'vitest';
import { fixFamilyPhones } from '../phoneFix';
import { runAudit } from '../audit';
import { emptyDb, emptyFamily } from '../../types/domain';
import type { Family } from '../../types/domain';

const fam = (over: Partial<Family>): Family => ({
  ...emptyFamily(), id: 'a', name: 'כהן', createdAt: '2020-01-01', city: 'בני ברק', address: 'רח 1', ...over,
});

describe('📞 תיקון טלפונים · phones[]', () => {
  it('מספר-נוסף חסר 0 ⇒ מתוקן ונספר', () => {
    const f = fam({ phone: '050-1111111', phones: [{ id: 'p', num: '527654321', label: 'בית', wa: true }] });
    const r = fixFamilyPhones(f);
    expect(r.changed).toBe(1);
    expect(r.family.phones).toEqual([{ id: 'p', num: '052-7654321', label: 'בית', wa: true }]);
    expect(r.family.phone).toBe('050-1111111');
  });

  it('קידומת +972 בנוספים ⇒ מקומי', () => {
    const r = fixFamilyPhones(fam({ phones: [{ id: 'p', num: '+972 52 765 4321' }] }));
    expect(r.family.phones![0].num).toBe('052-7654321');
  });

  it('מספר זר מפורש (+1 / 00 44 / +7 קצר) — לא נוגעים', () => {
    const phones = [
      { id: '1', num: '+1 212 555 1234' },
      { id: '2', num: '0044 20 7946 0958' },
      { id: '3', num: '+7 9123456' },
    ];
    const f = fam({ phone: '050-1111111', phones });
    const r = fixFamilyPhones(f);
    expect(r.changed).toBe(0);
    expect(r.family).toBe(f);
  });

  it('אין מה לתקן ⇒ אותו אובייקט (אין כתיבה מיותרת), phones חסר נשאר חסר', () => {
    const f = fam({ phone: '050-1111111' });
    const r = fixFamilyPhones(f);
    expect(r.family).toBe(f);
    expect('phones' in r.family && r.family.phones !== undefined).toBe(false);
  });

  it('phone/phone2/בני-משפחה — כמו קודם (השלמת 0 + קיצוץ רווחים)', () => {
    const f = fam({
      phone: '501234567', phone2: ' 03-1234567 ',
      members: [{ ...emptyFamily().members[0], id: 'm', name: 'א', phone: '541112222', phone2: '' } as Family['members'][number]],
    });
    const r = fixFamilyPhones(f);
    expect(r.family.phone).toBe('050-1234567');
    expect(r.family.phone2).toBe('03-1234567');
    expect(r.family.members[0].phone).toBe('054-1112222');
    expect(r.changed).toBe(2);
  });

  it('round-trip: ממצא-הטלפון של בדיקת-התקינות נעלם אחרי התיקון', () => {
    const f = fam({ phone: '050-1111111', phones: [{ id: 'p', num: '527654321' }] });
    const phoneIssues = (x: Family) =>
      runAudit({ ...emptyDb(), families: [x] }).filter((i) => /527654321|052-7654321/.test(JSON.stringify(i)));
    expect(phoneIssues(f).length).toBeGreaterThan(0);
    expect(phoneIssues(fixFamilyPhones(f).family)).toEqual([]);
  });
});
