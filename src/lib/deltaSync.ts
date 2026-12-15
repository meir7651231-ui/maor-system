/**
 * ⚡ טעינת-שינויים-בלבד (Delta) — 15.12.2026, «7 דקות להיטען» אצל הלקוח החי.
 *
 * הרקע: במצב-תאימות (סינון-אינטרנט) אין מטמון-Firestore בדפדפן, ולכן כל כניסה הורידה מחדש את **כל** 21K
 * הרשומות (pullAll) — ואחר-כך עוד פעם (snapshot-ראשון של המאזינים). דרך הסינון זה ~7 דקות.
 *
 * העיקרון: כל מסמך-ישות שנכתב נושא חותמת-זמן `_u` (מילישניות, שעון-הכותב — **לא** serverTimestamp: חותמת-שרת
 * הייתה מחזירה "הד" של כל כתיבה-שלנו ודורסת עריכה-מקומית חדשה יותר). אחרי משיכה-מלאה אחת נשמר במסד-המקומי
 * `syncMark` (אטומי עם הנתונים); בכניסה הבאה מושכים רק `_u > mark − מרווח`, ובודקים ספירה-מהשרת לכל אוסף
 * (בקשה קצרה שעוברת סינון) — אי-התאמה ⇒ משיכה-מלאה **לאותו אוסף בלבד**. מחיקות מגיעות ממצבות `delLog`.
 * פעם בשבוע — משיכה-מלאה (רשת-ביטחון לכותבים בגרסה-ישנה בלי `_u`).
 *
 * טהור לחלוטין (בלי store/DOM/Firebase) — נבדק ביחידה.
 */
import type { DelEntry } from '../types/domain';

/** שם שדה-החותמת במסמכי-הענן (מקולף בקריאה — לעולם לא נכנס למסד-המקומי). */
export const STAMP = '_u';
/** מרווח-חפיפה אחורה (שעוני-מחשבים לא מסונכרנים) — משיכה כפולה של חלון קטן היא אידמפוטנטית. */
export const DELTA_MARGIN_MS = 6 * 60 * 60 * 1000;
/** משיכה-מלאה לפחות פעם בתקופה הזו. */
export const FULL_EVERY_MS = 7 * 24 * 60 * 60 * 1000;

export interface SyncMark {
  /** מפתח ארגון|משתמש — סימן של ארגון/חשבון אחר אינו תקף כאן. */
  key: string;
  /** החותמת-הגבוהה שנראתה (ms), חסומה מלמעלה בשעון-המכשיר-הקורא. */
  t: number;
  /** מתי בוצעה המשיכה-המלאה האחרונה (שעון-המכשיר, ms). */
  full: number;
}

export function markKey(slug: string, uid: string): string {
  return slug + '|' + uid;
}

/** האם הסימן תקין-מבנית (מסד ערוך/ישן ⇒ לא). */
export function isMark(m: unknown): m is SyncMark {
  const x = m as SyncMark | null | undefined;
  return !!x && typeof x === 'object' && typeof x.key === 'string' && Number.isFinite(x.t) && Number.isFinite(x.full);
}

/** משיכה מלאה או דלתא. דלתא רק כשזכאי, יש סימן לאותו ארגון/חשבון, ומשיכה-מלאה קרתה בשבוע האחרון. */
export function planPullMode(o: { eligible: boolean; mark: unknown; key: string; now: number }): 'full' | 'delta' {
  if (!o.eligible || !isMark(o.mark)) return 'full';
  if (o.mark.key !== o.key) return 'full';
  if (o.now - o.mark.full > FULL_EVERY_MS || o.mark.full > o.now + DELTA_MARGIN_MS) return 'full';
  return 'delta';
}

/** "מאז" לשאילתה ולמאזינים: הסימן פחות המרווח (לא שלילי). */
export function deltaSince(mark: SyncMark): number {
  return Math.max(0, mark.t - DELTA_MARGIN_MS);
}

/** קילוף החותמת ממסמך-ענן. מחזיר את הנתונים בלי `_u` + החותמת (אם תקינה). אותה הפניה כשאין חותמת. */
export function stripStamp(data: Record<string, unknown>): { data: Record<string, unknown>; stamp: number | undefined } {
  if (!data || typeof data !== 'object' || !(STAMP in data)) return { data, stamp: undefined };
  const { [STAMP]: raw, ...rest } = data;
  return { data: rest, stamp: typeof raw === 'number' && Number.isFinite(raw) ? raw : undefined };
}

/** הסימן החדש אחרי משיכה מוצלחת. החותמת לעולם לא יורדת ולא קופצת מעבר לשעון-המכשיר (כותב עם שעון-עתידי). */
export function nextMark(prev: SyncMark | null, o: { key: string; maxSeen: number | undefined; now: number; full: boolean }): SyncMark {
  const base = prev && prev.key === o.key ? prev : null;
  const seen = typeof o.maxSeen === 'number' && Number.isFinite(o.maxSeen) ? Math.min(o.maxSeen, o.now) : 0;
  return { key: o.key, t: Math.max(base?.t ?? 0, seen), full: o.full ? o.now : (base?.full ?? 0) };
}

/** מזהי-המצבות לאוסף — מחיקות שהדלתא לא רואה (מסמך שנמחק לא חוזר בשאילתה). */
export function tombIdsFor(col: string, ...logs: Array<readonly DelEntry[] | undefined>): Set<string> {
  const out = new Set<string>();
  for (const log of logs) for (const e of log ?? []) if (e && e.col === col && typeof e.id === 'string') out.add(e.id);
  return out;
}

/** מצבות **חדשות** (קיימות ב-next ולא ב-prev) — להחלה חיה במאזין-ה-meta במצב-דלתא. */
export function newTombs(prev: readonly DelEntry[] | undefined, next: readonly DelEntry[] | undefined): DelEntry[] {
  const seen = new Set((prev ?? []).map((e) => e.col + '|' + e.id));
  return (next ?? []).filter((e) => e && !seen.has(e.col + '|' + e.id));
}

/* ── רשומות "מלוכלכות": נכתבו מקומית ועוד לא אושרו בענן (במצב-תאימות אין תור-כתיבה מתמיד ב-SDK) ── */

export type DirtyKey = string; // `${col}|${id}`

export function dirtyKeysOf(diff: { sets: Array<{ col: string; id: string }>; deletes: Array<{ col: string; id: string }> }): DirtyKey[] {
  return [...diff.sets, ...diff.deletes].map((x) => x.col + '|' + x.id);
}

export function parseDirty(raw: string | null): DirtyKey[] {
  if (!raw) return [];
  try {
    const v = JSON.parse(raw) as unknown;
    return Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string' && x.includes('|')) : [];
  } catch {
    return [];
  }
}

/** תקרה — רשימה שלא נוקתה לעולם לא תתנפח (מעבר לתקרה הוותיקות נשמטות; משיכה-מלאה שבועית מכסה). */
export const DIRTY_CAP = 5000;

export function addDirty(cur: readonly DirtyKey[], keys: readonly DirtyKey[]): DirtyKey[] {
  if (!keys.length) return [...cur];
  const s = new Set(cur);
  for (const k of keys) s.add(k);
  return [...s].slice(-DIRTY_CAP);
}

export function removeDirty(cur: readonly DirtyKey[], keys: readonly DirtyKey[]): DirtyKey[] {
  if (!keys.length) return [...cur];
  const drop = new Set(keys);
  return cur.filter((k) => !drop.has(k));
}

/**
 * מהרשומות המלוכלכות ⇒ diff לדחיפה אחרי לחיצת-יד בדלתא: קיימת מקומית ⇒ set של הגרסה המקומית; לא קיימת
 * (נמחקה מקומית) ⇒ delete. אוסף לא-מוכר מדולג.
 */
export function dirtyDiff(
  dirty: readonly DirtyKey[],
  db: Record<string, unknown>,
  cols: readonly string[],
): { sets: Array<{ col: string; id: string; data: unknown }>; deletes: Array<{ col: string; id: string }> } {
  const sets: Array<{ col: string; id: string; data: unknown }> = [];
  const deletes: Array<{ col: string; id: string }> = [];
  const byCol = new Map<string, Map<string, unknown>>();
  for (const k of dirty) {
    const i = k.indexOf('|');
    const col = k.slice(0, i);
    const id = k.slice(i + 1);
    if (!cols.includes(col) || !id) continue;
    let m = byCol.get(col);
    if (!m) {
      m = new Map(((db[col] as Array<{ id: string }> | undefined) ?? []).map((x) => [x.id, x]));
      byCol.set(col, m);
    }
    const rec = m.get(id);
    if (rec) sets.push({ col, id, data: rec });
    else deletes.push({ col, id });
  }
  return { sets, deletes };
}

/**
 * החלת שינויים על רשימה-מקומית: עדכון במקום (שומר סדר), חדשים לראש (כמו upsertIn), מצבות יורדות.
 * אותה הפניה לרשומות שלא השתנו — ה-diff של הסנכרון לא "רואה" שינוי מדומה.
 */
export function mergeDeltaList<T extends { id: string }>(local: readonly T[], changed: readonly T[], tombs: ReadonlySet<string>): T[] {
  const inc = new Map(changed.map((x) => [x.id, x]));
  const kept: T[] = [];
  for (const x of local) {
    if (tombs.has(x.id)) continue;
    const c = inc.get(x.id);
    if (c) { inc.delete(x.id); kept.push(c); } else kept.push(x);
  }
  const fresh = [...inc.values()].filter((x) => !tombs.has(x.id));
  return [...fresh, ...kept];
}
