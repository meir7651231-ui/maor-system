/**
 * ✍️ עריכות שטרם אושרו בענן (מאור, 24.12.2026).
 *
 * עד עכשיו «הענן מנצח» חל על המסמך כולו: שם/כמות/הערה שהוקלדו לפני שהחיבור לענן
 * הושלם (אצל הלקוח — דקות ארוכות, לפעמים כל הסשן), או בזמן שהגיע עדכון ממחשב אחר
 * לאותו כרטיס, נדרסו בשקט. כאן זוכרים לכל רשומה שנערכה את **מצב-הבסיס** שלה (לפני
 * העריכה), וכשמגיעה גרסת-ענן ממזגים שלוש-דרכים: מה שנערך כאן נשמר, מה שנערך שם
 * מגיע, ורק כשאותו שדה-בדיוק נערך בשני הצדדים — הענן מנצח, כמו קודם.
 *
 * תרומות/תשלומים ומוניהם מחוץ למיזוג הזה במכוון — להם מסלול-כסף משלהם
 * (mergeDonationsPreserving), ואין לגעת בו. יוצא-דופן אחד (28.12.2026): `hist` — חיובי-האשראי
 * שחוברו לכרטיס. לשורות שם אין rid ואף מסלול-כסף לא שמר עליהן, ולכן חיוב שחובר לפני
 * שהחיבור הושלם נמחק מהכרטיס בשקט. חיוב ששויך כאן לכרטיס וטרם אושר — נשמר (`noteAttached`).
 */
import type { Db, Supporter } from '../types/domain';
import { ENTITY_COLLECTIONS } from './cloud-diff';
import { isCryptoActive, nsLsKey } from '../store/persist';

type Rec = Record<string, unknown>;
/** base = הרשומה לפני העריכה הראשונה שטרם אושרה; sent = הגרסה שנשלחה ועוד לא אושרה;
 *  attached = חיובי-אשראי שחוברו כאן לכרטיס וטרם הגיעו לענן (מספרי-עסקה). */
interface Pending { base: Rec; sent?: Rec; attached?: string[] }

const LS_BASE = 'maor_pending_edits';
/** מעל זה (ייבוא/פעולת-המון) מסתפקים בזיכרון — לא מנפחים את localStorage. */
const PERSIST_MAX = 300;

let map = new Map<string, Pending>();
let loadedFor: string | null = null;

const keyOf = (col: string, id: string) => col + '|' + id;

/** טעינה עצלה, פר-ארגון (nsLsKey) — עריכות מסשן קודם שנסגר לפני שהחיבור הושלם. */
function ensure(): void {
  const k = nsLsKey(LS_BASE);
  if (loadedFor === k) return;
  loadedFor = k;
  map = new Map();
  try {
    const raw = JSON.parse(localStorage.getItem(k) ?? '{}') as Record<string, Pending>;
    for (const [id, p] of Object.entries(raw)) if (p && typeof p.base === 'object' && p.base) map.set(id, p);
  } catch { /* חסום/פגום — זיכרון בלבד */ }
}

function save(): void {
  try {
    const k = nsLsKey(LS_BASE);
    // הצפנה מקומית פעילה ⇒ לעולם לא כותבים רשומות גלויות לדיסק
    if (!map.size || map.size > PERSIST_MAX || isCryptoActive()) localStorage.removeItem(k);
    // `attached` לא נשמר לדיסק: אחרי סגירה החיוב ממילא עוד ממתין בענן ומחובר מחדש — ואילו שיוך ישן
    // שקם אחרי ימים היה עלול להחזיר חיוב שבינתיים הוסר או נרשם אצל תורם אחר
    else localStorage.setItem(k, JSON.stringify(Object.fromEntries([...map].map(([id, { base, sent }]) => [id, { base, sent }]))));
  } catch { /* מכסה/חסום — זיכרון בלבד */ }
}

/** רישום עריכה מקומית: לכל רשומה קיימת שהשתנתה נשמר מצבה שלפני העריכה הראשונה. */
export function notePending(prev: Db, next: Db): void {
  ensure();
  let touched = false;
  for (const col of ENTITY_COLLECTIONS) {
    const a = prev[col] as Array<{ id: string }>;
    const b = next[col] as Array<{ id: string }>;
    if (a === b) continue;
    const before = new Map(a.map((x) => [x.id, x]));
    for (const x of b) {
      const old = before.get(x.id);
      if (!old || old === x) continue;
      const p = map.get(keyOf(col, x.id));
      if (p) {
        // חיוב ששויך כאן והוסר כאן כבר לא "שלנו" (ייבוא מאוחר יותר עלול להשתמש באותו מספר)
        if (p.attached?.length) {
          const here = new Set(rowsOf((x as unknown as Rec).hist).map(histKey));
          p.attached = p.attached.filter((k) => here.has(k));
        }
        continue;
      }
      map.set(keyOf(col, x.id), { base: old as unknown as Rec });
      touched = true;
    }
  }
  if (touched) save();
}

/** לפני שליחה: מסמן מה נשלח, כדי שהד-הענן שלו לא ידרוס הקלדה שהמשיכה בינתיים. */
export function markSent(sets: Array<{ col: string; id: string; data: unknown }>): void {
  ensure();
  let touched = false;
  for (const s of sets) {
    const p = map.get(keyOf(s.col, s.id));
    if (p) { p.sent = s.data as Rec; touched = true; }
  }
  if (touched) save();
}

/** אחרי אישור-שרת: מה שלא השתנה מאז נמחק מהרשימה; מה שהמשיך להשתנות מתבסס על מה שנשלח. */
export function confirmSent(sets: Array<{ col: string; id: string; data: unknown }>, live: Db): void {
  ensure();
  let touched = false;
  const liveMaps = new Map<string, Map<string, unknown>>();
  for (const s of sets) {
    const k = keyOf(s.col, s.id);
    if (!map.has(k)) continue;
    let byId = liveMaps.get(s.col);
    if (!byId) liveMaps.set(s.col, (byId = new Map(((live as unknown as Record<string, Array<{ id: string }>>)[s.col] ?? []).map((x) => [x.id, x]))));
    const now = byId.get(s.id);
    if (!now || sameValue(now, s.data)) map.delete(k);
    else {
      const attached = stillMine(map.get(k)?.attached, (s.data as Rec).hist);
      map.set(k, { base: s.data as Rec, ...(attached.length ? { attached } : {}) });
    }
    touched = true;
  }
  if (touched) save();
}

export function clearPending(): void {
  ensure();
  map.clear();
  save();
}

/** השוואה בלי תלות בסדר-המפתחות (Firestore מחזיר ממוין); undefined = חסר. */
export function sameValue(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (!a || !b || typeof a !== 'object' || typeof b !== 'object') return false;
  if (Array.isArray(a) || Array.isArray(b)) {
    return Array.isArray(a) && Array.isArray(b) && a.length === b.length && a.every((x, i) => sameValue(x, b[i]));
  }
  const ra = a as Rec, rb = b as Rec;
  for (const k of new Set([...Object.keys(ra), ...Object.keys(rb)])) if (!sameValue(ra[k], rb[k])) return false;
  return true;
}

const isObj = (v: unknown): v is Rec => !!v && typeof v === 'object' && !Array.isArray(v);
const idOf = (v: unknown): string | null => (isObj(v) && (typeof v.id === 'string' || typeof v.id === 'number') ? String(v.id) : null);

/** מיזוג ערך: bases = המצבים שממנו יצאנו (לפני העריכה / מה שכבר נשלח). */
function merge3(bases: unknown[], local: unknown, cloud: unknown): unknown {
  if (sameValue(local, cloud)) return cloud;
  if (bases.length > 1 && sameValue(cloud, bases[1])) return local; // הד של מה ששלחנו — ההקלדה המשיכה
  if (sameValue(local, bases[0])) return cloud; // לא נערך כאן
  if (sameValue(cloud, bases[0])) return local; // לא נערך שם
  if (Array.isArray(local) && Array.isArray(cloud)) return mergeLists(bases, local, cloud);
  if (isObj(local) && isObj(cloud)) {
    const out: Rec = { ...cloud };
    for (const k of new Set([...Object.keys(local), ...Object.keys(cloud)])) {
      const v = merge3(bases.map((b) => (isObj(b) ? b[k] : undefined)), local[k], cloud[k]);
      if (v === undefined) delete out[k];
      else out[k] = v;
    }
    return out;
  }
  return cloud; // אותו שדה נערך בשני הצדדים — הענן מנצח, כמו קודם
}

function mergeLists(bases: unknown[], local: unknown[], cloud: unknown[]): unknown[] {
  const baseLists = bases.map((b) => (Array.isArray(b) ? (b as unknown[]) : []));
  const keyed = [...local, ...cloud].every((x) => idOf(x) !== null);
  // רשימה בלי מזהים (יומן/תשובות) — הזהות היא התוכן עצמו
  const find = (list: unknown[], x: unknown) => (keyed ? list.find((y) => idOf(y) === idOf(x)) : list.find((y) => sameValue(y, x)));
  const out: unknown[] = [];
  for (const c of cloud) {
    const l = find(local, c);
    if (l !== undefined) out.push(keyed ? merge3(baseLists.map((b) => find(b, c)), l, c) : c);
    else if (!baseLists.some((b) => sameValue(find(b, c), c))) out.push(c); // נוסף/נערך שם; אחרת — נמחק כאן
  }
  for (const l of local) {
    if (find(cloud, l) !== undefined) continue;
    if (!sameValue(find(baseLists[0], l), l)) out.push(l); // נוסף/נערך כאן; אחרת — נמחק שם
  }
  return out;
}

/** שדות-כסף — מחוץ למיזוג (mergeDonationsPreserving אחראי עליהם, ללא שינוי). */
const MONEY: Record<string, readonly string[]> = {
  supporters: ['donations', 'count', 'ils', 'usd', 'hist'],
  enrollments: ['payments'],
};

/** זהות של שורת-חיוב: מספר-עסקה, אחרת אסמכתא, אחרת התוכן עצמו. */
const histKey = (h: unknown): string => {
  const r = isObj(h) ? h : {};
  const txn = String(r.txn ?? '').trim();
  const ref = String(r.ref ?? '').trim();
  return txn ? 'txn:' + txn : ref ? 'ref:' + ref : 'row:' + [r.d, r.a, r.c, r.clearer].join('|');
};

const rowsOf = (v: unknown): unknown[] => (Array.isArray(v) ? v : []);
const money = (h: unknown): string => { const r = isObj(h) ? h : {}; return [r.d, r.a, r.c || '₪'].join('|'); };
const hasTxn = (h: unknown): boolean => isObj(h) && !!String(h.txn ?? '').trim();

/** חיובים בכרטיס: **גרסת-הענן, כמו תמיד** — ובנוסף רק חיובים ששויכו כאן בשמם (`noteAttached`) ועוד לא
 *  הגיעו לענן. ייבוא קובץ, מיזוג כרטיסים וכל שינוי אחר ב-hist לא נוגעים בכלל הזה, ולכן לא יכולים
 *  להכפיל שורה. אם מחשב אחר רשם בינתיים אותו סכום באותו יום בלי מספר — לא מוסיפים; החיוב נשאר ממתין. */
function withAttached(attached: string[], base: unknown, local: unknown, cloud: unknown): unknown {
  const c = rowsOf(cloud);
  const there = new Set(c.map(histKey));
  const since = c.filter((o) => !rowsOf(base).some((x) => sameValue(x, o)));
  const mine = rowsOf(local).filter((h) => {
    const k = histKey(h);
    if (!attached.includes(k) || there.has(k)) return false;
    there.add(k);
    return !since.some((o) => money(o) === money(h) && !(hasTxn(o) && hasTxn(h)));
  });
  return mine.length ? [...c, ...mine] : cloud;
}

/** רישום חיובי-אשראי שחוברו עכשיו לכרטיסים (לפני setDb): השורות שנוספו בסוף ה-hist. */
export function noteAttached(prev: Supporter[], next: Supporter[]): void {
  ensure();
  const before = new Map(prev.map((s) => [s.id, s]));
  let touched = false;
  for (const s of next) {
    const old = before.get(s.id);
    if (!old || old === s) continue;
    const keys = (s.hist ?? []).slice((old.hist ?? []).length).map(histKey);
    if (!keys.length) continue;
    const k = keyOf('supporters', s.id);
    const p = map.get(k) ?? { base: old as unknown as Rec };
    map.set(k, { ...p, attached: [...new Set([...(p.attached ?? []), ...keys])] });
    touched = true;
  }
  if (touched) save();
}

/** בחיבור: חיוב שכבר רשום בענן אצל תורם כלשהו (שויך במחשב אחר) לא נרשם אצל תורם נוסף. */
export function forgetAttachedElsewhere(cloudSupporters: Supporter[]): void {
  ensure();
  const mine = [...map.values()].filter((p) => p.attached?.length);
  if (!mine.length) return;
  const there = new Set<string>();
  for (const s of cloudSupporters) for (const h of s.hist ?? []) if (hasTxn(h)) there.add(histKey(h)); // אסמכתא לבדה אינה ייחודית
  for (const p of mine) p.attached = p.attached!.filter((k) => !there.has(k));
}

/** חיוב שכבר נמצא בענן מפסיק להיות "שלנו" — אם יוסר משם, הוא לא קם לתחייה. */
const stillMine = (attached: string[] | undefined, cloudHist: unknown): string[] => {
  if (!attached?.length) return [];
  const there = new Set(rowsOf(cloudHist).map(histKey));
  return attached.filter((k) => !there.has(k));
};

/** גרסת-ענן של רשומה שיש לה עריכה מקומית שטרם אושרה ⇒ ממוזגת; אחרת ⇒ אותה הפניה. */
export function keepPendingEdits(col: string, local: Rec, cloud: Rec): Rec {
  ensure();
  const p = map.get(keyOf(col, String(cloud.id)));
  if (!p) return cloud;
  const bases = p.sent ? [p.base, p.sent] : [p.base];
  const merged = merge3(bases, local, cloud) as Rec;
  const attached = stillMine(p.attached, cloud.hist);
  if (attached.length !== (p.attached?.length ?? 0)) { p.attached = attached; save(); }
  if (merged === cloud) return cloud;
  const out: Rec = { ...merged };
  for (const f of MONEY[col] ?? []) {
    const v = f === 'hist' && attached.length ? withAttached(attached, p.base.hist, local.hist, cloud.hist) : cloud[f];
    if (v === undefined) delete out[f];
    else out[f] = v;
  }
  return out;
}
