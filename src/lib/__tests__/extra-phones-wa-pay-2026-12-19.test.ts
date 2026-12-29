/**
 * ratchet · סגירת סדרת phones[] (לילה 19.12.2026) — שני המקומות האחרונים שהכירו רק מספר ראשי:
 *
 * 🐛 1. וואטסאפ-מרוכז לתורמים (`bulkWaRecipients`) קרא רק `phone` ⇒ תורם שהמספר שלו שמור
 *       רק ב"טלפונים נוספים" (phones[], 13.10) נשר בשקט מהשליחה, והמונה בכפתור הראה פחות.
 * 🐛 2. קישור-התשלום בחוגים (`familyPayPerson`) קרא phone ⇒ טלפון-החבר ⇒ phone2 בלבד ⇒
 *       משפחה כזו הגיעה לעמוד-הסליקה בלי טלפון.
 *
 * האינווריאנט: מי שיש לו מספר ראשי תקין — פלט ביט-זהה להיום.
 */
import { describe, expect, it } from 'vitest';
import { bulkWaPhone, bulkWaRecipients } from '../bulkContact';
import { familyPayPerson } from '../payLink';

describe('💬 וואטסאפ-מרוכז מכיר טלפונים-נוספים', () => {
  it('ראשי תקין ⇒ ביט-זהה (גם כשיש נוספים, גם כשנוסף מסומן וואטסאפ)', () => {
    const rows = bulkWaRecipients([
      { id: 'a', name: 'א', phone: '050-1234567', phones: [{ num: '052-7654321', wa: true }] },
    ]);
    expect(rows).toEqual([{ id: 'a', name: 'א', phone: '050-1234567', digits: '972501234567' }]);
  });

  it('בלי ראשי ⇒ נופל לטלפון-נוסף (בלי התיקון: נשר)', () => {
    const rows = bulkWaRecipients([{ id: 'a', name: 'א', phone: '', phones: [{ num: '052-7654321' }] }]);
    expect(rows).toEqual([{ id: 'a', name: 'א', phone: '052-7654321', digits: '972527654321' }]);
  });

  it('ראשי לא-תקין לוואטסאפ ⇒ נופל לנוסף התקין', () => {
    expect(bulkWaPhone({ phone: '012', phones: [{ num: '052-7654321' }] })).toEqual({ phone: '052-7654321', digits: '972527654321' });
  });

  it('בין הנוספים — מספר שסומן וואטסאפ קודם, גם אם אינו הראשון', () => {
    const hit = bulkWaPhone({ phone: '', phones: [{ num: '02-6234567' }, { num: '054-1112222', wa: true }] });
    expect(hit?.digits).toBe('972541112222');
  });

  it('נוסף לא-תקין מדולג; אין אף מספר תקין ⇒ מסונן (לא מתפוצץ)', () => {
    expect(bulkWaPhone({ phone: '', phones: [{ num: '12' }, { num: '052-7654321' }] })?.digits).toBe('972527654321');
    expect(bulkWaPhone({ phone: '', phones: [{ num: '' }, {}] })).toBeNull();
    expect(bulkWaPhone({})).toBeNull();
    expect(bulkWaRecipients([{ id: 'a', name: 'א', phones: [{ num: 'abc' }] }])).toEqual([]);
  });

  it('רשומה פגומה ב-phones[] (null מהענן) לא מפילה', () => {
    const bad = { id: 'a', name: 'א', phone: '', phones: [null, { num: '052-7654321' }] as unknown as { num?: string }[] };
    expect(bulkWaRecipients([bad])).toHaveLength(1);
  });

  it('דדופ חוצה ראשי/נוסף: אותו מספר אצל שני תורמים ⇒ נמען אחד (הראשון)', () => {
    const rows = bulkWaRecipients([
      { id: 'a', name: 'א', phone: '050-1234567' },
      { id: 'b', name: 'ב', phone: '', phones: [{ num: '+972 50 123 4567' }] },
    ]);
    expect(rows.map((r) => r.id)).toEqual(['a']);
  });
});

describe('💳 קישור-תשלום בחוגים מכיר טלפונים-נוספים', () => {
  it('הסדר הקיים נשמר: ראשי ⇒ טלפון-החבר ⇒ טלפון-2 (ביט-זהה)', () => {
    const extra = [{ num: '052-9999999' }];
    expect(familyPayPerson('x', { phone: '050-1', phone2: '054-2', phones: extra }, { phone: '058-3' }).phone).toBe('050-1');
    expect(familyPayPerson('x', { phone: '', phone2: '054-2', phones: extra }, { phone: '058-3' }).phone).toBe('058-3');
    expect(familyPayPerson('x', { phone: '', phone2: '054-2', phones: extra }).phone).toBe('054-2');
  });

  it('רק טלפונים-נוספים ⇒ הראשון הלא-ריק (בלי התיקון: ריק)', () => {
    const pp = familyPayPerson('דני · לוי', { phone: ' ', phone2: '', phones: [{ num: ' ' }, { num: '052-9999999' }], email: 'f@x.co' });
    expect(pp.phone).toBe('052-9999999');
    expect('idNum' in pp).toBe(false);
  });

  it('אין משפחה / אין מספרים ⇒ ריק, לא מתפוצץ', () => {
    expect(familyPayPerson('x', undefined).phone).toBe('');
    expect(familyPayPerson('x', { phones: [] }).phone).toBe('');
  });
});
