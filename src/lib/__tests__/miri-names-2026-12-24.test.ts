/**
 * רצ'ט — 🧿 שמות/כמות/הערה (24.12.2026, בקשות מירי ממאור החסד, אחרי שתיקון 13.12 לא סגר אותן):
 *  (1) «כשכותבים למישהו משהו בהערה בכרטיסייה שלו זה נהיה לכולם אותו דבר» — טיוטות-הכרטיס עברו לאדם הבא
 *      (החיפוש המהיר מחליף כרטיס בלי unmount), ויציאה מהשדה שמרה אותן עליו.
 *  (3) «אי אפשר לכתוב ביום אחד 2 שמות» — אחרי "הושלם" לא היה איפה להוסיף שם.
 *  (4) «לא נשמרת כל היסטוריית השמות» — "מחזור חדש" ומיזוג כרטיסים מחקו שמות; כמות שהוקלדה בשורה לא נרשמה.
 * ההתנהגות על המסך: e2e/miri-names-smoke.mjs.
 */
import { beforeEach, describe, expect, it } from 'vitest';
import { ayinAllRows, ayinDailyRows, ayinNameHistory, mergeAyinCases, upsertEyesLog } from '../ayin';
import { mergeSupporterInto } from '../dedup';
import { migrate } from '../../store/persist';
import { sanitizeIncoming } from '../cloud-merge';
import { useApp } from '../../store/useApp';
import { emptyAyin, emptyDb, type AyinCase, type AyinName, type Db, type Supporter } from '../../types/domain';
import type { OrgConfig } from '../../types/config';
import supportersViewSrc from '../../components/supporters/SupportersView.tsx?raw';
import supporterCardSrc from '../../components/supporters/SupporterCard.tsx?raw';
import familiesViewSrc from '../../components/families/FamiliesView.tsx?raw';
import coordinatorsSrc from '../../components/tzedaka/CoordinatorsTab.tsx?raw';
import dialerSrc from '../../components/dialer/DialerModal.tsx?raw';

const cfg = { features: {}, terms: {} } as unknown as OrgConfig;
const nm = (id: string, name: string, eyes: number | '' = '', note?: string, done = false): AyinName => ({ id, name, eyes, done, ...(note ? { note } : {}) });
const ay = (over: Partial<AyinCase>): AyinCase => ({ ...emptyAyin(), ...over });
const sup = (id: string, ayin?: AyinCase): Supporter =>
  ({ id, name: 'כרטיס ' + id, phone: '', email: '', address: '', idNum: '', cat: '', donations: [], count: 0, ils: 0, usd: 0, first: '', last: '', nextDate: '', ...(ayin ? { ayin } : {}) }) as unknown as Supporter;
const seed = (...supporters: Supporter[]) => useApp.setState({ db: { ...emptyDb(), seq: 50, supporters } as Db });
const cur = (i = 0) => useApp.getState().db.supporters[i].ayin!;
const st = () => useApp.getState();

describe('(1) טיוטות של כרטיס אחד לא עוברות לכרטיס הבא — key לפי ישות', () => {
  it('כל כרטיס שהחיפוש המהיר יכול להחליף נטען מחדש לפי המזהה', () => {
    expect(supportersViewSrc).toContain('<SupporterDetail key={selected.id}');
    expect(supporterCardSrc).toContain('<SupporterDetail key={props.supporter.id}');
    expect(familiesViewSrc).toContain('<FamilyDetail key={selected.id}');
    expect(coordinatorsSrc).toContain('<CoordinatorCard key={selected.id}');
    for (const src of [supportersViewSrc, supporterCardSrc]) expect(src).not.toMatch(/<SupporterDetail supporter=/);
  });
  it('החייגן מאפס את טיוטת השם/כמות/הערה כשהתור מתקדם', () => {
    expect(dialerSrc).toMatch(/draftFor !== id[\s\S]{0,120}setNameVal\(''\)[\s\S]{0,60}setEyesVal\(''\)[\s\S]{0,60}setNameNoteVal\(''\)/);
  });
});

describe('(2) כמה שמות באותו כרטיס — כל פעולה נוגעת בשורה אחת', () => {
  beforeEach(() => seed(sup('a', ay({ names: [nm('1', 'אלף', 1), nm('2', 'בית', 2), nm('3', 'גימל', 3)] })), sup('b', ay({ names: [nm('1', 'דלת', 4)] }))));
  it('שם · כמות · הערה · סימון · מחיקה — השאר, וגם הכרטיס השני עם אותו מזהה-שורה, לא משתנים', () => {
    st().ayinSetNameText('a', '2', 'בית-חדש');
    st().ayinSetNameEyes('a', '2', 9);
    st().ayinSetNameNote('a', '2', 'רק כאן');
    st().ayinToggleName('a', '2');
    expect(cur().names).toEqual([nm('1', 'אלף', 1), nm('2', 'בית-חדש', 9, 'רק כאן', true), nm('3', 'גימל', 3)]);
    st().ayinRemoveName('a', '2');
    expect(cur().names.map((n) => n.name)).toEqual(['אלף', 'גימל']);
    expect(cur(1).names).toEqual([nm('1', 'דלת', 4)]);
  });
});

describe('(3) כמה שמות באותו יום', () => {
  it('שם חדש בתיק שהושלם פותח סבב, והשמות הקודמים נשמרים במלואם', () => {
    const prev = [nm('1', 'אלף', 3, 'הערה', true), nm('2', 'בית', '', undefined, true)];
    seed(sup('a', ay({ stage: 'done', paid: true, answerPushed: true, lastTouch: '2026-12-24', names: prev, nextTalk: '2027-01-01' })));
    st().ayinAddName('a', 'גימל', 5);
    st().ayinAddName('a', 'דלת', '');
    st().ayinAddName('a', 'הא', 2);
    const a = cur();
    expect(a.names.map((n) => [n.name, n.eyes])).toEqual([['גימל', 5], ['דלת', ''], ['הא', 2]]);
    expect(new Set(a.names.map((n) => n.id)).size).toBe(3);
    expect(a.past).toEqual([{ date: '2026-12-24', names: prev }]);
    expect([a.stage, a.paid, a.answerPushed]).toEqual(['new', false, false]);
    expect(a.nextTalk).toBe('2027-01-01'); // הוספת שם לא מוחקת מועד שנקבע
  });
  it('אותו שם שוב בסבב הבא — מותר; שם ריק — לא פותח סבב', () => {
    seed(sup('a', ay({ stage: 'done', names: [nm('1', 'אלף', 3)] })));
    st().ayinAddName('a', '   ', '');
    expect(cur().stage).toBe('done');
    st().ayinAddName('a', 'אלף', 1);
    expect(cur().names.map((n) => n.name)).toEqual(['אלף']);
    expect(cur().past![0].names[0].eyes).toBe(3);
  });
});

describe('(4) כל היסטוריית השמות נשמרת', () => {
  it('מחזור חדש מעביר את השמות להיסטוריה (גם בלי כמות) — ושורד טעינה וענן', () => {
    const names = [nm('1', 'אלף'), nm('2', 'בית', 4, 'הערה')];
    seed(sup('a', ay({ stage: 'eyes', lastTouch: '2026-12-20', names })));
    st().ayinRestart('a');
    st().ayinRestart('a'); // סבב ריק לא מוסיף רשומה ריקה
    expect(cur().names).toEqual([]);
    expect(cur().past).toEqual([{ date: '2026-12-20', names }]);
    const plain = JSON.parse(JSON.stringify(st().db)) as Db;
    expect(migrate(plain)!.supporters[0].ayin!.past).toEqual([{ date: '2026-12-20', names }]);
    expect((sanitizeIncoming('supporters', plain.supporters[0] as never).ayin as AyinCase).past).toEqual([{ date: '2026-12-20', names }]);
  });
  it('תיק שהושלם מציג גם את השמות שלו; תיק פתוח — רק סבבים שנסגרו', () => {
    const past = [{ date: '2026-12-01', names: [nm('0', 'ותיק', 1)] }];
    expect(ayinNameHistory(ay({ stage: 'done', lastTouch: '2026-12-24', names: [nm('1', 'אלף', 2)], past })).map((r) => r.names[0].name)).toEqual(['אלף', 'ותיק']);
    expect(ayinNameHistory(ay({ stage: 'eyes', names: [nm('1', 'אלף', 2)], past }))).toBe(past);
  });
  it('כמות שהוקלדה בשורה נרשמת — רישום אחד לשם ליום, בלי לגעת בשם אחר', () => {
    const D = '2026-12-24';
    let log = upsertEyesLog([{ date: D, eyes: 5, name: 'בית' }], 'אלף', 1, D);
    log = upsertEyesLog(log, 'אלף', 12, D);
    expect(log).toEqual([{ date: D, eyes: 12, name: 'אלף' }, { date: D, eyes: 5, name: 'בית' }]);
    expect(upsertEyesLog(log, 'אלף', '', D)).toEqual([{ date: D, eyes: 5, name: 'בית' }]);
    const old = [{ date: '2026-12-01', eyes: 12, name: 'אלף' }];
    expect(upsertEyesLog(old, 'אלף', 12, D)).toEqual(old); // הקלדה חוזרת של אותה כמות
  });
  it('דרך ה-store: כמות בשורה + תיקון-שם באותו יום', () => {
    seed(sup('a', ay({ names: [nm('1', 'אלף'), nm('2', 'בית')] })));
    st().ayinSetNameEyes('a', '1', 1);
    st().ayinSetNameEyes('a', '1', 12);
    st().ayinSetNameEyes('a', '2', 3);
    st().ayinSetNameText('a', '1', 'אלפא');
    expect(cur().log.map((l) => [l.name, l.eyes])).toEqual([['בית', 3], ['אלפא', 12]]);
  });
  it('הדוח המלא כולל שמות מסבבים שנסגרו, והיומי — סבב שנסגר היום', () => {
    const s = sup('a', ay({ stage: 'new', lastTouch: '2026-12-24', names: [nm('9', 'חדש')], past: [{ date: '2026-12-24', names: [nm('1', 'אלף', 3, 'הערה', true)] }, { date: '2026-12-01', names: [nm('2', 'בית')] }] }));
    expect(ayinAllRows(cfg, [s]).slice(1).map((r) => r[2])).toEqual(['חדש', 'אלף', 'בית']);
    const daily = ayinDailyRows(cfg, [s], '2026-12-24')[1][4] as string;
    expect(daily).toContain('אלף');
    expect(daily).not.toContain('בית');
  });
});

describe('מיזוג שני כרטיסים של אותה משפחה — אף שם לא נמחק', () => {
  it('שמות, כמויות, רישומים ותשובות של הכרטיס הנבלע נשמרים, עם מזהים שונים', () => {
    const k = sup('k', ay({ stage: 'eyes', names: [nm('an1', 'אלף', 1)], log: [{ date: '2026-12-02', eyes: 1, name: 'אלף' }] }));
    const d = sup('d', ay({ stage: 'eyes', names: [nm('an1', 'בית', 2, 'הערה'), nm('an2', 'אלף', 7)], log: [{ date: '2026-12-03', eyes: 2, name: 'בית' }], answers: [{ date: '2026-12-03', note: 'תשובה' }], past: [{ date: '2026-11-01', names: [nm('x', 'ותיק')] }], lastTouch: '2026-12-03' }));
    const a = mergeSupporterInto(k, d).ayin!;
    expect(a.names.map((n) => [n.name, n.eyes, n.note ?? ''])).toEqual([['אלף', 1, ''], ['בית', 2, 'הערה']]);
    expect(new Set(a.names.map((n) => n.id)).size).toBe(2);
    expect(a.log.map((l) => l.name)).toEqual(['בית', 'אלף']);
    expect(a.answers).toHaveLength(1);
    expect(a.past!.flatMap((r) => r.names.map((n) => [n.name, n.eyes]))).toEqual([['אלף', 7], ['ותיק', '']]);
  });
  it('תיק פתוח מול תיק שהושלם: הפתוח נשאר לעבודה, שמות המושלם בהיסטוריה — בשני הכיוונים', () => {
    const open = ay({ stage: 'lead', names: [nm('1', 'פתוח')] });
    const done = ay({ stage: 'done', lastTouch: '2026-12-01', names: [nm('1', 'גמור', 2)] });
    for (const m of [mergeAyinCases(open, done)!, mergeAyinCases(done, open)!]) {
      expect(m.stage).toBe('lead');
      expect(m.names.map((n) => n.name)).toEqual(['פתוח']);
      expect(m.past!.map((r) => r.names[0].name)).toEqual(['גמור']);
    }
  });
  it('שמות-לתפילה עם אותו מזהה ושם אחר לא נזרקים', () => {
    const p = (name: string) => ({ id: 'pr1', name, note: '', addedAt: '', done: false });
    const m = mergeSupporterInto({ ...sup('k'), prayerNames: [p('א')] } as Supporter, { ...sup('d'), prayerNames: [p('א'), p('ב')] } as Supporter);
    expect(m.prayerNames!.map((x) => x.name)).toEqual(['א', 'ב']);
    expect(new Set(m.prayerNames!.map((x) => x.id)).size).toBe(2);
  });
});
