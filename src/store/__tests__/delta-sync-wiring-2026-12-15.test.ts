/**
 * ⚡ טעינת-שינויים-בלבד — חיווט startCloudSync (15.12.2026, «לוקח לה בערך 7 דקות להיטען»).
 * במצב-תאימות אין מטמון-Firestore ⇒ כל כניסה הורידה מחדש 21K רשומות פעמיים (משיכה + snapshot-ראשון).
 * כאן ננעל: עם סימן-דלתא תקף ⇒ pullAll מקבל {local, since}; הסימן נשמר במסד; המאזינים מקבלים since;
 * עריכות-שלא-אושרו נדחפות; מצבה חדשה ב-meta מורידה רשומה. בלי מצב-תאימות ⇒ ביט-זהה להתנהגות הקודמת.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { emptyDb, type Db } from '../../types/domain';
import type { RemotePartial } from '../../lib/cloud';

const NOW = Date.UTC(2026, 11, 15, 12);
let pullInfo = { mode: 'delta' as 'full' | 'delta', maxStamp: NOW - 1000 as number | undefined, fullCols: [] as string[], changed: 2 };
let cloudResult: Db | null = null;
let remote: ((p: RemotePartial) => void) | null = null;
const pullAll = vi.fn(async () => cloudResult);
const pushDiff = vi.fn(async () => {});
const subscribeAll = vi.fn((on: (p: RemotePartial) => void) => { remote = on; return () => {}; });

vi.mock('../../lib/cloud', () => ({
  cloudMarkKey: () => 'org|uid1',
  deltaCapable: () => true,
  lastPullInfo: () => pullInfo,
  pullAll: (...a: unknown[]) => (pullAll as unknown as (...x: unknown[]) => unknown)(...a),
  pullAuditRing: vi.fn(async () => null),
  pushDiff: (...a: unknown[]) => (pushDiff as unknown as (...x: unknown[]) => unknown)(...a),
  pushAuditRing: vi.fn(async () => {}),
  pushDonations: vi.fn(async () => {}),
  subscribeAll: (...a: unknown[]) => (subscribeAll as unknown as (...x: unknown[]) => unknown)(...a),
  donationSplitActive: () => false,
  supEnforceActive: () => false,
  auditWriterEmail: () => null,
}));

const { startCloudSync, stopCloudSync } = await import('../cloudSync');
const { COMPAT_KEY, AUTO_COMPAT_TRIED_KEY } = await import('../../lib/fsCompat');
const { DELTA_MARGIN_MS } = await import('../../lib/deltaSync');

const fam = (id: string, name: string) => ({ id, name, members: [] }) as unknown as Db['families'][number];
let store: Map<string, string>;
let db: Db;
const hooks = () => ({ getDb: () => db, setDbFromRemote: (d: Db) => { db = d; }, toast: () => {}, setStatus: () => {} });

beforeEach(() => {
  vi.useFakeTimers({ now: NOW, toFake: ['Date'] });
  store = new Map([[COMPAT_KEY, '1'], [AUTO_COMPAT_TRIED_KEY, 'x']]);
  (globalThis as Record<string, unknown>).localStorage = {
    getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v), removeItem: (k: string) => void store.delete(k),
  };
  pullAll.mockClear(); pushDiff.mockClear(); subscribeAll.mockClear(); remote = null;
});
afterEach(() => { stopCloudSync(); vi.useRealTimers(); });

describe('⚡ דלתא — חיווט הסנכרון', () => {
  it('סימן תקף ⇒ pullAll בדלתא, הסימן מתקדם, המאזינים מקבלים since', async () => {
    const mark = { key: 'org|uid1', t: NOW - 3600_000, full: NOW - 86400_000 };
    db = { ...emptyDb(), families: [fam('f1', 'כהן')], syncMark: mark };
    cloudResult = { ...emptyDb(), families: [fam('f1', 'כהן')] };
    pullInfo = { mode: 'delta', maxStamp: NOW - 1000, fullCols: [], changed: 0 };
    await startCloudSync(hooks());
    const arg = (pullAll.mock.calls[0] as unknown[])[2] as { since: number; local: Db };
    expect(arg.since).toBe(mark.t - DELTA_MARGIN_MS);
    expect(arg.local.families[0].id).toBe('f1');
    expect(db.syncMark).toEqual({ key: 'org|uid1', t: NOW - 1000, full: mark.full }); // דלתא לא מחדשת full
    expect((subscribeAll.mock.calls[0] as unknown[])[3]).toBe(NOW - 1000 - DELTA_MARGIN_MS);
  });

  it('בלי סימן ⇒ משיכה-מלאה (בלי delta), אחריה נוצר סימן עם full=עכשיו', async () => {
    db = { ...emptyDb() };
    cloudResult = { ...emptyDb(), families: [fam('f1', 'כהן')] };
    pullInfo = { mode: 'full', maxStamp: NOW - 50, fullCols: [], changed: 1 };
    await startCloudSync(hooks());
    expect((pullAll.mock.calls[0] as unknown[])[2]).toBeUndefined();
    expect(db.syncMark).toEqual({ key: 'org|uid1', t: NOW - 50, full: NOW });
  });

  it('סימן של חשבון אחר ⇒ משיכה-מלאה', async () => {
    db = { ...emptyDb(), syncMark: { key: 'other|uid9', t: NOW - 10, full: NOW - 10 } };
    cloudResult = { ...emptyDb() };
    pullInfo = { mode: 'full', maxStamp: undefined, fullCols: [], changed: 0 };
    await startCloudSync(hooks());
    expect((pullAll.mock.calls[0] as unknown[])[2]).toBeUndefined();
  });

  it('בלי מצב-תאימות ⇒ ביט-זהה לקודם: אין delta, אין סימן, מאזין בלי since', async () => {
    store.delete(COMPAT_KEY);
    const stale = { key: 'org|uid1', t: NOW - 10, full: NOW - 10 };
    db = { ...emptyDb(), syncMark: stale };
    cloudResult = { ...emptyDb(), syncMark: stale }; // סימן-ישן שדלף לא שורד יציאה ממצב-תאימות
    pullInfo = { mode: 'full', maxStamp: NOW, fullCols: [], changed: 0 };
    await startCloudSync(hooks());
    expect((pullAll.mock.calls[0] as unknown[])[2]).toBeUndefined();
    expect(db.syncMark).toBeUndefined();
    expect((subscribeAll.mock.calls[0] as unknown[])[3]).toBeUndefined();
  });

  it('עריכה-מקומית שלא אושרה (נסגר הדפדפן) ⇒ נדחפת בלחיצת-היד בדלתא, והרשימה מתנקה', async () => {
    store.set('maor_sync_dirty:org|uid1', JSON.stringify(['families|f1', 'families|gone']));
    const mark = { key: 'org|uid1', t: NOW - 3600_000, full: NOW - 86400_000 };
    db = { ...emptyDb(), families: [fam('f1', 'כהן — מקומי')], syncMark: mark };
    cloudResult = { ...emptyDb(), families: [fam('f1', 'כהן — מקומי')] };
    pullInfo = { mode: 'delta', maxStamp: NOW - 1000, fullCols: [], changed: 0 };
    await startCloudSync(hooks());
    const diffs = pushDiff.mock.calls.map((c) => (c as unknown[])[0] as { sets: Array<{ id: string; data: { name: string } }>; deletes: Array<{ id: string }> });
    expect(diffs.some((d) => d.sets.some((s) => s.id === 'f1' && s.data.name === 'כהן — מקומי'))).toBe(true);
    expect(diffs.some((d) => d.deletes.some((x) => x.id === 'gone'))).toBe(true);
    expect(store.has('maor_sync_dirty:org|uid1')).toBe(false);
  });

  it('מצבה חדשה ב-meta (מאזין-דלתא לא רואה מחיקה) ⇒ הרשומה יורדת', async () => {
    const mark = { key: 'org|uid1', t: NOW - 3600_000, full: NOW - 86400_000 };
    db = { ...emptyDb(), families: [fam('f1', 'כהן'), fam('f2', 'לוי')], syncMark: mark };
    cloudResult = { ...emptyDb(), families: [fam('f1', 'כהן'), fam('f2', 'לוי')] };
    pullInfo = { mode: 'delta', maxStamp: NOW - 1000, fullCols: [], changed: 0 };
    await startCloudSync(hooks());
    remote!({ meta: { delLog: [{ at: new Date(NOW).toISOString(), col: 'families', id: 'f2' }] } });
    expect(db.families.map((f) => f.id)).toEqual(['f1']);
  });
});
