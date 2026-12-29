/**
 * 🧬 ריפוי מזהים כפולים (13.12.2026, בקשת-בעלים דרך מירי ממאור החסד):
 *  «הערה שכותבים בכרטיסייה של אדם אחד מופיעה אצל כולם» · «שם או כמות בכרטיס-משפחה נכתבים זהים לכל בני
 *  המשפחה» · «אי אפשר לרשום ביום אחד יותר משם אחד (הסרת עין הרע)».
 *
 * כל הפעולות (עריכת-שם/כמות/הערה, סימון) מאתרות פריט לפי `id` — ופריטים שחולקים מזהה נערכים **יחד**; גם
 * React מרנדר לפי `key={id}`, ולכן פריט חדש עם מזהה קיים "לא נראה". השורשים: נתונים שעברו מהקובץ הישן,
 * ומונה-מזהים (seq) שנשאר נמוך במכשיר כשמסמך-ה-meta לא נטען — nextId חזר על מזהים שהמכשיר כבר הנפיק.
 *
 * הריפוי **דטרמיניסטי** (אותו קלט ⇒ אותם מזהים בכל מכשיר): המופע הראשון שומר את המזהה, כל מופע נוסף (או
 * ריק) מקבל `${id}~${index}`. כך הטעינה (migrate) והעדכון-החי מהענן (sanitizeIncoming) מגיעים לאותה תוצאה,
 * והמזהה המתוקן נשמר בענן בכתיבה הבאה של המסמך. בלי כפילויות ⇒ אותה הפניה (ביט-זהה, בלי לולאת-הד). טהור.
 */

/** מזהים ייחודיים ברשימה. מחזיר את אותה הפניה כשאין מה לתקן. */
export function dedupeIds<T extends { id?: unknown }>(list: T[], prefix: string): T[] {
  if (!Array.isArray(list) || list.length === 0) return list;
  const seen = new Set<string>();
  let dirty = false;
  for (const it of list) {
    const id = typeof it?.id === 'string' ? it.id : '';
    if (!id || seen.has(id)) { dirty = true; break; }
    seen.add(id);
  }
  if (!dirty) return list;
  const all = new Set(list.map((it) => (typeof it?.id === 'string' ? it.id : '')).filter(Boolean));
  const used = new Set<string>();
  return list.map((it, j) => {
    const id = typeof it?.id === 'string' ? it.id : '';
    if (id && !used.has(id)) { used.add(id); return it; }
    let fresh = (id || prefix) + '~' + j;
    while (used.has(fresh) || all.has(fresh)) fresh += '~';
    used.add(fresh);
    return { ...it, id: fresh };
  });
}

type WithLists = { ayin?: { names?: Array<{ id?: unknown }> } | null; prayerNames?: Array<{ id?: unknown }> };

/** תומכ/ת: שמות-לטיפול (ayin.names) ושמות-לתפילה (prayerNames). אותה הפניה כשאין מה לתקן. */
export function healSupporterIds<T extends WithLists>(sp: T): T {
  const names = sp.ayin && Array.isArray(sp.ayin.names) ? dedupeIds(sp.ayin.names, 'an') : undefined;
  const prayer = Array.isArray(sp.prayerNames) ? dedupeIds(sp.prayerNames, 'pr') : undefined;
  const namesChanged = names !== undefined && names !== sp.ayin!.names;
  const prayerChanged = prayer !== undefined && prayer !== sp.prayerNames;
  if (!namesChanged && !prayerChanged) return sp;
  return {
    ...sp,
    ...(namesChanged ? { ayin: { ...sp.ayin!, names } } : {}),
    ...(prayerChanged ? { prayerNames: prayer } : {}),
  };
}

/** משפחה: בני-המשפחה (members). אותה הפניה כשאין מה לתקן. */
export function healFamilyIds<T extends { members?: Array<{ id?: unknown }> }>(f: T): T {
  if (!Array.isArray(f.members)) return f;
  const members = dedupeIds(f.members, 'm');
  return members === f.members ? f : { ...f, members };
}

/**
 * 🧬 (לילה 16.12.2026) אותה מחלה, שלוש רשימות-פנימיות שנשארו בלי ריפוי: **חיובים-מתוכננים** (`plannedCharges`
 * בתומך/שיבוץ/שיוך-חנות), **מסמכי-משפחה** (`docs`) ו**רכיבי-מוצר** (`components`). בחיובים זה כסף: `chargePlanned`
 * מאתר לפי id ⇒ חיוב אחד (קבלה אחת) סימן את **שני** התאומים כ"חויב", וביטול ביטל את שניהם — הבטחת-תשלום נעלמת
 * בשקט. הראשון שומר את המזהה (כל הפניה קיימת — componentId במימוש/בפלן — ממשיכה להצביע עליו); אין כפילות ⇒
 * אותה הפניה (ביט-זהה).
 */
const NESTED_LISTS: Record<string, ReadonlyArray<readonly [field: string, prefix: string]>> = {
  supporters: [['plannedCharges', 'pc']],
  enrollments: [['plannedCharges', 'pc']],
  shopAssignments: [['plannedCharges', 'pc']],
  families: [['docs', 'd']],
  shopProducts: [['components', 'shpc']],
};
/** האוספים שיש להם רשימה-פנימית מרופאת ב-healNestedIds (ל-migrate). */
export const NESTED_HEAL_COLLECTIONS = Object.keys(NESTED_LISTS);

export function healNestedIds<T extends object>(col: string, item: T): T {
  let out = item;
  for (const [field, prefix] of NESTED_LISTS[col] ?? []) {
    const list = (out as Record<string, unknown>)[field];
    if (!Array.isArray(list)) continue;
    const healed = dedupeIds(list as Array<{ id?: unknown }>, prefix);
    if (healed !== list) out = { ...out, [field]: healed };
  }
  return out;
}

/**
 * רצפת-המונה מהמזהים שהמכשיר הזה כבר הנפיק (`prefix + seq + tag`): nextId חייב להתחיל מעליה, אחרת הוא חוזר
 * על מזהה קיים. (הסריקה הישנה במיגרציה מכירה רק מזהים שמסתיימים בספרה — מזהים עם תג-מכשיר לא נספרו.)
 * תג ריק (בלי localStorage) ⇒ 0 — אין מה לסרוק בבטחה.
 */
export function ownSeqFloor(ids: Iterable<unknown>, tag: string): number {
  if (!tag) return 0;
  let max = -1;
  for (const id of ids) {
    if (typeof id !== 'string' || !id.endsWith(tag)) continue;
    const m = /^[A-Za-z_]+(\d+)$/.exec(id.slice(0, id.length - tag.length));
    if (m && +m[1] > max) max = +m[1];
  }
  return max + 1;
}

/** כל המזהים שנוצרים ב-nextId ונשמרים ב-DB (ישויות + פריטים פנימיים) — לרצפת-המונה. */
export function* allNestedIds(db: { [k: string]: unknown }): Generator<unknown> {
  for (const v of Object.values(db)) {
    if (!Array.isArray(v)) continue;
    for (const x of v as Array<Record<string, unknown>>) {
      if (!x || typeof x !== 'object') continue;
      yield x.id;
      if (Array.isArray(x.members)) for (const m of x.members as Array<{ id?: unknown }>) yield m?.id;
      if (Array.isArray(x.prayerNames)) for (const p of x.prayerNames as Array<{ id?: unknown }>) yield p?.id;
      const ayin = x.ayin as { names?: Array<{ id?: unknown }> } | undefined;
      if (ayin && Array.isArray(ayin.names)) for (const n of ayin.names) yield n?.id;
      // 🧬 (לילה 16.12): גם אלה מונפקים ב-nextId ולא נספרו ברצפה — חיובים-מתוכננים (pc) ומזהה-קבוצת-הפריסה שלהם
      // (pcg, נשמר ב-installmentOf), מסמכי-משפחה (d) ורכיבי-מוצר (shpc).
      if (Array.isArray(x.plannedCharges)) for (const p of x.plannedCharges as Array<{ id?: unknown; installmentOf?: unknown }>) { yield p?.id; yield p?.installmentOf; }
      if (Array.isArray(x.docs)) for (const d of x.docs as Array<{ id?: unknown }>) yield d?.id;
      if (Array.isArray(x.components)) for (const c of x.components as Array<{ id?: unknown }>) yield c?.id;
    }
  }
}
