/**
 * 🛜 ערוץ-חי תקוע (13.12.2026) — דוח-אמת מהלקוח החי: חבר=כן, מנהל=כן, כל הספירות ✓ תוך 50–80ms,
 * HTTPS 200 — אבל «✗ meta: timeout · 20294ms» והסנכרון תקוע על "connecting". האבחון אמר "תקין" —
 * מטעה. כאן ננעל: הכרעה 'stream' + מתג מצב-תאימות פר-מכשיר (Long-Polling) שחסר-המפתח ⇒ ביט-זהה.
 */
import { beforeEach, describe, expect, it } from 'vitest';
import { diagReport, diagVerdict } from '../cloudDiag';
import type { CloudProbe, CloudProbeRow } from '../cloud';
import { COMPAT_KEY, compatModeOn, setCompatMode } from '../fsCompat';
import CLOUD from '../cloud.ts?raw';
import PAGE from '../../components/cloud/CloudDiagPage.tsx?raw';

const cols = ['meta', 'families', 'events', 'supporters', 'donations'];
const real = (): CloudProbeRow[] => cols.map((n) => n === 'meta'
  ? { name: n, path: 'orgs/x/meta/org', ok: false, code: 'timeout', ms: 20294 }
  : { name: n, path: 'orgs/x/' + n, ok: true, count: n === 'supporters' ? 16052 : 700, ms: 60 });
const probe = (over: Partial<CloudProbe> = {}): CloudProbe => ({
  slug: 'mavr-hchsd', cloudRoot: false, projectId: 'p', email: 'a@b.co', emailVerified: true,
  https: { status: 200, ms: 77 },
  org: { exists: true, inMembersExact: true, inMembersLoose: true, managerExact: true, managerLoose: true, designations: 0 },
  rows: real(), ...over,
});
const loaded = { families: 700, supporters: 16050 };

describe('הכרעת stream', () => {
  it('הדוח האמיתי: meta timeout + ספירות תקינות ⇒ stream (לא "תקין")', () => {
    const v = diagVerdict(probe(), loaded);
    expect(v.kind).toBe('stream');
    expect(v.detail).toContain('מצב תאימות');
  });
  it('גם כשלא נטען כלום במכשיר ⇒ stream, לא not-loaded', () => {
    expect(diagVerdict(probe(), { families: 0, supporters: 0 }).kind).toBe('stream');
  });
  it('meta ענק ⇒ ההסבר מציין את הגודל', () => {
    const v = diagVerdict(probe({ https: { status: 200, ms: 77, bytes: 900 * 1024 } }), loaded);
    expect(v.detail).toContain('900KB');
  });
  it('תאימות כבר דלוקה ⇒ לא מציע שוב, מבקש לשלוח דוח', () => {
    expect(diagVerdict(probe({ compat: true }), loaded).detail).toContain('כבר דלוק');
  });
  it('meta תקין ⇒ ok כרגיל (אין רגרסיה)', () => {
    const rows = real().map((r) => (r.name === 'meta' ? { ...r, ok: true, exists: true, code: undefined, ms: 40 } : r));
    expect(diagVerdict(probe({ rows }), loaded).kind).toBe('ok');
  });
  it('הכול timeout ⇒ network (stream לא בולע רשת מלאה)', () => {
    const rows = real().map((r) => ({ ...r, ok: false, code: 'timeout', count: undefined }));
    expect(diagVerdict(probe({ rows }), loaded).kind).toBe('network');
  });
  it('הדוח מציג גודל-meta ומצב-תאימות', () => {
    const p = probe({ https: { status: 200, ms: 77, bytes: 2048 }, compat: false });
    const r = diagReport(p, diagVerdict(p, loaded), {});
    expect(r).toContain('גודל meta 2KB');
    expect(r).toContain('מצב תאימות: כבוי');
  });
});

describe('מתג מצב-תאימות (פר-מכשיר)', () => {
  beforeEach(() => {
    const m = new Map<string, string>();
    (globalThis as { localStorage?: unknown }).localStorage = {
      getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), removeItem: (k: string) => void m.delete(k),
    };
  });
  it('ברירת-מחדל כבוי; הדלקה/כיבוי', () => {
    expect(compatModeOn()).toBe(false);
    setCompatMode(true);
    expect(localStorage.getItem(COMPAT_KEY)).toBe('1');
    expect(compatModeOn()).toBe(true);
    setCompatMode(false);
    expect(localStorage.getItem(COMPAT_KEY)).toBeNull();
  });
  it('הגנת-מקור: Long-Polling רק כשהמתג דלוק (אחרת initializeFirestore ביט-זהה)', () => {
    // המשך 13.12: מצב-תאימות = Long-Polling + מטמון-זיכרון (בלי IndexedDB/תיאום-לשוניות); אחרת ביט-זהה
    expect(CLOUD).toMatch(/compatModeOn\(\)\s*\? \{ localCache: memoryLocalCache\(\), experimentalForceLongPolling: true \}\s*: \{ localCache: persistentLocalCache\(\{ tabManager: persistentMultipleTabManager\(\) \}\) \}/);
    expect(CLOUD.match(/experimentalForceLongPolling/g)?.length).toBe(1);
  });
  it('הגנת-מקור: המסך מציע את המתג וטוען-מחדש אחרי החלפה', () => {
    expect(PAGE).toContain('הפעלת מצב תאימות לאינטרנט מסונן');
    expect(PAGE).toMatch(/setCompatMode\(!compat\); location\.reload\(\)/);
  });
});

/* ── 14.12.2026: «תגמור את הכול» — מצב-תאימות אוטומטי + כפילות-מזהה ברשומות-שלמות ── */
import { planAutoCompat } from '../fsCompat';
import { migrate } from '../../store/persist';
import { emptyDb } from '../../types/domain';
import SYNC from '../../store/cloudSync.ts?raw';

describe('מצב-תאימות אוטומטי', () => {
  it('מחמש רק כשכבוי ולא נוסה (ניסיון אחד למכשיר, כיבוי-ידני מכובד)', () => {
    expect(planAutoCompat(false, null)).toBe('arm');
    expect(planAutoCompat(true, null)).toBe('skip');
    expect(planAutoCompat(false, '2026-12-14')).toBe('skip');
  });
  it('הגנת-מקור: הטיימר מבוטל ברגע שה-meta הגיע (לא על כל המשיכה), ביציאה ובכשל', () => {
    expect(SYNC).toMatch(/pullAll\(cloudDek, compatWatch[,)]/);
    expect(CLOUD).toMatch(/getDoc\(doc\(db, scopedMeta\(\)\)\);\n\s*onMeta\?\.\(\);/);
    expect(SYNC).toMatch(/stopCloudSync\(\): void \{\n\s*cancelCompatWatch\(\);/);
    expect(SYNC).toMatch(/catch \(e\) \{\n\s*compatWatch\(\);/);
  });
});

describe('«מוחקים אחד והכול נמחק» — שתי רשומות-שלמות עם אותו מזהה', () => {
  it('migrate מפריד: הראשונה שומרת, השנייה id~1; בלי כפילות ⇒ אותם מזהים', () => {
    const raw = { ...emptyDb(), supporters: [
      { ...(emptyDb().supporters[0] ?? {}), id: 's7', name: 'אברהם', donations: [] },
      { id: 's7', name: 'יצחק', donations: [] },
      { id: 's8', name: 'יעקב', donations: [] },
    ] };
    const db = migrate(raw)!;
    expect(db.supporters.map((x) => x.id)).toEqual(['s7', 's7~1', 's8']);
    expect(db.supporters.map((x) => x.name)).toEqual(['אברהם', 'יצחק', 'יעקב']);
    // מחיקה של אחת לא נוגעת בשנייה
    expect(db.supporters.filter((x) => x.id !== 's7').map((x) => x.name)).toEqual(['יצחק', 'יעקב']);
  });
  it('אין כפילות ⇒ המזהים לא משתנים', () => {
    const db = migrate({ ...emptyDb(), families: [{ id: 'f1', name: 'כהן', members: [] }, { id: 'f2', name: 'לוי', members: [] }] })!;
    expect(db.families.map((f) => f.id)).toEqual(['f1', 'f2']);
  });
});
