/**
 * רצ'ט — «כל אחד שתורם ומעבירים לו את האשראי לא רואים את זה אצלו» (מאור, 28.12.2026).
 * חיוב שנרשם בכרטיס לפני שהסנכרון סיים להתחבר נדרס ע"י גרסת-הענן, אבל כבר סומן "טופל" ⇒ נעלם.
 * נתונים מדומים בלבד.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { emptyDb, type Db, type Enrollment, type Supporter } from '../../types/domain';
import type { DbDiff } from '../../lib/cloud-diff';
import type { RemotePartial } from '../../lib/cloud';
import { attachChargeTo, chargeDate, chargeToHist, histDedupKey, planNedarimSync, type SyncCharge } from '../../lib/nedarimSync';
import { chargesOnCards, findLostCharges, pendingForCard, pickLiveCharges, withoutTwins } from '../../lib/liveCharges';
import appSrc from '../../App.tsx?raw';
import storeSrc from '../useApp.ts?raw';
import incomingSrc from '../../components/supporters/IncomingPayments.tsx?raw';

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
let dropped: ((e?: unknown) => void) | null = null;
let pushGate: (() => Promise<void>) | null = null;
vi.mock('../../lib/cloud', () => ({
  pullAll: async () => { duringPull?.(); return cloudReturn; },
  pushDiff: async (d: DbDiff) => { pushed.push(d); duringPush?.(); await pushGate?.(); },
  subscribeAll: (cb: (p: RemotePartial) => void, onErr: (e?: unknown) => void) => { remote = cb; dropped = onErr; return () => {}; },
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
const money = (db: Db) => (db.supporters[0].hist ?? []).map((x) => x.a).sort((x, y) => x - y);
const txns = (db: Db) => (db.supporters[0].hist ?? []).map((x) => x.txn);
const doc = (s: Supporter): RemotePartial => ({ col: 'supporters', docs: [{ id: 's1', data: JSON.parse(JSON.stringify(s)), deleted: false }] });

let live: Db;
let statuses: string[] = [];
let sync: typeof import('../cloudSync');
let pending: typeof import('../../lib/pendingEdits');
const hooks = () => ({ getDb: () => live, setDbFromRemote: (d: Db) => { live = d; }, toast: () => {}, setStatus: (s: string) => void statuses.push(s) });
const setSups = (s: Supporter[]) => { const prev = live; live = { ...live, supporters: s }; sync.cloudOnDbChange(prev, live); };
const attach = (c: SyncCharge) => {
  const next = attachChargeTo(live.supporters, 's1', c).supporters;
  pending.noteAttached(live.supporters, next); // כמו ב-store
  setSups(next);
};

beforeEach(async () => {
  vi.useRealTimers();
  store.clear();
  pushed.length = 0;
  statuses = [];
  cloudReturn = duringPull = duringPush = remote = dropped = pushGate = null;
  vi.resetModules();
  sync = await import('../cloudSync');
  pending = await import('../../lib/pendingEdits');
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

  it('אותו חיוב כבר נרשם בענן אצל תורם אחר ⇒ לא נרשם גם כאן', async () => {
    const s2 = sup({ id: 's2', name: 'תורם בית', phone: '0500000002' });
    live = dbOf(sup(), s2);
    cloudReturn = dbOf(sup(), { ...s2, hist: [h('9')] });
    duringPull = () => attach(ch('9'));
    await sync.startCloudSync(hooks());
    expect(live.supporters.map((s) => s.hist?.length ?? 0)).toEqual([0, 1]);
  });

  it('חיוב ששויך והוסר כאן, ואז ייבוא שנתן את המספר שלו לשורה ישנה — בלי כפילות', async () => {
    const row = { d: '2026-12-28', a: 180, c: '₪' as const };
    live = dbOf(sup({ hist: [row] }));
    cloudReturn = live;
    duringPull = () => { attach(ch('9')); setSups([sup({ hist: [row] })]); setSups([sup({ hist: [{ ...row, txn: '9' }] })]); };
    await sync.startCloudSync(hooks());
    expect(live.supporters[0].hist).toHaveLength(1);
  });

  it('שיוך שלא הגיע לענן לא נשמר לדיסק — אחרי סגירה החיוב עדיין ממתין ומחובר מחדש', async () => {
    live = dbOf(sup());
    attach(ch('9'));
    expect([...store.values()].join()).not.toContain('attached');
  });

  it('מסך תשלומים נכנסים: "טופל" רק אחרי שהחיוב בכרטיס ובענן', () => {
    expect(incomingSrc.match(/await markAttached\(/g)).toHaveLength(3);
    // תשלום-חוג אינו בכרטיס תורם: מסומן מיד, אחרת הוא נשאר ברשימה ולחיצה נוספת מנפיקה קבלה שנייה
    expect(incomingSrc).toMatch(/if \(res\.ok\) props\.onMerged\(false\)/);
    expect(incomingSrc).toContain('if (!onCard) return markDone(p.id);');
    expect(incomingSrc).toContain("useApp.getState().cloud.status !== 'synced'");
    expect(incomingSrc).toContain('markMany(chargesOnCards(useApp.getState().db.supporters, rest)');
  });

  it('כל שיוך של חיוב לכרטיס ב-store נרשם כ"שלנו" לפני השמירה', () => {
    expect(storeSrc.match(/noteAttached\(get\(\)\.db\.supporters, (plan\.)?supporters\);\n\s+setDb\(/g)).toHaveLength(3);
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

/** ממצאי הביקורת לפני ההעלאה: שום תרומה לא נספרת פעמיים, והחיבור לא נעצר בשקט. */
describe('🧮 תרומה לא נספרת פעמיים', () => {
  const manual = { rid: 'D-1', amount: 180, date: '2026-12-26' };
  const keyless = { d: '2026-12-27', a: 180, c: '₪' as const };

  it('חיבור-חי: תרומה שנרשמה ביד / שורת-ייבוא בלי מספר ⇒ החיוב מחכה בכרטיס ולא מתווסף לבד', () => {
    for (const sp of [sup({ donations: [manual] }), sup({ hist: [keyless] }), sup({ hist: [{ ...keyless, d: '2026-01-01', ref: '1' }] })]) {
      expect(pickLiveCharges([ch('1')], [sp], '2026-12-28', 400)).toEqual({ attach: [], rest: [] });
      expect(pendingForCard(sp, [ch('1')]).map((x) => x.maybe)).toEqual([true]);
    }
    // רישום ידני אחד מכסה חיוב אחד; סכום אחר, מטבע אחר או תאריך רחוק — חיוב רגיל
    const sp = sup({ donations: [manual] });
    const others = [ch('2'), ch('3', { amount: 90 }), ch('4', { currency: '$' }), ch('5', { d: '2026-11-28' })];
    expect(pickLiveCharges([ch('1'), ...others], [sp], '2026-12-28', 400).attach.map((x) => x.txnId)).toEqual(['2', '3', '4', '5']);
  });

  it('חיפוש חיובים חסרים: מה שכבר רשום בכל צורה לא מוצע', () => {
    const s1 = sup({ hist: [keyless, { ...keyless }, { d: '2026-03-01', a: 50, c: '₪', ref: '77' }], donations: [{ rid: 'D-2', amount: 70, date: '2026-12-28' }] });
    const res = findLostCharges(
      [ch('1'), ch('2'), ch('77', { amount: 50 }), ch('5', { amount: 70 }), ch('6', { amount: -70, kind: 'refund' }), ch('8', { amount: 33 })],
      { supporters: [s1], enrollments: [] },
    );
    expect(res.items.map((x) => x.charge.txnId)).toEqual(['8']);
    expect(res.manual).toBe(5);
  });

  it('תשלום חוג או חנות באותו סכום ובאותם ימים ⇒ מוצג עם אזהרה', () => {
    const enrollments = [{ id: 'e1', payments: [{ rid: 'R-1', amount: 180, method: 'אשראי', date: '2026-12-28' }] }] as unknown as Enrollment[];
    const shopAssignments = [{ id: 'a1', redemptions: [{ id: 'r1', paid: 90, date: '2026-12-28' }, { id: 'r2', paid: 60, date: '2026-12-28', voidedAt: '2026-12-28' }] }] as unknown as Db['shopAssignments'];
    const res = findLostCharges([ch('1'), ch('2', { amount: 90 }), ch('3', { amount: 60 })], { supporters: [sup()], enrollments, shopAssignments });
    expect(res.items.map((x) => [x.charge.txnId, x.maybe])).toEqual([['1', true], ['2', true], ['3', false]]);
  });

  it('ייבוא חוזר שהשלים מספר-עסקה לפני סוף הסנכרון לא מכפיל את השורות הישנות', async () => {
    live = dbOf(sup({ hist: [keyless, { ...keyless, a: 20 }] }));
    cloudReturn = JSON.parse(JSON.stringify(live)) as Db;
    duringPull = () => setSups([sup({ hist: [{ ...keyless, txn: '1' }, { ...keyless, a: 20, txn: '2' }] })]);
    await sync.startCloudSync(hooks());
    expect(money(live)).toEqual([20, 180]);
  });

  it('אותו ייבוא כשהכרטיס בענן קיבל בינתיים חיוב ממחשב אחר — לפני החיבור, ובזמן עבודה', async () => {
    const before = [keyless, { ...keyless }];
    const imported = [{ ...keyless, txn: '1' }, { ...keyless, txn: '2' }];
    live = dbOf(sup({ hist: before }));
    cloudReturn = dbOf(sup({ hist: [...before, h('7', { amount: 50 })] }));
    duringPull = () => setSups([sup({ hist: imported })]);
    await sync.startCloudSync(hooks());
    expect(money(live)).toEqual([50, 180, 180]);
    for (const p of pushed) for (const s of p.sets) expect((s.data as Supporter).hist?.length ?? 0).toBeLessThanOrEqual(3);

    vi.useFakeTimers();
    setSups([sup({ hist: [...imported, h('7', { amount: 50 })] })]);
    remote!(doc(sup({ hist: [...before, h('7', { amount: 50 }), h('8', { amount: 60 })] })));
    expect(money(live)).toEqual([50, 60, 180, 180]);
  });

  it('ייבוא שהשלים מספר רק לחלק מהשורות הדומות, ומיזוג כרטיסים — בלי שורה נוספת', async () => {
    const jan = (m: string, x = {}) => ({ d: `2026-${m}-05`, a: 180, c: '₪' as const, ref: '55', ...x });
    const cases: Array<[object[], object[]]> = [
      [[keyless, { ...keyless }], [{ ...keyless, txn: '1' }, { ...keyless }]],
      [[jan('01'), jan('02'), jan('03')], [jan('01', { txn: '1' }), jan('02'), jan('03')]],
      [[keyless, { ...keyless }], [{ ...keyless, txn: '1' }, { ...keyless }, h('9')]], // שורה מכרטיס כפול שמוזג
    ];
    for (const [before, after] of cases) for (const extra of [[], [h('7', { amount: 50 })]]) {
      live = dbOf(sup({ hist: before }));
      cloudReturn = live;
      sync.stopCloudSync();
      pending.clearPending();
      await sync.startCloudSync(hooks());
      setSups([sup({ hist: after })]);
      remote!(doc(sup({ notes: 'הערה', hist: [...before, ...extra] })));
      expect(live.supporters[0].hist).toHaveLength(before.length + extra.length);
    }
  });

  it('קובץ ישן עם אותו חיוב בלי מספר-עסקה לא מתווסף ליד השורה מהענן; חיוב חדש אמיתי כן', async () => {
    live = dbOf(sup());
    cloudReturn = dbOf(sup({ hist: [h('7')] }));
    duringPull = () => { setSups([sup({ hist: [{ d: '2026-12-28', a: 180, ref: '55' }] })]); attach(ch('9')); };
    await sync.startCloudSync(hooks());
    expect(txns(live)).toEqual(['7', '9']);
  });

  it('שורה שהגיעה ממחשב אחר והוסרה שם לא נשארת כאן, גם כשיש כאן עריכה שלא נשלחה', async () => {
    live = dbOf(sup());
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    vi.useFakeTimers();
    setSups([sup({ notes: 'הערה' })]);
    remote!(doc(sup({ hist: [h('5')] })));
    expect(txns(live)).toEqual(['5']);
    remote!(doc(sup()));
    expect(txns(live)).toEqual([]);
    // ושורה בלי מספר שהושלם לה מספר במחשב האחר נשארת אחת
    remote!(doc(sup({ hist: [keyless] })));
    remote!(doc(sup({ hist: [{ ...keyless, txn: '3' }] })));
    expect(txns(live)).toEqual(['3']);
  });

  it('"מזג הכול" מדלג על מה שכנראה כבר נרשם ביד', () => {
    const sp = sup({ donations: [manual], hist: [h('7')] });
    const items = ['7', '1', '2'].map((t) => ({ supId: 's1', charge: ch(t) }));
    expect(withoutTwins(items, [sp]).map((x) => x.charge.txnId)).toEqual(['7', '2']);
  });

  it('אסמכתא משותפת בלי מספר-עסקה: חיוב של חודש אחר לא נחשב רשום', () => {
    const other = sup({ id: 's2', hist: [{ d: '2026-11-05', a: 180, ref: '55' }] });
    const c = ch('', { reference: '55', d: '2026-12-05' });
    expect(chargesOnCards([other], [c])).toEqual([]);
    expect(chargesOnCards([other], [{ ...c, d: '2026-11-05' }])).toHaveLength(1);
  });

  it('חיוב בלי מספר-עסקה לא מוצע לרישום בכרטיס (כל לחיצה הייתה מוסיפה אותו שוב)', () => {
    expect(pendingForCard(sup(), [ch('', { reference: '' })])).toEqual([]);
  });

  it('שורה עם מספר-עסקה שנשמר כמספר לא מפילה את התוכנה', () => {
    expect(histDedupKey({ d: '', a: 1, txn: 9 } as never)).toBe('txn:9');
    expect(histDedupKey({ d: '', a: 1, ref: 9 } as never)).toBe('ref:9');
  });

  it('חיבור חיוב לא מסמן כרטיסים אחרים כערוכים', () => {
    const [a, b] = [sup(), sup({ id: 's2', phone: '0500000002' })];
    const out = planNedarimSync([a, b], [], [ch('1')], { attachOnly: true }).supporters;
    expect(out[0].hist).toHaveLength(1);
    expect(out[1]).toBe(b);
  });
});

describe('🛜 "מסונכרן" אמיתי', () => {
  it('ניתוק שהתאושש חוזר ל"מסונכרן" בעדכון הראשון', async () => {
    live = dbOf(sup());
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    vi.useFakeTimers();
    dropped!(new Error('net'));
    expect(statuses.at(-1)).toBe('error');
    await vi.advanceTimersByTimeAsync(3100);
    expect(statuses.at(-1)).toBe('connecting');
    remote!(doc(sup()));
    expect(statuses.at(-1)).toBe('synced');
  });

  it('אחרי ניתוק: סימן-חיים בלי הכרטיסים עצמם עוד לא "מסונכרן"', async () => {
    live = dbOf(sup());
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    vi.useFakeTimers();
    dropped!(new Error('net'));
    await vi.advanceTimersByTimeAsync(3100);
    remote!({ meta: {} } as RemotePartial);
    expect(statuses.at(-1)).toBe('connecting');
    await vi.advanceTimersByTimeAsync(4100); // ארגון בלי כרטיסים לא נתקע
    expect(statuses.at(-1)).toBe('synced');
  });

  it('שגיאת-הרשאה אחרי התאוששות לא מכוסה ב"מסונכרן"', async () => {
    live = dbOf(sup());
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    vi.useFakeTimers();
    dropped!(new Error('net'));
    await vi.advanceTimersByTimeAsync(3100);
    remote!({ meta: {} } as RemotePartial);
    dropped!(Object.assign(new Error('no'), { code: 'permission-denied' }));
    await vi.advanceTimersByTimeAsync(10_000);
    expect(statuses.at(-1)).toBe('error');
  });

  it('חיוב שנרשם תוך-כדי סוף ההתחברות ⇒ "ממתין" עד שנשלח', async () => {
    live = dbOf(sup());
    cloudReturn = dbOf(sup());
    // דחיפת-ההשלמה היא זו שרצה אחרי שהמנוי החי כבר פעיל
    duringPush = () => attach(ch(remote ? '9' : '8'));
    await sync.startCloudSync(hooks());
    expect(txns(live)).toEqual(['8', '9']);
    expect(statuses.at(-1)).toBe('pending');
  });

  it('שליחה שנתקעה לפני יציאה לא משאירה את הכניסה הבאה ב"ממתין"', async () => {
    live = dbOf(sup());
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    vi.useFakeTimers();
    pushGate = () => new Promise(() => {});
    attach(ch('1'));
    await vi.advanceTimersByTimeAsync(850);
    sync.stopCloudSync();
    pushGate = null;
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    attach(ch('2'));
    await vi.advanceTimersByTimeAsync(850);
    expect(statuses.at(-1)).toBe('synced');
  });

  it('שתי שליחות חופפות ⇒ "מסונכרן" רק כששתיהן אושרו', async () => {
    live = dbOf(sup());
    cloudReturn = live;
    await sync.startCloudSync(hooks());
    vi.useFakeTimers();
    const release: Array<() => void> = [];
    pushGate = () => new Promise((r) => release.push(r));
    attach(ch('1'));
    await vi.advanceTimersByTimeAsync(850);
    attach(ch('2'));
    await vi.advanceTimersByTimeAsync(850);
    expect(release).toHaveLength(2);
    release[0]();
    await vi.advanceTimersByTimeAsync(1);
    expect(statuses.at(-1)).toBe('pending');
    release[1]();
    await vi.advanceTimersByTimeAsync(1);
    expect(statuses.at(-1)).toBe('synced');
  });
});
