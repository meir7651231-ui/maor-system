/**
 * רצ'ט — 🧬 מזהים כפולים (13.12.2026, בקשות מירי ממאור החסד):
 *  (1) «הערה שכותבים בכרטיסייה של אדם אחד מופיעה אצל כולם»
 *  (2) «שם או כמות בכרטיס-משפחה נכתבים זהים לכל בני המשפחה»
 *  (3) «אי אפשר לרשום ביום אחד יותר משם אחד (הסרת עין הרע)»
 *
 * הבאג: כל העריכות מאתרות פריט לפי id ו-React מרנדר key={id} — פריטים שחולקים מזהה נערכים יחד, ופריט חדש עם
 * מזהה קיים "לא נראה". מקורות: נתונים מהקובץ הישן + מונה (seq) שנשאר נמוך במכשיר כשה-meta לא נטען (nextId חזר
 * על מזהים שהמכשיר כבר הנפיק — הסריקה במיגרציה לא הכירה מזהים עם תג-מכשיר).
 * התיקון: ריפוי דטרמיניסטי (טעינה = עדכון-חי מהענן), רצפת-מונה לפי תג-המכשיר, ומגן ברגע-ההוספה.
 */
import { describe, expect, it } from 'vitest';
import { dedupeIds, healFamilyIds, healSupporterIds, ownSeqFloor, allNestedIds } from '../dupIds';
import { migrate } from '../../store/persist';
import { applyEntityPartial } from '../cloud-merge';
import { useApp } from '../../store/useApp';
import { emptyDb, type Db, type Supporter, type Family } from '../../types/domain';
import { planAddName } from '../ayin';
import { planAddPrayerName } from '../../components/supporters/prayer';

const sup = (over: Partial<Supporter> = {}): Supporter => ({
  id: 'sp1', name: 'משפחת כהן', phone: '', email: '', address: '', idNum: '', cat: '', donations: [], count: 0, ils: 0, usd: 0, first: '', last: '', nextDate: '',
  ...over,
} as unknown as Supporter);
const ayinWith = (names: { id: string; name: string; eyes: number | '' }[]) =>
  ({ stage: 'eyes', names: names.map((n) => ({ ...n, done: false })), log: [], answers: [], note: '', nextTalk: '', nextTalkTime: '', paid: false } as unknown as Supporter['ayin']);
// כמו בנתונים מהקובץ הישן: שלושה שמות עם אותו מזהה
const TWINS = ayinWith([{ id: 'an5', name: 'ראובן', eyes: 3 }, { id: 'an5', name: 'שמעון', eyes: 3 }, { id: 'an5', name: 'לוי', eyes: 3 }]);

describe('🧬 dedupeIds — טהור, דטרמיניסטי, אותה הפניה כשתקין', () => {
  it('הראשון שומר; כפולים/ריקים מקבלים id~index; תקין ⇒ אותה הפניה', () => {
    const list = [{ id: 'a' }, { id: 'a' }, { id: '' }, { id: 'b' }, { id: 'a' }];
    expect(dedupeIds(list, 'x').map((x) => x.id)).toEqual(['a', 'a~1', 'x~2', 'b', 'a~4']);
    const ok = [{ id: 'a' }, { id: 'b' }];
    expect(dedupeIds(ok, 'x')).toBe(ok);
    expect(dedupeIds(list, 'x')).toEqual(dedupeIds(list, 'x')); // דטרמיניסטי
  });
  it('לא מתנגש במזהה קיים שנראה כמו הסיומת', () => {
    expect(dedupeIds([{ id: 'a' }, { id: 'a' }, { id: 'a~1' }], 'x').map((x) => x.id)).toEqual(['a', 'a~1~', 'a~1']);
  });
});

describe('(1)(3) שמות-לטיפול/לתפילה כפולים — הטעינה מרפאת, ועריכה נוגעת רק בפריט אחד', () => {
  it('migrate: שלושה "תאומים" ⇒ שלושה מזהים; עריכת-הערה/כמות על אחד לא משנה את האחרים', () => {
    const db = migrate({ ...emptyDb(), supporters: [sup({ ayin: TWINS, prayerNames: [{ id: 'pr1', name: 'א', note: '', addedAt: '', done: false }, { id: 'pr1', name: 'ב', note: '', addedAt: '', done: false }] } as never)] })!;
    const names = db.supporters[0].ayin!.names;
    expect(new Set(names.map((n) => n.id)).size).toBe(3);
    expect(new Set(db.supporters[0].prayerNames!.map((p) => p.id)).size).toBe(2);
    useApp.setState({ db });
    useApp.getState().ayinSetNameNote('sp1', names[0].id, 'הערה רק לראובן');
    useApp.getState().ayinSetNameEyes('sp1', names[1].id, 9);
    const after = useApp.getState().db.supporters[0].ayin!.names;
    expect(after.map((n) => [n.name, n.eyes, n.note ?? ''])).toEqual([['ראובן', 3, 'הערה רק לראובן'], ['שמעון', 9, ''], ['לוי', 3, '']]);
  });
  it('עדכון-חי מהענן (מסמך עם כפולים) ⇒ אותם מזהים בדיוק כמו בטעינה', () => {
    const viaLoad = migrate({ ...emptyDb(), supporters: [sup({ ayin: TWINS })] })!.supporters[0].ayin!.names.map((n) => n.id);
    const viaLive = applyEntityPartial({ ...emptyDb(), supporters: [sup()] } as Db, 'supporters', [{ id: 'sp1', data: { ...sup({ ayin: TWINS }) }, deleted: false }])
      .supporters[0].ayin!.names.map((n) => n.id);
    expect(viaLive).toEqual(viaLoad);
  });
  it('(3) מונה שחזר אחורה: הוספת שם שני מקבלת מזהה חדש — שני השמות נשארים נפרדים', () => {
    // מצב-אמת: המכשיר כבר הנפיק an10, והמונה המקומי נשאר 10 (ה-meta לא נטען)
    useApp.setState({ db: { ...emptyDb(), seq: 10, supporters: [sup({ ayin: ayinWith([{ id: 'an10', name: 'ראובן', eyes: '' }]) })] } as Db });
    useApp.getState().ayinAddName('sp1', 'שמעון', 2);
    const names = useApp.getState().db.supporters[0].ayin!.names;
    expect(names.map((n) => n.name)).toEqual(['ראובן', 'שמעון']);
    expect(new Set(names.map((n) => n.id)).size).toBe(2);
    useApp.getState().ayinSetNameNote('sp1', names[1].id, 'רק לשמעון');
    expect(useApp.getState().db.supporters[0].ayin!.names[0].note).toBeUndefined();
  });
  it('מגן ההוספה גם בשמות-לתפילה', () => {
    const plan = planAddPrayerName([{ id: 'pr7', name: 'א', note: '', addedAt: '', done: false }], 'pr7', 'ב', '', '2026-12-13');
    expect(new Set(plan.list.map((p) => p.id)).size).toBe(2);
    const p2 = planAddName(ayinWith([{ id: 'an3', name: 'א', eyes: '' }]) as never, 'ב', '', 'an3');
    expect(p2.ok && new Set(p2.names.map((n) => n.id)).size).toBe(2);
  });
});

describe('(2) בני-משפחה עם מזהה כפול', () => {
  const fam = (members: { id: string; first: string }[]): Family => ({ id: 'f1', name: 'כהן', status: 'active', members } as unknown as Family);
  it('הטעינה והעדכון-החי מגיעים לאותם מזהים, וכולם שונים', () => {
    const raw = fam([{ id: 'm3', first: 'דוד' }, { id: 'm3', first: 'שרה' }, { id: 'm3', first: 'משה' }]);
    const viaLoad = migrate({ ...emptyDb(), families: [raw] })!.families[0].members.map((m) => m.id);
    const viaLive = applyEntityPartial({ ...emptyDb(), families: [fam([])] } as Db, 'families', [{ id: 'f1', data: raw, deleted: false }]).families[0].members.map((m) => m.id);
    expect(new Set(viaLoad).size).toBe(3);
    expect(viaLive).toEqual(viaLoad);
  });
  it('משפחה תקינה ⇒ אותה הפניה (בלי כתיבה מיותרת לענן)', () => {
    const ok = fam([{ id: 'm1', first: 'א' }, { id: 'm2', first: 'ב' }]);
    expect(healFamilyIds(ok)).toBe(ok);
    const s = sup({ ayin: ayinWith([{ id: 'a', name: 'א', eyes: '' }]) });
    expect(healSupporterIds(s)).toBe(s);
  });
});

describe('רצפת-המונה לפי תג-המכשיר', () => {
  it('מזהים שהמכשיר הנפיק (prefix+seq+tag) ⇒ המונה מעליהם; מכשיר אחר/תג ריק ⇒ לא נוגע', () => {
    expect(ownSeqFloor(['an41k3x9z', 'sp7k3x9z', 'an99other', 'f12'], 'k3x9z')).toBe(42);
    expect(ownSeqFloor(['an41k3x9z'], '')).toBe(0);
    expect(ownSeqFloor(['zzk3x9z'], 'k3x9z')).toBe(0);
  });
  it('אוסף כל המזהים כולל פנימיים (שמות, בני-משפחה, שמות-לתפילה)', () => {
    const ids = [...allNestedIds({ supporters: [{ id: 's1', ayin: { names: [{ id: 'n1' }] }, prayerNames: [{ id: 'p1' }] }], families: [{ id: 'f1', members: [{ id: 'm1' }] }] })];
    expect(ids).toEqual(expect.arrayContaining(['s1', 'n1', 'p1', 'f1', 'm1']));
  });
});
