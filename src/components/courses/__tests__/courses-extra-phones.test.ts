/**
 * ratchet — 📞 טלפון-הקשר בחוגים מכיר "טלפון נוסף" ו"טלפונים נוספים" (לילה 18.12.2026).
 * 🐛 הבאג: הודעה-לכיתה (broadcast) ומרכז-הגבייה (collection) לקחו רק `f.phone || m.phone`.
 * משפחה שהמספר שלה נשמר רק ב-phone2 או ב-phones[] (13.10 / מיזוג-כפולים) הופיעה
 * "בלי טלפון" ⇒ בלי כפתור-וואטסאפ, מחוץ ל"העתקת טלפונים", ובלי תזכורת-חוב.
 * התיקון: `familyContactPhone` — ראשי → של החבר/ה (ביט-זהה לקודם) → ואז נוסף/phones[].
 */
import { describe, expect, it } from 'vitest';
import type { Db, Enrollment, Family } from '../../../types/domain';
import { emptyDb } from '../../../types/domain';
import { familyContactPhone } from '../../families/lib';
import { classContacts, classPhonesText } from '../broadcast';
import { collectionCsvRows, collectionList } from '../collection';
import bcSrc from '../broadcast.ts?raw';
import colSrc from '../collection.ts?raw';

function enr(over: Partial<Enrollment>): Enrollment {
  return {
    id: 'e1', memberId: 'm1', courseId: 'c1', plan: 'monthly', purchased: 0, used: 0, group: '',
    absences: [], payments: [], totalDue: 100, dueDate: '', status: 'active', note: '', enrolledAt: '2026-01-01', ...over,
  };
}
function fam(id: string, over: Partial<Family>, members: { id: string; first: string; phone?: string }[]): Family {
  return { id, name: 'משפחת ' + id, phone: '', phone2: '', createdAt: '2026-01-01', status: 'active', members, ...over } as unknown as Family;
}

function db(): Db {
  return {
    ...emptyDb(),
    courses: [{ id: 'c1', name: 'ציור' }] as unknown as Db['courses'],
    families: [
      fam('f1', { phone: '0501111111', phone2: '0509999999', phones: [{ num: '0508888888' }] as Family['phones'] }, [{ id: 'm1', first: 'דנה' }]),
      fam('f2', { phone2: '0502222222' }, [{ id: 'm2', first: 'רון' }]), // רק "טלפון נוסף"
      fam('f3', { phones: [{ num: '  ' }, { num: '0503333333' }] as Family['phones'] }, [{ id: 'm3', first: 'מאיה' }, { id: 'm5', first: 'נועם' }]), // רק phones[]
      fam('f4', { phones: [{ num: '0504444444' }] as Family['phones'] }, [{ id: 'm4', first: 'איתי', phone: '0507777777' }]), // טלפון-חבר קודם לנוספים
      fam('f6', {}, [{ id: 'm6', first: 'גיל' }]), // באמת בלי טלפון
    ],
    enrollments: [
      enr({ id: 'a', memberId: 'm1' }),
      enr({ id: 'b', memberId: 'm2' }),
      enr({ id: 'c', memberId: 'm3' }),
      enr({ id: 'c2', memberId: 'm5' }), // אח של m3 — אותה משפחה
      enr({ id: 'd', memberId: 'm4' }),
      enr({ id: 'e', memberId: 'm6' }),
    ],
  };
}

describe('📞 familyContactPhone — סדר-העדיפות', () => {
  it('ראשי קודם לכול; אחריו טלפון-החבר/ה (כמו תמיד)', () => {
    expect(familyContactPhone({ phone: '050', phone2: '051', phones: [{ num: '052' }] as Family['phones'] }, { phone: '053' })).toBe('050');
    expect(familyContactPhone({ phone: '', phone2: '051' }, { phone: '053' })).toBe('053');
  });
  it('בלי ראשי ובלי טלפון-חבר ⇒ נוסף, ואז הראשון הלא-ריק ב-phones[]', () => {
    expect(familyContactPhone({ phone: '', phone2: '051', phones: [{ num: '052' }] as Family['phones'] })).toBe('051');
    expect(familyContactPhone({ phone: '', phone2: '', phones: [{ num: ' ' }, { num: '052' }] as Family['phones'] }, {})).toBe('052');
  });
  it('אין אף מספר / phones פגום ⇒ מחרוזת ריקה, בלי קריסה', () => {
    expect(familyContactPhone({ phone: '', phone2: '' })).toBe('');
    expect(familyContactPhone({ phone: '', phone2: '', phones: 'x' as unknown as Family['phones'] })).toBe('');
  });
});

describe('📢 הודעה-לכיתה — משפחה עם מספר רק ב"נוספים" מקבלת הודעה', () => {
  it('classContacts: phone2 / phones[] משמשים כשאין ראשי; ראשי וטלפון-חבר לא זזים', () => {
    const cc = classContacts(db(), 'c1');
    expect(cc.map((c) => c.phone)).toEqual(['0501111111', '0502222222', '0503333333', '0507777777', '']);
  });
  it('דדופ-משפחה ממשיך לעבוד גם על מספר-נוסף (אח+אחות = הודעה אחת)', () => {
    expect(classContacts(db(), 'c1').filter((c) => c.phone === '0503333333')).toHaveLength(1);
  });
  it('classPhonesText: המספרים-הנוספים נכנסים ל"העתקת טלפונים"', () => {
    expect(classPhonesText(classContacts(db(), 'c1'))).toBe('0501111111, 0502222222, 0503333333, 0507777777');
  });
});

describe('💰 מרכז-הגבייה — חייב עם מספר רק ב"נוספים" מקבל תזכורת', () => {
  it('collectionList: אותו סדר-עדיפות', () => {
    const byId = Object.fromEntries(collectionList(db()).map((r) => [r.id, r.phone]));
    expect(byId).toEqual({ a: '0501111111', b: '0502222222', c: '0503333333', c2: '0503333333', d: '0507777777', e: '' });
  });
  it('CSV: עמודת-הטלפון מתמלאת', () => {
    const rows = collectionCsvRows(collectionList(db()));
    expect(rows.slice(1).map((r) => r[2]).filter(Boolean)).toHaveLength(5);
  });
});

describe('🛡 הגנות-מקור — שני המנועים דרך מקור-אמת אחד', () => {
  it('broadcast + collection קוראים ל-familyContactPhone ולא בונים נפילה משלהם', () => {
    for (const src of [bcSrc, colSrc]) {
      expect(src).toContain('familyContactPhone(f, m)');
      expect(src).not.toMatch(/f\.phone \|\| m\.phone/);
    }
  });
});
