/** ⚡ deltaSync — מנוע טהור של טעינת-שינויים-בלבד (15.12.2026). */
import { describe, expect, it } from 'vitest';
import {
  DELTA_MARGIN_MS, DIRTY_CAP, FULL_EVERY_MS, addDirty, deltaSince, dirtyDiff, dirtyKeysOf, isMark, mergeDeltaList,
  newTombs, nextMark, parseDirty, planPullMode, removeDirty, stripStamp, tombIdsFor,
} from '../deltaSync';

const NOW = 1_800_000_000_000;
const mark = (o: Partial<{ key: string; t: number; full: number }> = {}) => ({ key: 'a|u', t: NOW - 1000, full: NOW - 1000, ...o });

describe('planPullMode', () => {
  it('דלתא רק כשזכאי + סימן תקף לאותו מפתח + משיכה-מלאה בשבוע האחרון', () => {
    expect(planPullMode({ eligible: true, mark: mark(), key: 'a|u', now: NOW })).toBe('delta');
    expect(planPullMode({ eligible: false, mark: mark(), key: 'a|u', now: NOW })).toBe('full');
    expect(planPullMode({ eligible: true, mark: undefined, key: 'a|u', now: NOW })).toBe('full');
    expect(planPullMode({ eligible: true, mark: { key: 'a|u', t: 'x' }, key: 'a|u', now: NOW })).toBe('full');
    expect(planPullMode({ eligible: true, mark: mark(), key: 'b|u', now: NOW })).toBe('full');
    expect(planPullMode({ eligible: true, mark: mark({ full: NOW - FULL_EVERY_MS - 1 }), key: 'a|u', now: NOW })).toBe('full');
    expect(planPullMode({ eligible: true, mark: mark({ full: NOW + DELTA_MARGIN_MS + 1 }), key: 'a|u', now: NOW })).toBe('full'); // שעון שקפץ אחורה
  });
  it('deltaSince = t פחות מרווח, לא שלילי', () => {
    expect(deltaSince(mark({ t: NOW }))).toBe(NOW - DELTA_MARGIN_MS);
    expect(deltaSince(mark({ t: 5 }))).toBe(0);
  });
  it('isMark דוחה NaN/חסר', () => {
    expect(isMark(mark())).toBe(true);
    expect(isMark({ key: 'a', t: NaN, full: 1 })).toBe(false);
    expect(isMark(null)).toBe(false);
  });
});

describe('stripStamp', () => {
  it('מקלף `_u` ומחזיר חותמת; בלי חותמת ⇒ אותה הפניה', () => {
    const r = stripStamp({ id: 'x', name: 'n', _u: 42 });
    expect(r).toEqual({ data: { id: 'x', name: 'n' }, stamp: 42 });
    const d = { id: 'y' };
    expect(stripStamp(d).data).toBe(d);
    expect(stripStamp({ id: 'z', _u: 'bad' })).toEqual({ data: { id: 'z' }, stamp: undefined });
  });
});

describe('nextMark', () => {
  it('לא יורד, חסום בשעון-המכשיר, full מתחדש רק במשיכה-מלאה', () => {
    const p = mark({ t: NOW - 500, full: NOW - 9999 });
    expect(nextMark(p, { key: 'a|u', maxSeen: NOW - 800, now: NOW, full: false })).toEqual({ key: 'a|u', t: NOW - 500, full: NOW - 9999 });
    expect(nextMark(p, { key: 'a|u', maxSeen: NOW + 99999, now: NOW, full: false }).t).toBe(NOW); // כותב עם שעון-עתידי
    expect(nextMark(p, { key: 'a|u', maxSeen: undefined, now: NOW, full: true })).toEqual({ key: 'a|u', t: NOW - 500, full: NOW });
    expect(nextMark(p, { key: 'b|u', maxSeen: NOW - 800, now: NOW, full: true })).toEqual({ key: 'b|u', t: NOW - 800, full: NOW }); // מפתח אחר ⇒ מתחילים מאפס
  });
});

describe('מצבות', () => {
  const log = [{ at: 'x', col: 'families', id: 'f1' }, { at: 'x', col: 'supporters', id: 's1' }];
  it('tombIdsFor מאחד יומנים לפי אוסף', () => {
    expect([...tombIdsFor('families', log, [{ at: 'y', col: 'families', id: 'f2' }], undefined)].sort()).toEqual(['f1', 'f2']);
  });
  it('newTombs = רק מה שחדש', () => {
    expect(newTombs(log.slice(0, 1), log)).toEqual([log[1]]);
    expect(newTombs(undefined, undefined)).toEqual([]);
  });
});

describe('mergeDeltaList', () => {
  it('עדכון במקום, חדשים לראש, מצבות יורדות, אותה הפניה לשאר', () => {
    const a = { id: 'a', v: 1 }, b = { id: 'b', v: 1 }, c = { id: 'c', v: 1 };
    const out = mergeDeltaList([a, b, c], [{ id: 'b', v: 2 }, { id: 'n', v: 1 }, { id: 'dead', v: 1 }], new Set(['c', 'dead']));
    expect(out.map((x) => x.id)).toEqual(['n', 'a', 'b']);
    expect(out[1]).toBe(a);
    expect(out[2].v).toBe(2);
  });
});

describe('רשומות מלוכלכות', () => {
  it('מפתחות, הוספה/הסרה, תקרה, פרסור חסין', () => {
    expect(dirtyKeysOf({ sets: [{ col: 'families', id: 'f1' }], deletes: [{ col: 'events', id: 'e1' }] })).toEqual(['families|f1', 'events|e1']);
    expect(addDirty(['a|1'], ['a|1', 'b|2'])).toEqual(['a|1', 'b|2']);
    expect(removeDirty(['a|1', 'b|2'], ['a|1'])).toEqual(['b|2']);
    const many = Array.from({ length: DIRTY_CAP + 10 }, (_, i) => 'c|' + i);
    expect(addDirty([], many)).toHaveLength(DIRTY_CAP);
    expect(parseDirty('not json')).toEqual([]);
    expect(parseDirty(JSON.stringify(['ok|1', 5, 'bad']))).toEqual(['ok|1']);
  });
  it('dirtyDiff: קיים ⇒ set של המקומי; חסר ⇒ delete; אוסף זר מדולג', () => {
    const db = { families: [{ id: 'f1', name: 'כהן' }] };
    expect(dirtyDiff(['families|f1', 'families|f2', 'weird|x'], db, ['families'])).toEqual({
      sets: [{ col: 'families', id: 'f1', data: { id: 'f1', name: 'כהן' } }],
      deletes: [{ col: 'families', id: 'f2' }],
    });
  });
});
