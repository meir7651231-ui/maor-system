/**
 * 🩺 אבחון-ענן (13.12.2026) — באג-שטח: מנהל הלקוח החי ראה 0 בכל המסך בלי שום הודעה
 * (Firestore עם מטמון מחזיר "ריק" בשקט). המסך ‎#diag‎ בודק מול השרת ומכריע: רשת/סינון ·
 * רישום-מייל · הרשאה · ענן-ריק · לא-נטען · תקין. כאן ננעלת ההכרעה + מיקום המסך לפני שער-החברות.
 */
import { describe, expect, it } from 'vitest';
import { diagReport, diagVerdict } from '../cloudDiag';
import type { CloudProbe, CloudProbeRow } from '../cloud';
import APP from '../../App.tsx?raw';
import HTML from '../../../index.html?raw';

const cols = ['meta', 'families', 'supporters', 'donations'];
const rows = (f: (n: string) => Partial<CloudProbeRow>): CloudProbeRow[] => cols.map((n) => ({ name: n, path: 'orgs/x/' + n, ok: true, count: 0, ms: 5, ...f(n) }));
const base = (over: Partial<CloudProbe>): CloudProbe => ({
  slug: 'mavr-hchsd', cloudRoot: false, projectId: 'p', email: 'a@b.co', emailVerified: true,
  https: { status: 200, ms: 50 },
  org: { exists: true, inMembersExact: true, inMembersLoose: true, managerExact: false, managerLoose: false, designations: 0 },
  rows: rows(() => ({})), ...over,
});
const none = { families: 0, supporters: 0 };

describe('diagVerdict', () => {
  it('סינון/רשת: HTTPS נכשל ⇒ network', () => {
    expect(diagVerdict(base({ https: { status: 'Failed to fetch', ms: 20000 } }), none).kind).toBe('network');
  });
  it('רשת: כל האוספים timeout ⇒ network', () => {
    expect(diagVerdict(base({ rows: rows(() => ({ ok: false, code: 'timeout', count: undefined })) }), none).kind).toBe('network');
  });
  it('מייל באותיות גדולות: המערכת מכניסה, הענן מסרב ⇒ membership עם הסבר', () => {
    const v = diagVerdict(base({ org: { exists: true, inMembersExact: false, inMembersLoose: true, managerExact: false, managerLoose: false, designations: 0 } }), none);
    expect(v.kind).toBe('membership');
    expect(v.detail).toContain('אותיות');
  });
  it('אמולטור 13.12: מייל ברשימה באות-גדולה ⇒ גם מסמך-הארגון נחסם ⇒ membership (לא "permission" כללי)', () => {
    const v = diagVerdict(base({ org: { code: 'permission-denied' }, rows: rows(() => ({ ok: false, code: 'permission-denied', count: undefined })) }), none);
    expect(v.kind).toBe('membership');
    expect(v.detail).toContain('a@b.co');
  });
  it('לא רשום בכלל ⇒ membership', () => {
    expect(diagVerdict(base({ org: { exists: true, inMembersExact: false, inMembersLoose: false, managerExact: false, managerLoose: false } }), none).kind).toBe('membership');
  });
  it('permission-denied על אוסף ⇒ permission עם שם האוסף', () => {
    const v = diagVerdict(base({ rows: rows((n) => (n === 'supporters' ? { ok: false, code: 'permission-denied', count: undefined } : {})) }), none);
    expect(v.kind).toBe('permission');
    expect(v.detail).toContain('supporters');
  });
  it('הכול עונה ו-0 ⇒ empty', () => {
    expect(diagVerdict(base({}), none).kind).toBe('empty');
  });
  it('בענן יש, במכשיר 0 ⇒ not-loaded', () => {
    expect(diagVerdict(base({ rows: rows((n) => ({ count: n === 'families' ? 12 : 0 })) }), none).kind).toBe('not-loaded');
  });
  it('בענן יש ונטען ⇒ ok', () => {
    expect(diagVerdict(base({ rows: rows((n) => ({ count: n === 'families' ? 12 : 0 })) }), { families: 12, supporters: 0 }).kind).toBe('ok');
  });
  it('הדוח: ספירות וקודים בלבד, עם שורת-הרישום', () => {
    const p = base({});
    const r = diagReport(p, diagVerdict(p, none), { 'כתובת': 'orbit-il.com' });
    expect(r).toContain('רישום: חבר=כן');
    expect(r).toContain('✓ families: 0');
    expect(r).toContain('כתובת: orbit-il.com');
  });
});

describe('חיווט', () => {
  it('המסך נפתח מ-#diag לפני שער-החברות ושער-ההצפנה', () => {
    const i = APP.indexOf('cloud.user && diagOpen');
    expect(i).toBeGreaterThan(0);
    expect(i).toBeLessThan(APP.indexOf("cloud.membership === 'checking'"));
    expect(i).toBeLessThan(APP.indexOf('cloud.needUnlock) {'));
    expect(i).toBeGreaterThan(APP.indexOf('cloud.enabled && !cloud.user'));
  });
  it('הכתובת הישנה לא מעבירה את #diag (זמין מיד אחרי פריסה)', () => {
    expect(HTML).toContain("location.hash !== '#diag'");
  });
});
