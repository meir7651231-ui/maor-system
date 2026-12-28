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
 * שהחיבור הושלם נמחק מהכרטיס בשקט. שורה שנוספה כאן ועוד לא אושרה — נשמרת (`keepNewHist`).
 */
import type { Db } from '../types/domain';
import { ENTITY_COLLECTIONS } from './cloud-diff';
import { isCryptoActive, nsLsKey } from '../store/persist';

type Rec = Record<string, unknown>;
/** base = הרשומה לפני העריכה הראשונה שטרם אושרה; sent = הגרסה שנשלחה ועוד לא אושרה. */
interface Pending { base: Rec; sent?: Rec }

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
    else localStorage.setItem(k, JSON.stringify(Object.fromEntries(map)));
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
      if (!old || old === x || map.has(keyOf(col, x.id))) continue;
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
      const sent = s.data as Rec;
      // שורות שהגיעו מהענן תוך-כדי השליחה מוכרות גם הן
      const mine = new Set(rowsOf(sent.hist).map(histKey));
      const seen = rowsOf(map.get(k)?.base.hist).filter((h) => !mine.has(histKey(h)));
      map.set(k, { base: seen.length ? { ...sent, hist: [...rowsOf(sent.hist), ...seen] } : sent });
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
/** אותו כסף: תאריך, סכום ומטבע (מטבע חסר = ₪). */
const histMoney = (h: unknown): string => { const r = isObj(h) ? h : {}; return [r.d, r.a, r.c || '₪'].join('|'); };
const hasTxn = (h: unknown): boolean => isObj(h) && !!String(h.txn ?? '').trim();

/** חיובים בכרטיס: גרסת-הענן, **בתוספת** שורות חדשות באמת שנוספו כאן וטרם אושרו. שום דבר אחר
 *  לא משתנה ביחס ל«הענן מנצח»:
 *  - שורה שהענן כבר הכיר (`base`) ואינה בו עכשיו — הוסרה במקום אחר ⇒ לא קמה לתחייה.
 *  - שורה ישנה שרק קיבלה כאן מספר-עסקה (ייבוא-חוזר / מיזוג כרטיסים) אינה חדשה: הזהות שלה השתנתה,
 *    הכסף לא. היא "נבלעת" בשורה המקורית, אחרת התרומה נספרת פעמיים. */
function keepNewHist(base: unknown, local: unknown, cloud: unknown): unknown {
  const [b, l, c] = [rowsOf(base), rowsOf(local), rowsOf(cloud)];
  const inBase = new Set(b.map(histKey));
  const known = new Set([...inBase, ...c.map(histKey)]);
  const here = new Set(l.map(histKey));
  const originals = [...b, ...c.filter((h) => !inBase.has(histKey(h)))].filter((h) => !here.has(histKey(h)));
  const added = l.filter((h) => {
    if (known.has(histKey(h))) return false;
    const i = originals.findIndex((o) => histMoney(o) === histMoney(h) && !(hasTxn(o) && hasTxn(h)));
    if (i < 0) return true;
    originals.splice(i, 1); // כל שורה מקורית בולעת אחת
    return false;
  });
  return added.length ? [...c, ...added] : cloud;
}

/** גרסת-ענן של רשומה שיש לה עריכה מקומית שטרם אושרה ⇒ ממוזגת; אחרת ⇒ אותה הפניה. */
export function keepPendingEdits(col: string, local: Rec, cloud: Rec): Rec {
  ensure();
  const p = map.get(keyOf(col, String(cloud.id)));
  if (!p) return cloud;
  const bases = p.sent ? [p.base, p.sent] : [p.base];
  const merged = merge3(bases, local, cloud) as Rec;
  // בסיס-החיובים מתקדם עם הענן: שורה שהגיעה משם ואחר-כך הוסרה שם לא תיראה כאילו נוספה כאן
  const knownHist = p.base.hist;
  if (MONEY[col]?.includes('hist') && !sameValue(knownHist, cloud.hist)) {
    p.base = { ...p.base, hist: cloud.hist };
    save();
  }
  if (merged === cloud) return cloud;
  const out: Rec = { ...merged };
  for (const f of MONEY[col] ?? []) {
    const v = f === 'hist' ? keepNewHist(knownHist, local.hist, cloud.hist) : cloud[f];
    if (v === undefined) delete out[f];
    else out[f] = v;
  }
  return out;
}
