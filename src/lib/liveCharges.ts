/**
 * 💳 חיובי-אשראי ⇄ כרטיס-התורם (מאור, 28.12.2026 — «כל אחד שתורם ומעבירים לו את האשראי
 * לא רואים את זה אצלו»). **טהור** (בלי firebase/DOM/store).
 *
 * התקלה: החיבור-החי רשם את החיוב בכרטיס וסימן אותו מיד "טופל" בענן — עוד לפני שהסנכרון
 * סיים להתחבר. גרסת-הענן של הכרטיס (בלי החיוב) דרסה אותו, והחיוב כבר לא ברשימת-הממתינים
 * ⇒ נעלם בלי זכר. עכשיו: מחברים רק כשמסונכרנים, ומסמנים "טופל" רק חיוב שכבר נמצא בכרטיס.
 */
import type { Db, Supporter } from '../types/domain';
import { autoMatchCharges, chargeDate, chargeDedupKey, chargeMatchesCard, histDedupKey, type SyncCharge } from './nedarimSync';

const DAY = 86_400_000;
const dayNum = (iso: string): number => Math.round(new Date(iso.slice(0, 10) + 'T12:00:00').getTime() / DAY);

/** חלון-הימים של החיבור-החי כשהערימה גדולה. */
export const LIVE_DAYS = 45;

/** מה נכנס לסבב-חיבור אחד: עד `max` ⇒ הכול. מעל — קודם **הכול הושהה**, וכך ערימה ישנה שלא
 *  שויכה חסמה גם את התרומות של היום; עכשיו נכנסים רק החדשים (45 יום, החדש קודם), עד `max`. */
export function pickLiveCharges<T extends SyncCharge>(rows: T[], todayIso: string, max: number): T[] {
  if (rows.length <= max) return rows;
  const from = dayNum(todayIso) - LIVE_DAYS;
  return rows
    .map((r) => ({ r, d: chargeDate(r) }))
    .filter((x) => x.d && dayNum(x.d) >= from)
    .sort((a, b) => b.d.localeCompare(a.d))
    .slice(0, max)
    .map((x) => x.r);
}

/** החיובים שכבר רשומים בכרטיס כלשהו (לפי מספר-עסקה/אסמכתא). */
export function chargesOnCards<T extends SyncCharge>(supporters: Supporter[], charges: T[]): T[] {
  const wanted = new Set(charges.map(chargeDedupKey).filter(Boolean));
  if (!wanted.size) return [];
  const found = new Set<string>();
  for (const s of supporters) for (const h of s.hist ?? []) { const k = histDedupKey(h); if (wanted.has(k)) found.add(k); }
  return charges.filter((c) => found.has(chargeDedupKey(c)));
}

/** חיובים ממתינים ששייכים כנראה לכרטיס הזה — להצגה בכרטיס עצמו, עם שיוך בלחיצה. */
export function pendingForCard<T extends SyncCharge>(sp: Supporter, rows: T[], limit = 5): { charge: T; byName: boolean }[] {
  const mine = new Set((sp.hist ?? []).map(histDedupKey).filter(Boolean));
  const out: { charge: T; byName: boolean }[] = [];
  for (const charge of rows) {
    if (!charge.amount || mine.has(chargeDedupKey(charge))) continue;
    const how = chargeMatchesCard(charge, sp);
    if (how) out.push({ charge, byName: how === 'name' });
  }
  return out.sort((a, b) => chargeDate(b.charge).localeCompare(chargeDate(a.charge))).slice(0, limit);
}

export interface LostCharges<T extends SyncCharge> {
  /** חיובים שסומנו "טופל", לא רשומים בשום כרטיס, ויש להם כרטיס ודאי (טלפון/ת"ז/מייל/מזהה). */
  items: { supId: string; name: string; charge: T }[];
  /** כנראה נרשמו ידנית כתרומה (אותו סכום, עד 7 ימים) — לא מוחזרים, כדי שלא ייספרו פעמיים. */
  manual: number;
  /** בלי כרטיס ודאי — לא נוגעים. */
  noCard: number;
}

/** 🔎 איתור חיובים שנעלמו מהכרטיסים: מסומנים "טופל" בענן אבל אינם רשומים בשום מקום. */
export function findLostCharges<T extends SyncCharge>(handled: T[], db: Pick<Db, 'supporters' | 'enrollments'>): LostCharges<T> {
  const on = new Set(chargesOnCards(db.supporters, handled));
  // תשלום-חוג שנותב למשפחה נושא את האסמכתא בתוך אמצעי-התשלום («אשראי · נדרים · <אסמכתא>»)
  const paidRefs = new Set<string>();
  for (const en of db.enrollments) for (const p of en.payments ?? []) {
    const parts = String(p.method ?? '').split(' · ');
    if (parts.length > 2) paidRefs.add(parts[parts.length - 1].trim());
  }
  const open = handled.filter((c) => !!c.amount && !!chargeDedupKey(c) && !on.has(c) && !paidRefs.has((c.reference || '').trim()));
  const matched = autoMatchCharges(open, db.supporters) as { supId: string; charge: T }[];
  const byId = new Map(db.supporters.map((s) => [s.id, s]));
  const used = new Set<object>();
  const items: LostCharges<T>['items'] = [];
  let manual = 0;
  // ישן קודם — כך הוראת-הקבע בכרטיס מתעדכנת בסוף לפי החיוב האחרון
  matched.sort((a, b) => chargeDate(a.charge).localeCompare(chargeDate(b.charge)));
  for (const { supId, charge } of matched) {
    const sp = byId.get(supId)!;
    const d = chargeDate(charge);
    const twin = (sp.donations ?? []).find((x) =>
      !used.has(x) && x.amount === charge.amount && (x.cur === '$') === (charge.currency === '$' || charge.currency === '2')
      && !!d && !!x.date && Math.abs(dayNum(x.date) - dayNum(d)) <= 7);
    if (twin) { used.add(twin); manual++; continue; }
    items.push({ supId, name: sp.name, charge });
  }
  return { items, manual, noCard: open.length - matched.length };
}
