/**
 * 💳 חיובי-אשראי ⇄ כרטיס-התורם (מאור, 28.12.2026 — «כל אחד שתורם ומעבירים לו את האשראי
 * לא רואים את זה אצלו»). **טהור** (בלי firebase/DOM/store).
 *
 * התקלה: החיבור-החי רשם את החיוב בכרטיס וסימן אותו מיד "טופל" בענן — עוד לפני שהסנכרון
 * סיים להתחבר. גרסת-הענן של הכרטיס (בלי החיוב) דרסה אותו, והחיוב כבר לא ברשימת-הממתינים
 * ⇒ נעלם בלי זכר. עכשיו: מחברים רק כשמסונכרנים, ומסמנים "טופל" רק חיוב שכבר נמצא בכרטיס.
 */
import type { Db, Supporter } from '../types/domain';
import { autoMatchCharges, chargeDate, chargeDedupKey, chargeMatchesCard, curOf, histDedupKey, type SyncCharge } from './nedarimSync';

const DAY = 86_400_000;
const dayNum = (iso: string): number => Math.round(new Date(iso.slice(0, 10) + 'T12:00:00').getTime() / DAY);

/** חלון-הימים של החיבור-החי כשהערימה גדולה. */
export const LIVE_DAYS = 45;

/** כמה חיובים מחוברים בסבב אחד כשהערימה גדולה (כל סבב = כתיבה לענן; תקרית 19.8). */
export const LIVE_ROUND = 50;
/** אותו סכום בתוך כך-וכך ימים ⇒ כנראה אותה תרומה שהמשרד כבר רשם ביד. */
const TWIN_DAYS = 7;

const near = (a: string, b: string): boolean => !!a && !!b && Math.abs(dayNum(a) - dayNum(b)) <= TWIN_DAYS;
const isUsd = (c?: string): boolean => c === '$' || c === '2';
const str = (v: unknown): string => String(v ?? '').trim();

/** התרומה כבר רשומה בכרטיס בלי מספר-עסקה זהה: תרומה ידנית / שורת-ייבוא בלי מספר באותו סכום
 *  (עד 7 ימים), או שורה שבה אותו מספר יושב באסמכתא במקום בעסקה. `used` — כל רישום מכסה חיוב אחד. */
export function recordedTwin(sp: Supporter, charge: SyncCharge, used?: Set<object>): object | null {
  const d = chargeDate(charge);
  const usd = curOf(charge) === '$';
  const ids = [str(charge.txnId), str(charge.reference)].filter(Boolean);
  const free = (x: object) => !used?.has(x);
  for (const h of sp.hist ?? []) {
    if (!free(h) || h.a !== charge.amount || isUsd(h.c) !== usd) continue;
    const mine = [str(h.txn), str(h.ref)].filter(Boolean);
    if (mine.length ? mine.some((x) => ids.includes(x)) : near(h.d, d)) return h;
  }
  return (sp.donations ?? []).find((x) => free(x) && x.amount === charge.amount && isUsd(x.cur) === usd && near(x.date, d)) ?? null;
}

/** שיוך-אצווה בלחיצה: מה שכנראה כבר רשום בכרטיס לא מחובר יחד עם השאר — רק אחד-אחד, במכוון. */
export function withoutTwins<T extends { supId: string; charge: SyncCharge }>(items: T[], supporters: Supporter[]): T[] {
  const byId = new Map(supporters.map((s) => [s.id, s]));
  const used = new Set<object>();
  return items.filter(({ supId, charge }) => {
    const sp = byId.get(supId);
    // אותה עסקה בדיוק כבר בכרטיס ⇒ הדדופ מדלג עליה והיא רק מסומנת טופל
    if (!sp || (sp.hist ?? []).some((h) => !!chargeDedupKey(charge) && histDedupKey(h) === chargeDedupKey(charge))) return true;
    const twin = recordedTwin(sp, charge, used);
    if (twin) used.add(twin);
    return !twin;
  });
}

/** מה נכנס לסבב-חיבור אחד. מעל `max` ממתינים — קודם **הכול הושהה**, וכך ערימה ישנה שלא שויכה
 *  חסמה גם את התרומות של היום; עכשיו נכנסים החדשים (45 יום, החדש קודם), במנות קטנות.
 *  חיוב שהמשרד כנראה כבר רשם ביד לא מחובר לבד — הוא מחכה בכרטיס לאישור (לא נספר פעמיים). */
export function pickLiveCharges<T extends SyncCharge>(rows: T[], supporters: Supporter[], todayIso: string, max: number): { attach: T[]; rest: T[] } {
  let recent = rows;
  if (rows.length > max) {
    const from = dayNum(todayIso) - LIVE_DAYS;
    recent = rows
      .map((r) => ({ r, d: chargeDate(r) }))
      .filter((x) => x.d && dayNum(x.d) >= from)
      .sort((a, b) => b.d.localeCompare(a.d))
      .map((x) => x.r);
  }
  const byId = new Map(supporters.map((s) => [s.id, s]));
  const cardOf = new Map(autoMatchCharges(recent, supporters).map((m) => [m.charge, byId.get(m.supId)!]));
  const used = new Set<object>();
  const attach: T[] = [];
  const rest: T[] = [];
  for (const r of recent) {
    const sp = cardOf.get(r);
    if (r.amount === 0) { attach.push(r); continue; } // ביטול — אין כסף, רק יורד מהרשימה
    if (!sp) { rest.push(r); continue; }
    const twin = recordedTwin(sp, r, used);
    if (twin) used.add(twin);
    else attach.push(r);
  }
  // שיוך לחיובים-מתוכננים מנפיק מסמכים ⇒ נשאר מושהה בערימה גדולה, כמו קודם
  return rows.length > max ? { attach: attach.slice(0, LIVE_ROUND), rest: [] } : { attach, rest };
}

/** החיובים שכבר רשומים בכרטיס כלשהו — לפי מספר-עסקה; כשיש רק אסמכתא (לא ייחודית, למשל
 *  בהוראת-קבע) — גם אותו סכום בערך באותם ימים. */
export function chargesOnCards<T extends SyncCharge>(supporters: Supporter[], charges: T[]): T[] {
  const wanted = new Set(charges.map(chargeDedupKey).filter(Boolean));
  if (!wanted.size) return [];
  const found = new Map<string, { a: number; d: string }[]>();
  for (const s of supporters) for (const h of s.hist ?? []) { const k = histDedupKey(h); if (wanted.has(k)) found.set(k, [...(found.get(k) ?? []), h]); }
  return charges.filter((c) => {
    const k = chargeDedupKey(c);
    const rows = found.get(k);
    return !!rows && (k.startsWith('txn:') || rows.some((h) => h.a === c.amount && (!h.d || near(h.d, chargeDate(c)))));
  });
}

/** חיובים ממתינים ששייכים כנראה לכרטיס הזה — להצגה בכרטיס עצמו, עם שיוך בלחיצה.
 *  בלי מספר-עסקה/אסמכתא אין איך לדעת שכבר נרשם ⇒ לא כאן, רק במסך הידני. */
export function pendingForCard<T extends SyncCharge>(sp: Supporter, rows: T[], limit = 5): { charge: T; byName: boolean; maybe: boolean }[] {
  const mine = new Set((sp.hist ?? []).map(histDedupKey).filter(Boolean));
  const out: { charge: T; byName: boolean; maybe: boolean }[] = [];
  for (const charge of rows) {
    const key = chargeDedupKey(charge);
    if (!charge.amount || !key || mine.has(key)) continue;
    const how = chargeMatchesCard(charge, sp);
    if (how) out.push({ charge, byName: how === 'name', maybe: !!recordedTwin(sp, charge) });
  }
  return out.sort((a, b) => chargeDate(b.charge).localeCompare(chargeDate(a.charge))).slice(0, limit);
}

export interface LostCharges<T extends SyncCharge> {
  /** חיובים שסומנו "טופל", לא רשומים בשום כרטיס, ויש להם כרטיס ודאי (טלפון/ת"ז/מייל/מזהה).
   *  `maybe` — יש תשלום-חוג/חנות באותו סכום ובאותם ימים, אז ייתכן שכבר נרשם שם. */
  items: { supId: string; name: string; charge: T; maybe: boolean }[];
  /** כנראה כבר רשומים בכרטיס (או זיכוי שהחיוב שלו לא בכרטיס) — לא מוצעים, כדי שלא ייספרו פעמיים. */
  manual: number;
  /** בלי כרטיס ודאי — לא נוגעים. */
  noCard: number;
}

type LostDb = Pick<Db, 'supporters' | 'enrollments'> & Partial<Pick<Db, 'shopAssignments'>>;

/** 🔎 איתור חיובים שנעלמו מהכרטיסים: מסומנים "טופל" בענן אבל אינם רשומים בשום מקום. */
export function findLostCharges<T extends SyncCharge>(handled: T[], db: LostDb): LostCharges<T> {
  const on = new Set(chargesOnCards(db.supporters, handled));
  // תשלום-חוג שנותב למשפחה נושא את האסמכתא בתוך אמצעי-התשלום («אשראי · נדרים · <אסמכתא>»)
  const paidRefs = new Set<string>();
  const paid = new Map<number, string[]>(); // סכום ⇒ תאריכי תשלומי חוגים/חנות
  const addPaid = (amount: number, date: string) => { if (amount && date) paid.set(amount, [...(paid.get(amount) ?? []), date]); };
  for (const en of db.enrollments) for (const p of en.payments ?? []) {
    const parts = String(p.method ?? '').split(' · ');
    if (parts.length > 2) paidRefs.add(parts[parts.length - 1].trim());
    addPaid(p.amount, p.date);
  }
  for (const as of db.shopAssignments ?? []) for (const r of as.redemptions ?? []) if (!r.voidedAt) addPaid(r.paid, r.date);
  const open = handled.filter((c) => !!c.amount && !!chargeDedupKey(c) && !on.has(c) && !paidRefs.has(str(c.reference)));
  const matched = autoMatchCharges(open, db.supporters) as { supId: string; charge: T }[];
  const byId = new Map(db.supporters.map((s) => [s.id, s]));
  const used = new Set<object>();
  const items: LostCharges<T>['items'] = [];
  let manual = 0;
  // ישן קודם — כך הוראת-הקבע בכרטיס מתעדכנת בסוף לפי החיוב האחרון
  matched.sort((a, b) => chargeDate(a.charge).localeCompare(chargeDate(b.charge)));
  for (const { supId, charge } of matched) {
    const sp = byId.get(supId)!;
    const twin = recordedTwin(sp, charge, used);
    if (twin) { used.add(twin); manual++; continue; }
    // זיכוי בלי החיוב שלו בכרטיס היה מוריד מהסכום תרומה שלא נספרה
    if (charge.amount < 0 && !(sp.hist ?? []).some((h) => h.a === -charge.amount)) { manual++; continue; }
    const d = chargeDate(charge);
    items.push({ supId, name: sp.name, charge, maybe: (paid.get(charge.amount) ?? []).some((x) => near(x, d)) });
  }
  return { items, manual, noCard: open.length - matched.length };
}
