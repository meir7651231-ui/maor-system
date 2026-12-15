/**
 * ⚡ טעינת-שינויים-בלבד מול אמולטור-Firestore אמיתי (15.12.2026). רץ רק תחת `npm run test:delta-emu`
 * (FIRESTORE_EMULATOR_HOST מוגדר); בריצה רגילה מדולג. מוכיח על שאילתות אמיתיות: `_u >` מחזיר רק שינויים,
 * ספירת-שרת תופסת מסמך-בלי-חותמת (כותב-ישן) ⇒ משיכה-מלאה לאוסף הזה בלבד, ומצבה מורידה רשומה שנמחקה.
 */
import { describe, expect, it, beforeAll } from 'vitest';
import { getApp, initializeApp } from 'firebase/app';
import { connectFirestoreEmulator, doc, getFirestore, setDoc } from 'firebase/firestore';
import { initCloud, lastPullInfo, pullAll, pushDiff, setCloudScope, subscribeAll, type RemotePartial } from '../cloud';
import { colPath, fullDbDiff, metaOf } from '../cloud-diff';
import { emptyDb, type Db } from '../../types/domain';

const HOST = process.env.FIRESTORE_EMULATOR_HOST;
const SLUG = 'delta-' + Date.now();
const sup = (id: string, name: string) => ({ id, name, phone: '', email: '', city: '', notes: '', donations: [] }) as unknown as Db['supporters'][number];
const fam = (id: string, name: string) => ({ id, name, members: [] }) as unknown as Db['families'][number];

describe.skipIf(!HOST)('⚡ deltaSync מול אמולטור', () => {
  beforeAll(() => {
    const m = new Map<string, string>([['maor_fs_longpoll', '1']]); // מצב-תאימות ⇒ מטמון-זיכרון (Node)
    (globalThis as Record<string, unknown>).localStorage = { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v), removeItem: (k: string) => void m.delete(k) };
    initCloud({ apiKey: 'demo', authDomain: 'demo', projectId: 'demo-maor', appId: 'demo' } as never);
    const [h, p] = HOST!.split(':');
    connectFirestoreEmulator(getFirestore(getApp()), h, +p);
    setCloudScope(SLUG, false);
  });

  it('משיכה-מלאה ⇒ דלתא מחזירה רק שינויים; כותב-ישן ⇒ משיכה-מלאה לאוסף; מצבה ⇒ ירידה', async () => {
    const base: Db = { ...emptyDb(), families: [fam('f1', 'כהן'), fam('f2', 'לוי')], supporters: Array.from({ length: 30 }, (_, i) => sup('s' + i, 'תורם ' + i)) };
    await pushDiff(fullDbDiff(base));
    const full = await pullAll();
    expect(lastPullInfo().mode).toBe('full');
    expect(full!.supporters).toHaveLength(30);
    expect(full!.supporters.every((s) => !('_u' in (s as object)))).toBe(true); // החותמת לא נכנסת למסד
    const t0 = lastPullInfo().maxStamp!;
    expect(t0).toBeGreaterThan(0);

    await new Promise((r) => setTimeout(r, 5));
    // שינוי אחד בתורמים (נתיב-הכתיבה הרגיל ⇒ עם חותמת) + מחיקת משפחה עם מצבה ב-meta
    const edited = { ...full!, supporters: full!.supporters.map((s) => (s.id === 's3' ? { ...s, name: 'תורם 3 — עודכן' } : s)) };
    const afterDel: Db = { ...edited, families: edited.families.filter((f) => f.id !== 'f2'), delLog: [{ at: new Date().toISOString(), col: 'families', id: 'f2' }] };
    await pushDiff({ sets: [{ col: 'supporters', id: 's3', data: afterDel.supporters.find((s) => s.id === 's3') }], deletes: [{ col: 'families', id: 'f2' }], meta: metaOf(afterDel) });
    // כותב-ישן (בלי `_u`) מוסיף אירוע ⇒ הדלתא לא רואה אותו, הספירה כן
    await setDoc(doc(getFirestore(getApp()), colPath(SLUG, false, 'events') + '/e-old'), { id: 'e-old', title: 'ישן', date: '2026-12-15', type: 'custom' });

    const d = await pullAll(undefined, undefined, { local: full!, since: t0 });
    const info = lastPullInfo();
    expect(info.mode).toBe('delta');
    expect(info.changed).toBe(1); // רק s3 — לא 30 תורמים
    expect(d!.supporters.find((s) => s.id === 's3')!.name).toBe('תורם 3 — עודכן');
    expect(d!.supporters).toHaveLength(30);
    expect(d!.families.map((f) => f.id)).toEqual(['f1']); // המצבה הורידה את f2
    expect(info.fullCols).toEqual(['events']); // ספירה 1 מול 0 מקומי ⇒ משיכה-מלאה לאירועים בלבד
    expect(d!.events.map((e) => e.id)).toEqual(['e-old']);
  });

  it('מאזין-בדלתא: snapshot-ראשון רק אחרי since, וכתיבה חדשה מגיעה', async () => {
    const got: RemotePartial[] = [];
    const since = Date.now();
    const unsub = subscribeAll((p) => got.push(p), undefined, null, since);
    await new Promise((r) => setTimeout(r, 800));
    const first = got.filter((p) => 'col' in p && p.col === 'supporters');
    expect(first.length).toBe(0); // אף תורם לא נכתב מאז since ⇒ בלי הורדה מחדש
    // מכשיר אחר כותב (כתיבות של עצמנו מדולגות ממילא — hasPendingWrites) ⇒ חותמת כמו pushDiff
    const other = initializeApp({ apiKey: 'demo', projectId: 'demo-maor', appId: 'other' }, 'other');
    const odb = getFirestore(other);
    const [h, p] = HOST!.split(':');
    connectFirestoreEmulator(odb, h, +p);
    await setDoc(doc(odb, colPath(SLUG, false, 'supporters') + '/s9'), { ...sup('s9', 'חדש-חי'), _u: Date.now() });
    await setDoc(doc(odb, colPath(SLUG, false, 'supporters') + '/s-old'), { ...sup('s-old', 'כותב-ישן') }); // בלי `_u` ⇒ לא בדלתא
    await new Promise((r) => setTimeout(r, 1200));
    unsub();
    const live = got.filter((p) => 'col' in p && p.col === 'supporters').flatMap((p) => ('docs' in p ? p.docs : []));
    expect(live.map((x) => x.id)).toEqual(['s9']);
    expect(live.every((x) => !('_u' in (x.data as object)))).toBe(true);
  });
});


/** מדידה (לא שער): DELTA_SCALE=N ⇒ N תורמים, משיכה-מלאה מול דלתא עם 5 שינויים. */
const SCALE = Number(process.env.DELTA_SCALE || 0);
describe.skipIf(!HOST || !SCALE)('⚡ מדידת-נפח', () => {
  it(`full מול delta על ${SCALE} רשומות`, async () => {
    setCloudScope(SLUG + '-scale', false);
    const big: Db = { ...emptyDb(), supporters: Array.from({ length: SCALE }, (_, i) => sup('b' + i, 'תורם ' + i + ' '.repeat(400))) };
    const d = fullDbDiff(big);
    for (let i = 0; i < d.sets.length; i += 400) await pushDiff({ sets: d.sets.slice(i, i + 400), deletes: [], meta: i ? null : d.meta });
    let t = performance.now();
    const full = await pullAll();
    const fullMs = performance.now() - t;
    const t0 = lastPullInfo().maxStamp!;
    await new Promise((r) => setTimeout(r, 5));
    await pushDiff({ sets: [1, 2, 3, 4, 5].map((k) => ({ col: 'supporters', id: 'b' + k, data: sup('b' + k, 'שונה') })), deletes: [], meta: null });
    t = performance.now();
    const dd = await pullAll(undefined, undefined, { local: full!, since: t0 });
    const deltaMs = performance.now() - t;
    console.log(`SCALE=${SCALE} full=${fullMs.toFixed(0)}ms delta=${deltaMs.toFixed(0)}ms changed=${lastPullInfo().changed} fullCols=${lastPullInfo().fullCols.join(',') || '-'}`);
    expect(lastPullInfo().changed).toBe(5);
    expect(dd!.supporters).toHaveLength(SCALE);
  }, 600_000);
});
