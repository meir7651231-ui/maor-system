/**
 * 🛜 מצב-תאימות אוטומטי (14.12.2026, «תגמור את הכול — לא נשגע אותה כל 5 דקות»): אצל הלקוח החי סינון-האינטרנט
 * תוקע את הערוץ-החי ⇒ קריאת meta לא חוזרת ⇒ הסנכרון תקוע על connecting. במקום לבקש ממנה ללחוץ בכל מחשב:
 * meta לא הגיע תוך AUTO_COMPAT_MS ⇒ מדליקים מצב-תאימות פעם אחת ומרעננים. meta הגיע ⇒ אפס-השפעה.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

let metaArrives = false;
vi.mock('../../lib/cloud', () => ({
  // ⚡ (15.12) deltaSync — בלי מצב-תאימות אין דלתא; הבדיקות האלה בודקות את המשיכה-המלאה כמקודם
  cloudMarkKey: () => '',
  deltaCapable: () => false,
  lastPullInfo: () => ({ mode: 'full', maxStamp: undefined, fullCols: [], changed: 0 }),
  pullAll: vi.fn((_dek: unknown, onMeta?: () => void) => {
    if (!metaArrives) return new Promise(() => undefined); // הסינון תוקע — לעולם לא חוזר
    onMeta?.();
    return new Promise(() => undefined); // אחרי meta המשיכה עדיין ארוכה (21K רשומות) — לא אמור לרענן
  }),
  pullAuditRing: vi.fn(async () => null),
  pushDiff: vi.fn(async () => {}),
  pushAuditRing: vi.fn(async () => {}),
  pushDonations: vi.fn(async () => {}),
  subscribeAll: vi.fn(() => () => {}),
  donationSplitActive: () => false,
  supEnforceActive: () => false,
  auditWriterEmail: () => null,
}));

const { startCloudSync, stopCloudSync, AUTO_COMPAT_MS } = await import('../cloudSync');
const { COMPAT_KEY, AUTO_COMPAT_TRIED_KEY } = await import('../../lib/fsCompat');

let store: Map<string, string>;
let reload: ReturnType<typeof vi.fn>;
const hooks = () => ({ getDb: () => ({}) as never, setDbFromRemote: () => {}, toast: () => {}, setStatus: () => {} });

beforeEach(() => {
  vi.useFakeTimers();
  store = new Map();
  reload = vi.fn();
  (globalThis as Record<string, unknown>).localStorage = {
    getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => void store.set(k, v), removeItem: (k: string) => void store.delete(k),
  };
  (globalThis as Record<string, unknown>).location = { reload };
});
afterEach(() => { stopCloudSync(); vi.useRealTimers(); });

describe('מצב-תאימות אוטומטי', () => {
  it('meta תקוע ⇒ אחרי AUTO_COMPAT_MS מדליק מצב-תאימות, מסמן ניסיון ומרענן — פעם אחת', async () => {
    metaArrives = false;
    void startCloudSync(hooks());
    await vi.advanceTimersByTimeAsync(AUTO_COMPAT_MS - 1000);
    expect(reload).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(2000);
    expect(store.get(COMPAT_KEY)).toBe('1');
    expect(store.get(AUTO_COMPAT_TRIED_KEY)).toBeTruthy();
    expect(reload).toHaveBeenCalledTimes(1);
  });
  it('meta הגיע (גם אם שאר המשיכה ארוכה) ⇒ לא נוגע', async () => {
    metaArrives = true;
    void startCloudSync(hooks());
    await vi.advanceTimersByTimeAsync(AUTO_COMPAT_MS * 3);
    expect(store.get(COMPAT_KEY)).toBeUndefined();
    expect(reload).not.toHaveBeenCalled();
  });
  it('כבר נוסה במכשיר (או כובה ידנית) ⇒ לא מרענן שוב — אין לולאה', async () => {
    metaArrives = false;
    store.set(AUTO_COMPAT_TRIED_KEY, '2026-12-14');
    void startCloudSync(hooks());
    await vi.advanceTimersByTimeAsync(AUTO_COMPAT_MS * 3);
    expect(reload).not.toHaveBeenCalled();
  });
  it('יציאה מהחשבון באמצע ⇒ הטיימר מבוטל', async () => {
    metaArrives = false;
    void startCloudSync(hooks());
    stopCloudSync();
    await vi.advanceTimersByTimeAsync(AUTO_COMPAT_MS * 3);
    expect(reload).not.toHaveBeenCalled();
  });
});
