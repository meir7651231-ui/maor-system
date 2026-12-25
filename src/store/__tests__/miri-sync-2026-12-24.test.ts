/**
 * רצ'ט — שם/כמות/הערה שהוקלדו לפני שהחיבור לענן הושלם, או בזמן שהגיע עדכון ממחשב
 * אחר לאותו כרטיס, לא נדרסים (מאור, 24.12.2026). לפני התיקון «הענן מנצח» חל על
 * הכרטיס כולו, ומה שהוקלד נעלם בשקט. נתונים מדומים בלבד.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { emptyAyin, emptyDb, type Db, type Supporter } from '../../types/domain';
import type { DbDiff } from '../../lib/cloud-diff';
import type { RemotePartial } from '../../lib/cloud';

const store = new Map<string, string>();
vi.stubGlobal('localStorage', {
  getItem: (k: string) => store.get(k) ?? null,
  setItem: (k: string, v: string) => void store.set(k, v),
  removeItem: (k: string) => void store.delete(k),
});

const pushed: DbDiff[] = [];
let cloudReturn: Db | null = null;
let duringPull: (() => void) | null = null;
let duringPush: (() => void) | null = null;
let remote: ((p: RemotePartial) => void) | null = null;

vi.mock('../../lib/cloud', () => ({
  pullAll: async () => { duringPull?.(); return cloudReturn; },
  pushDiff: async (d: DbDiff) => { pushed.push(d); duringPush?.(); },
  subscribeAll: (cb: (p: RemotePartial) => void) => { remote = cb; return () => {}; },
  donationSplitActive: () => false,
  supEnforceActive: () => false,
  pushDonations: () => Promise.resolve(),
}));

type Name = { id: string; name: string; eyes?: string; note?: string };
const sup = (names: Name[], extra: Record<string, unknown> = {}): Supporter =>
  ({ id: 's1', name: 'תורם א', phone: '1', notes: '', donations: [], count: 0, ils: 0, usd: 0, ayin: { ...emptyAyin(), names }, ...extra }) as unknown as Supporter;
const dbOf = (s: Supporter): Db => ({ ...emptyDb(), supporters: [s] });
const n = (id: string, name: string, eyes = '', note = ''): Name => ({ id, name, eyes, note });
const names = (db: Db) => (db.supporters[0].ayin?.names ?? []) as unknown as Name[];
const doc = (s: Supporter): RemotePartial => ({ col: 'supporters', docs: [{ id: 's1', data: JSON.parse(JSON.stringify(s)), deleted: false }] });

let live: Db;
let sync: typeof import('../cloudSync');
const hooks = () => ({ getDb: () => live, setDbFromRemote: (d: Db) => { live = d; }, toast: () => {}, setStatus: () => {} });
const edit = (s: Supporter) => { const prev = live; live = { ...live, supporters: [s] }; sync.cloudOnDbChange(prev, live); };

beforeEach(async () => {
  vi.useRealTimers();
  store.clear();
  pushed.length = 0;
  cloudReturn = duringPull = duringPush = remote = null;
  vi.resetModules();
  sync = await import('../cloudSync');
});

describe('✍️ מה שהוקלד לא נדרס בסנכרון', () => {
  it('הקלדה לפני שהחיבור הושלם נשמרת ונדחפת, ומה שנוסף במחשב השני מגיע', async () => {
    live = dbOf(sup([n('a', 'שם 1')]));
    cloudReturn = dbOf(sup([n('a', 'שם 1'), n('c', 'שם ממחשב ב')], { phone: '2' }));
    duringPull = () => edit(sup([n('a', 'שם 1', '7', 'הערה 1'), n('b', 'שם 2', '3', 'הערה 2')]));
    await sync.startCloudSync(hooks());
    expect(names(live)).toEqual([n('a', 'שם 1', '7', 'הערה 1'), n('c', 'שם ממחשב ב'), n('b', 'שם 2', '3', 'הערה 2')]);
    expect(live.supporters[0].phone).toBe('2');
    expect(names({ supporters: [pushed[0].sets[0].data] } as unknown as Db)).toEqual(names(live));
  });

  it('התוכנה נסגרה לפני שהחיבור הושלם ⇒ ההקלדה שורדת גם בפתיחה הבאה', async () => {
    live = dbOf(sup([n('a', 'שם 1')]));
    edit(sup([n('a', 'שם 1', '7', 'הערה 1')]));
    vi.resetModules(); // פתיחה מחדש: הזיכרון ריק, האחסון נשאר
    sync = await import('../cloudSync');
    cloudReturn = dbOf(sup([n('a', 'שם 1')]));
    await sync.startCloudSync(hooks());
    expect(names(live)).toEqual([n('a', 'שם 1', '7', 'הערה 1')]);
    expect(store.size).toBe(0); // אושר בענן ⇒ הרשימה מתרוקנת
  });

  it('עדכון ממחשב אחר לאותו כרטיס בזמן שההקלדה עוד לא נשלחה ⇒ שניהם נשמרים', async () => {
    live = dbOf(sup([n('a', 'שם 1'), n('b', 'שם 2')]));
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    vi.useFakeTimers();
    edit(sup([n('a', 'שם 1', '7'), n('b', 'שם 2')]));
    remote!(doc(sup([n('a', 'שם 1'), n('b', 'שם 2', '', 'הערה ממחשב ב')])));
    expect(names(live)).toEqual([n('a', 'שם 1', '7'), n('b', 'שם 2', '', 'הערה ממחשב ב')]);
    await vi.advanceTimersByTimeAsync(900);
    expect(names({ supporters: [pushed.at(-1)!.sets[0].data] } as unknown as Db)).toEqual(names(live));
  });

  it('הד של מה שנשלח לא מוחק הקלדה שהמשיכה בינתיים באותו שדה', async () => {
    live = dbOf(sup([n('a', 'שם 1')]));
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    vi.useFakeTimers();
    const half = sup([n('a', 'שם 1', '', 'הער')]);
    edit(half);
    duringPush = () => { duringPush = null; edit(sup([n('a', 'שם 1', '', 'הערה מלאה')])); remote!(doc(half)); };
    await vi.advanceTimersByTimeAsync(900);
    expect(names(live)[0].note).toBe('הערה מלאה');
    await vi.advanceTimersByTimeAsync(900);
    expect(names({ supporters: [pushed.at(-1)!.sets[0].data] } as unknown as Db)[0].note).toBe('הערה מלאה');
  });

  it('מחיקת שם אחד לפני החיבור מוחקת רק אותו, ולא קמה לתחייה', async () => {
    live = dbOf(sup([n('a', 'שם 1'), n('b', 'שם 2'), n('c', 'שם 3')]));
    cloudReturn = live;
    duringPull = () => edit(sup([n('a', 'שם 1'), n('c', 'שם 3')]));
    await sync.startCloudSync(hooks());
    expect(names(live).map((x) => x.id)).toEqual(['a', 'c']);
  });

  it('בלי עריכה מקומית הענן מנצח כמו קודם; שדות-כסף מחוץ למיזוג', async () => {
    live = dbOf(sup([n('a', 'ישן')], { donations: [{ rid: 'R-1', amount: 5 }], count: 1, ils: 5 }));
    cloudReturn = dbOf(sup([n('a', 'חדש')], { donations: [{ rid: 'R-1', amount: 9 }], count: 1, ils: 9 }));
    await sync.startCloudSync(hooks());
    expect(names(live)[0].name).toBe('חדש');
    // עריכת-סכום מקומית בתרומה קיימת: אותה התנהגות כמו לפני התיקון (הענן מנצח על rid קיים)
    vi.useFakeTimers();
    edit(sup([n('a', 'חדש', '4')], { donations: [{ rid: 'R-1', amount: 7 }], count: 1, ils: 9 }));
    remote!(doc(cloudReturn.supporters[0]));
    expect(names(live)[0].eyes).toBe('4');
    expect(live.supporters[0].donations[0].amount).toBe(9);
  });
});
