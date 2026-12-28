/**
 * רצ'ט — «כל אחד שתורם ומעבירים לו את האשראי לא רואים את זה אצלו» (מאור, 28.12.2026).
 * חיוב שנרשם בכרטיס לפני שהסנכרון סיים להתחבר נדרס ע"י גרסת-הענן, אבל כבר סומן "טופל" ⇒ נעלם.
 * נתונים מדומים בלבד.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { emptyDb, type Db, type Enrollment, type Supporter } from '../../types/domain';
import type { DbDiff } from '../../lib/cloud-diff';
import type { RemotePartial } from '../../lib/cloud';
import { attachChargeTo, chargeDate, chargeToHist, type SyncCharge } from '../../lib/nedarimSync';
import { chargesOnCards, findLostCharges, pendingForCard } from '../../lib/liveCharges';
import appSrc from '../../App.tsx?raw';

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

const sup = (extra: Record<string, unknown> = {}): Supporter =>
  ({ id: 's1', name: 'תורם אלף', phone: '0500000001', notes: '', donations: [], count: 0, ils: 0, usd: 0, ...extra }) as unknown as Supporter;
const dbOf = (...s: Supporter[]): Db => ({ ...emptyDb(), supporters: s });
const ch = (txn: string, extra: Partial<SyncCharge> = {}): SyncCharge =>
  ({ id: 'nedarim-' + txn, amount: 180, currency: '₪', phone: '050-0000001', txnId: txn, reference: txn, d: '2026-12-28', ...extra });
const h = (txn: string, extra: Partial<SyncCharge> = {}) => chargeToHist(ch(txn, extra));
const txns = (db: Db) => (db.supporters[0].hist ?? []).map((x) => x.txn);
const doc = (s: Supporter): RemotePartial => ({ col: 'supporters', docs: [{ id: 's1', data: JSON.parse(JSON.stringify(s)), deleted: false }] });

let live: Db;
let statuses: string[] = [];
let sync: typeof import('../cloudSync');
const hooks = () => ({ getDb: () => live, setDbFromRemote: (d: Db) => { live = d; }, toast: () => {}, setStatus: (s: string) => void statuses.push(s) });
const setSups = (s: Supporter[]) => { const prev = live; live = { ...live, supporters: s }; sync.cloudOnDbChange(prev, live); };
const attach = (c: SyncCharge) => setSups(attachChargeTo(live.supporters, 's1', c).supporters);

beforeEach(async () => {
  vi.useRealTimers();
  store.clear();
  pushed.length = 0;
  statuses = [];
  cloudReturn = duringPull = duringPush = remote = null;
  vi.resetModules();
  sync = await import('../cloudSync');
});

describe('💳 חיוב-אשראי שנרשם בכרטיס לא נמחק בסנכרון', () => {
  it('נרשם לפני שהחיבור הושלם ⇒ נשאר בכרטיס ועולה לענן, לצד חיוב שהגיע ממחשב אחר', async () => {
    live = dbOf(sup({ hist: [h('1')] }));
    cloudReturn = dbOf(sup({ hist: [h('1'), h('2')] }));
    duringPull = () => attach(ch('9'));
    await sync.startCloudSync(hooks());
    expect(txns(live)).toEqual(['1', '2', '9']);
    expect(txns({ supporters: [pushed[0].sets[0].data] } as unknown as Db)).toEqual(['1', '2', '9']);
  });

  it('אותו חיוב נרשם בשני מחשבים ⇒ פעם אחת', async () => {
    live = dbOf(sup());
    cloudReturn = dbOf(sup({ hist: [h('9')] }));
    duringPull = () => attach(ch('9'));
    await sync.startCloudSync(hooks());
    expect(txns(live)).toEqual(['9']);
  });

  it('עדכון של אותו כרטיס ממחשב אחר לפני שהחיוב נשלח ⇒ החיוב נשאר', async () => {
    live = dbOf(sup());
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    vi.useFakeTimers();
    attach(ch('9'));
    remote!(doc(sup({ notes: 'הערה ממחשב ב' })));
    expect(txns(live)).toEqual(['9']);
    expect(live.supporters[0].notes).toBe('הערה ממחשב ב');
  });

  it('חיוב שהוסר במחשב אחר לא קם לתחייה', async () => {
    live = dbOf(sup({ hist: [h('1'), h('2')] }));
    cloudReturn = dbOf(sup({ hist: [h('2')] }));
    duringPull = () => attach(ch('9'));
    await sync.startCloudSync(hooks());
    expect(txns(live)).toEqual(['2', '9']);
  });

  it('עריכה שנכנסה תוך-כדי דחיפה ⇒ הסטטוס "ממתין", לא "מסונכרן"', async () => {
    live = dbOf(sup());
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    vi.useFakeTimers();
    attach(ch('8'));
    duringPush = () => { duringPush = null; attach(ch('9')); };
    await vi.advanceTimersByTimeAsync(850);
    expect(statuses.at(-1)).toBe('pending');
    await vi.advanceTimersByTimeAsync(850);
    expect(statuses.at(-1)).toBe('synced');
  });

  it('App: אין חיבור ואין סימון "טופל" לפני שהסנכרון הסתיים', () => {
    expect(appSrc).toContain('if (!nedAutoOn || !cloudSynced || !incomingRows.length) return;');
    expect(appSrc).toContain('markHandled(chargesOnCards(');
    // הבאג: סימון כל מה שחובר מיד עם החיבור
    expect(appSrc).not.toContain('for (const id of handled) void m.markIncomingPayment');
  });
});

describe('💳 בכרטיס התורם', () => {
  it('חיוב ממתין של התורם מוצג (גם סולה וגם לפי שם); מה שכבר רשום או של אחר — לא', () => {
    const sp = sup({ hist: [h('1')] });
    const rows = [
      ch('1'),
      ch('2', { d: '2026-12-01' }),
      ch('3', { phone: '', name: 'אלף תורם', provider: 'sola', currency: '$' }),
      ch('4', { phone: '0500000002', name: 'מישהו אחר' }),
      ch('5', { amount: 0 }),
    ];
    expect(pendingForCard(sp, rows).map((x) => [x.charge.txnId, x.byName])).toEqual([['3', true], ['2', false]]);
    expect(chargesOnCards([sp], rows).map((r) => r.txnId)).toEqual(['1']);
  });

  it('תאריך החיוב: שעת-העסקה מהסליקה, לא שעון-UTC (חיוב ב-01:16 בלילה)', () => {
    expect(chargeDate(ch('1', { d: '', at: '2026-10-31T23:16:56.000Z', raw: { TransactionTime: '01/11/2026 01:16:54' } }))).toBe('2026-11-01');
    expect(chargeDate(ch('1', { d: '2026-12-28', raw: { TransactionTime: '01/11/2026 01:16:54' } }))).toBe('2026-12-28');
    expect(chargeDate({ amount: 1, at: '2026-11-01' })).toBe('2026-11-01');
    expect(chargeDate({ amount: 1 })).toBe('');
  });
});

describe('🔎 איתור חיובים שנעלמו', () => {
  it('מחזיר רק מה שלא רשום בשום מקום ויש לו כרטיס ודאי', () => {
    const s1 = sup({ hist: [h('1')], donations: [{ rid: 'D-1', amount: 100, date: '2026-11-10' }] });
    const s2 = sup({ id: 's2', name: 'תורם בית', phone: '0500000002' });
    const enrollments = [{ id: 'e1', payments: [{ rid: 'R-1', amount: 180, method: 'אשראי · נדרים · 7' }] }] as unknown as Enrollment[];
    const res = findLostCharges(
      [
        ch('1'), // רשום בכרטיס
        ch('2'), // נעלם
        ch('3', { d: '2026-11-01', phone: '0500000002' }), // נעלם, כרטיס אחר
        ch('4', { amount: 100, d: '2026-11-08' }), // נרשם ידנית כתרומה
        ch('5', { phone: '', name: 'תורם אלף' }), // שם בלבד
        ch('6', { amount: 0 }), // ביטול
        ch('7'), // שולם כחוג
      ],
      { supporters: [s1, s2], enrollments },
    );
    expect(res.items.map((x) => [x.supId, x.charge.txnId])).toEqual([['s2', '3'], ['s1', '2']]);
    expect([res.manual, res.noCard]).toEqual([1, 1]);
  });

  it('החזרת חיוב ישן לא מחזירה את הוראת-הקבע לסכום הישן', () => {
    const s = sup({ hist: [h('2', { kevaId: 'K', amount: 200 })], hok: { amount: 200, cur: '₪', day: 28, active: true, startedAt: '2026-12-28', kevaId: 'K' } });
    const { supporters } = attachChargeTo([s], 's1', ch('1', { kevaId: 'K', amount: 100, d: '2026-10-23' }));
    expect(supporters[0].hist).toHaveLength(2);
    expect(supporters[0].hok?.amount).toBe(200);
  });
});
