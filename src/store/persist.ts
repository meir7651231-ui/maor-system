/**
 * שכבת ההתמדה — חגורה + שלייקס:
 * 1. localStorage — כתיבה מיידית (debounced 500ms) של כל שינוי.
 * 2. IndexedDB — עותק שני + טבעת גיבויים יומיים (30 אחרונים).
 * 3. ייצוא/ייבוא JSON ידני + גיבוי אוטומטי בסוף יום (הורדת קובץ).
 *
 * אין שרת. הנתונים חיים אצל הלקוח — ולכן כל שכבה כאן קריטית.
 */
import { deviceTag } from '../lib/ids';
import { allNestedIds, dedupeIds, healFamilyIds, healNestedIds, healSupporterIds, NESTED_HEAL_COLLECTIONS, ownSeqFloor } from '../lib/dupIds';
import { openDB, type IDBPDatabase } from 'idb';
import { isoLocal } from '../lib/date-util';
import { diffDb, ENTITY_COLLECTIONS, type DbDiff } from '../lib/cloud-diff';
import { supporterAggregates } from '../lib/supporterAgg';
import { sanitizePhotos } from '../lib/photoGallery';
import { AYIN_STAGES } from '../lib/ayin';
import {
  DB_VERSION,
  emptyAyin,
  emptyDb,
  type CredLogEntry,
  type Db,
  type FamilyCred,
  type FamilyDoc,
  type Supporter,
} from '../types/domain';
import {
  isEncrypted,
  openDek,
  decryptDb,
  reencryptDb,
  encryptDb,
  rewrapPassword,
  genRecoveryKey,
  type EncEnvelope,
} from '../lib/crypto';

/**
 * מצב ההצפנה מוחזק בזיכרון בלבד: ה-DEK (מפתח הנתונים) והמעטפת הנוכחית.
 * נקבע רק לאחר פענוח מוצלח (unlock/enable). saveDb משתמש בהם כדי לכתוב מוצפן.
 * לעולם לא נשמר לדיסק — סגירת הדפדפן מוחקת אותו, ואז צריך שוב סיסמה.
 */
let dek: CryptoKey | null = null;
let envelope: EncEnvelope | null = null;
// שכבת הגיבוי (IndexedDB) נכשלה בשמירה האחרונה בעוד localStorage הצליח.
let idbBackupMissing = false;

/**
 * ⚡ משטר-מכסה (12.10.2026) — המדידה אצל הלקוח האמיתי (16,000 תורמים · 34MB JSON): localStorage
 * (מכסה ~5M תווים) זרק QuotaExceeded **בכל** שמירה, אחרי ש-JSON.stringify של כל המסמך שרף
 * 50–800ms (×4 האטת-CPU) — ואז IndexedDB שמר בפועל. מרגע שלמדנו שהמסמך לא נכנס ל-LS (הזריקה
 * הראשונה) מדלגים על ה-stringify+setItem לצמיתות (עד רענון — טעינה מחדש לומדת שוב).
 * ⚠️ ביקורת (12.10): **אין סף-מקדים** — הסף 4,000,000 תווים שהיה כאן נטש את LS ‏1.24M תווים
 * מתחת למכסה האמיתית של Chromium (5,242,675 תווים למפתח, נמדד בדפדפן), ומסמך של 8–10MB
 * שנכנס היה מאבד את עותק-ה-LS ואת שער-ה-storage (#3). הדפדפן מכריע — אנחנו רק לומדים מהזריקה.
 * ה-stringify הראשון נעשה ממילא (json נבנה כש-!lsDropped) ⇒ הסף חסך רק את ניסיון-ה-setItem
 * היחיד בסשן. במשטר-IDB-בלבד אין אירועי storage ⇒ שער ריבוי-הטאבים (#3) אינו פעיל — בדיוק
 * כמו היום (setItem שנכשל מעולם לא פרסם אירוע).
 */
let lsDropped = false;
/** הודעה חד-פעמית למשתמש (נצרכת ע"י ה-store דרך takeLsDroppedNotice — persist נקי מ-store). */
let lsDroppedNotice = false;
/**
 * ⚡ (12.10) המסמך המאוחסן הוא מעטפת מוצפנת — דגל-בזיכרון לסירוב הזול של טאב-גלוי (בלי idb.get של
 * כל המסמך, 34MB structured-clone, לפני **כל** put רק כדי לבדוק isEncrypted). נלמד ב-loadDb,
 * מתעדכן בכל כתיבה מוצלחת ל-IDB (saveDb/writeEnvelope/stopEncryption). ב-LS קריא הגשש-התחילי
 * עדיין גובר. השוואת-מעטפות בין טאבים נעשית מול **כותרת-המעטפת** ב-IDB (ENC_HEADER_KEY) — ראה
 * readStoredEnvelope.
 */
let storedIsEnvelope = false;
/** מעטפת-עד (sentinel) למקרה שהדגל דלוק ואין מעטפת בזיכרון — רק truthiness נבדקת (טאב גלוי ⇒ סירוב). */
const ENVELOPE_UNSEEN: EncEnvelope = { $enc: 2, iter: 0, saltPass: '', saltRec: '', wrapPass: '', wrapRec: '', data: '' };

function dropLs(err?: unknown): void {
  lsDropped = true;
  // ההודעה — רק כשזה באמת "המסמך גדול" (שגיאת-מכסה מפורשת); חסימת-LS אחרת (מצב פרטי) שקטה כמו היום
  const e = err as { name?: string; code?: number } | undefined;
  if (e && (/quota/i.test(e.name ?? '') || e.code === 22 || e.code === 1014)) lsDroppedNotice = true;
}

/** כתיבת המסמך ל-localStorage לפי משטר-המכסה. false = לא נכתב (נזנח/נכשל). */
function lsWrite(payload: string): boolean {
  if (lsDropped) return false;
  try {
    localStorage.setItem(LS_KEY, payload);
    lsHasDoc = true;
    return true;
  } catch (e) {
    dropLs(e); /* מכסה מלאה / מצב פרטי */
    return false;
  }
}

/** האם המסמך נשמר במשטר-IDB-בלבד (localStorage נזנח בסשן זה). */
export function isLsDropped(): boolean {
  return lsDropped;
}

/**
 * צריכת ההודעה החד-פעמית "הנתונים גדולים — IDB בלבד": true פעם אחת **למכשיר/ארגון** (נרשם
 * ב-localStorage — מפתח זעיר שנכנס גם כשהמסמך לא), כדי לא להטריד בכל פתיחה.
 * ⚠️ ביקורת (12.10): ההצגה נדחית ל-idle (עד 5s) — החותמת "הוצג" נרשמת רק ב-markLsDroppedNoticed,
 * מתוך ה-callback שמציג בפועל; טאב שנסגר בחלון-הדחייה לא "שורף" את ההודעה למכשיר.
 */
export function takeLsDroppedNotice(): boolean {
  if (!lsDroppedNotice) return false;
  lsDroppedNotice = false;
  try {
    if (localStorage.getItem(nsLsKey('maor_lsdrop_noticed'))) return false;
  } catch {
    /* חסום — נציג פעם-בסשן */
  }
  return true;
}

/** חותמת "ההודעה הוצגה" — נקראת ברגע ההצגה. false = כבר הוצגה במכשיר (מאז ה-take). */
export function markLsDroppedNoticed(): boolean {
  const k = nsLsKey('maor_lsdrop_noticed');
  try {
    if (localStorage.getItem(k)) return false;
    localStorage.setItem(k, '1');
  } catch {
    /* חסום — נציג פעם-בסשן */
  }
  return true;
}

/**
 * ⚠️ ביקורת (12.10): migrate ריפא (מספור-קבלות כפול, מצברי-תורם, מונים, גרסה) — ועד היום הריפוי
 * הגיע לדיסק רק כתופעת-לוואי של runDecay (setDb בלי-תנאי בטעינה). מאז ש-runDecay כותב רק כשיש
 * דעיכה, טעינה-נקייה לא מתזמנת שמירה — אבל מסמך **שרופא** חייב להישמר (מספר-קבלה שהוצג לתורם
 * חייב להיות עמיד, לא לחכות לעריכה הראשונה). loadDb/decryptAndLoad מאפסים; migrate מדליק;
 * ה-store צורך (takeMigrateHealed) ומתזמן שמירה אחת. מסמך נקי ⇒ false ⇒ אפס שמירה (הרווח נשמר).
 */
let migrateHealed = false;
export function takeMigrateHealed(): boolean {
  const h = migrateHealed;
  migrateHealed = false;
  return h;
}

/** האם השמירה הנוכחית מוצפנת (יש DEK בזיכרון). */
export function isCryptoActive(): boolean {
  return !!dek && !!envelope;
}
/** ניקוי מצב ההצפנה מהזיכרון (נעילה/התנתקות). */
export function clearCrypto(): void {
  dek = null;
  envelope = null;
  // ⚡ (12.10) דגל-המעטפת-המאוחסנת נלמד מחדש ב-loadDb הבא (הבדיקות מדמות כך "טאב חדש")
  storedIsEnvelope = false;
}

let LS_KEY = 'maor_db';
let LS_CORRUPT_KEY = 'maor_db_corrupt';
let IDB_NAME = 'maor';
const IDB_STORE = 'db';
const IDB_SNAPSHOTS = 'snapshots';
const SNAPSHOT_KEEP = 30;

/**
 * מרחב-שמות לפי ארגון: כמה לקוחות על אותו host (?org=<slug>) לא חולקים נתונים.
 * חובה לקרוא לפני loadDb (init עושה זאת). slug 'default' שומר על המפתחות הישנים.
 */
export function setPersistNamespace(slug: string): void {
  if (!slug || slug === 'default') {
    // חזרה לתחום-השורש: איפוס למפתחות הבסיס (ביט-זהה להיום ללקוח default —
    // ה-init קורא פעם אחת; הכיוון החשוב לתיקון: מעבר-חזרה מ-slug ל-default).
    nsSlug = '';
    LS_KEY = 'maor_db';
    LS_CORRUPT_KEY = 'maor_db_corrupt';
    IDB_NAME = 'maor';
    idb = null;
    lsDropped = lsDroppedNotice = storedIsEnvelope = false; // ⚡ (12.10) משטר-המכסה ודגל-המעטפת הם פר-מפתח
    storedBase = lastJournaled = null;
    lsHasDoc = false;
    return;
  }
  nsSlug = slug;
  LS_KEY = `maor_db:${slug}`;
  LS_CORRUPT_KEY = `maor_db_corrupt:${slug}`;
  IDB_NAME = `maor:${slug}`;
  idb = null; // חיבור קודם (אם נפתח) מצביע ל-DB הלא נכון
  lsDropped = lsDroppedNotice = storedIsEnvelope = false; // ⚡ (12.10) משטר-המכסה ודגל-המעטפת הם פר-מפתח
  storedBase = lastJournaled = null;
  lsHasDoc = false;
}

let nsSlug = '';

/**
 * 🗑 ניקוי-מגירה מקומי לארגון שנמחק (5.8 — מצבת platformOrgs.deleted): מוחק
 * **רק** את מפתחות-ה-namespace של ה-slug (localStorage/sessionStorage המסתיימים
 * ב-`:slug` + מסד-ה-IndexedDB `maor:slug`). לעולם לא רץ על 'default' (השורש —
 * הלקוח הקיים) — הגנה קשיחה, גם אם ייקרא בטעות. סוגר חיבור-IDB פתוח קודם
 * (deleteDatabase נחסם על חיבור חי).
 */
export async function wipeLocalOrgData(slug: string): Promise<void> {
  if (!slug || slug === 'default') return;
  const suffix = ':' + slug;
  try {
    for (const k of Object.keys(localStorage)) {
      if (k.endsWith(suffix)) localStorage.removeItem(k);
    }
    for (const k of Object.keys(sessionStorage)) {
      if (k.endsWith(suffix)) sessionStorage.removeItem(k);
    }
  } catch { /* אחסון חסום — ממשיכים ל-IDB */ }
  try {
    if (nsSlug === slug && idb) {
      (await idb).close();
      idb = null;
    }
    await new Promise<void>((resolve) => {
      const req = indexedDB.deleteDatabase('maor:' + slug);
      req.onsuccess = () => resolve();
      req.onerror = () => resolve();
      req.onblocked = () => resolve(); // טאב אחר מחזיק — יימחק כשישוחרר
    });
  } catch { /* אין IndexedDB */ }
}

/**
 * מפתח localStorage/sessionStorage ממורחב-שמות — אותו כלל בדיוק כמו LS_KEY:
 * default = המפתח הישן; אחרת `${base}:${slug}`. (CONNECT חיבור 7 — הקופה
 * הרושמת; שאר מפתחות באג-3 נשארים שם, חלקם מקומיים-במכוון.)
 */
export function nsLsKey(base: string): string {
  return nsSlug ? `${base}:${nsSlug}` : base;
}

let idb: Promise<IDBPDatabase> | null = null;

function getIdb(): Promise<IDBPDatabase> {
  if (!idb) {
    // נחיל ב׳ (3.9): openDB שנכשל (IDB חסום/נעול רגעית) נשמר כ-promise-דחוי לצמיתות ⇒ כל
    // שמירה/צילום עתידי נפל בלי ניסיון-חוזר עד רענון. בכשל מאפסים — רק אם זה עדיין אותו
    // promise (בדיקת-זהות: החלפת-namespace כבר הציבה חיבור חדש שאסור לאפס).
    const p = openDB(IDB_NAME, 1, {
      upgrade(d) {
        d.createObjectStore(IDB_STORE);
        d.createObjectStore(IDB_SNAPSHOTS);
      },
    });
    idb = p;
    p.catch(() => {
      if (idb === p) idb = null;
    });
  }
  return idb;
}

/** v1 שמר מסמכים כמערך שמות קבצים — ממירים לאובייקטי FamilyDoc. */
function migrateDocs(raw: unknown): FamilyDoc[] {
  if (!Array.isArray(raw)) return [];
  const out: FamilyDoc[] = [];
  raw.forEach((d, i) => {
    if (typeof d === 'string') {
      out.push({ id: 'dx' + i, name: d, addedAt: '' });
    } else if (d && typeof d === 'object') {
      const o = d as Partial<FamilyDoc>;
      out.push({ id: o.id || 'dx' + i, name: o.name ?? '', addedAt: o.addedAt ?? '' });
    }
    // ערכים אחרים (null / מספרים) — נזרקים
  });
  return out;
}

/**
 * ניקוד משפחתי: ב-v1 רשומות הלוג היו {d|date, delta, desc} — ממופות
 * ל-{date, delta, reason}. cred חסר מקבל את ברירת המחדל המקורית (700).
 */
function migrateCred(raw: unknown): FamilyCred {
  const o = (raw && typeof raw === 'object' ? raw : {}) as { score?: unknown; log?: unknown };
  const score = typeof o.score === 'number' && Number.isFinite(o.score) ? o.score : 700;
  const log: CredLogEntry[] = Array.isArray(o.log)
    ? o.log
        .filter((e): e is Record<string, unknown> => !!e && typeof e === 'object')
        .map((e) => ({
          date: String(e.date ?? e.d ?? ''),
          delta: typeof e.delta === 'number' && Number.isFinite(e.delta) ? e.delta : Number(e.delta) || 0,
          reason: String(e.reason ?? e.desc ?? ''),
        }))
    : [];
  return { score, log };
}

/**
 * מיגרציה מגרסאות קודמות של הסכמה (כולל v1 של האב-טיפוס).
 * v3: נוסף שדה supporter.ayin (מעקב טיפול) — אופציונלי; תומכות קיימות
 * עוברות כמות שהן (ayin נשאר undefined עד השימוש הראשון), אין צורך בטרנספורמציה.
 */
/**
 * תכנון דדופ מספרי-קבלה דטרמיניסטי (#5.5a). כשכמה רשומות חולקות אותו rid (מרוץ
 * סנכרון בין-מכשירי), הרשומה **המוקדמת-בתאריך** שומרת על המספר המקורי (מספר נמוך
 * = הונפק מוקדם, המשמעות הסטנדרטית של מספור-קבלות רציף), והאחרות ממוספרות מחדש
 * מעל המונה הזרוע. כך אותה קבלה שומרת על מספרה בכל
 * טעינה — בלי תלות בסדר-המערך, שמיזוג-הענן עלול לשנות (החשיפה שסומנה ב-ANALYSIS).
 *
 * 🐛 swarm-audit — שובר-שוויון דטרמיניסטי: כשהתאריכים שווים, ההכרעה נפלה
 * לסדר-המערך — ש-snapshot-ענן אינו מייצב ⇒ מספר-קבלה שנמסר לתורם יכול היה
 * "לזוז" בין טעינות. עכשיו: תאריך שווה ⇒ משווים key משני יציב (מזהה-הבעלים
 * + סכום, שהמערך לא משנה); רק כששניהם שווים נופלים לאינדקס (התנהגות ישנה).
 *
 * טהור: מקבל רשומות שטוחות {rid,date,key?}, מחזיר newRid[] (null = שומר מקורי)
 * והמונה הבא. no-op מוחלט כשאין כפילויות (הנתיב הרווח) ⇒ אפס שינוי לנתונים נקיים.
 */
export function planRidRenumber(
  entries: { rid?: string; date?: string; key?: string }[],
  startSeq: number,
  prefix: string,
): { newRid: (string | null)[]; nextSeq: number } {
  const keep = new Map<string, number>();
  entries.forEach((e, i) => {
    if (!e.rid) return;
    const prev = keep.get(e.rid);
    if (prev === undefined) {
      keep.set(e.rid, i);
      return;
    }
    const p = entries[prev];
    const dNew = e.date ?? '';
    const dOld = p.date ?? '';
    if (dNew < dOld || (dNew === dOld && (e.key ?? '') < (p.key ?? ''))) keep.set(e.rid, i);
  });
  let seq = startSeq;
  const newRid = entries.map((e, i) => (!e.rid || keep.get(e.rid) === i ? null : prefix + seq++));
  return { newRid, nextSeq: seq };
}

/** מונה-קבלות תקין: מספר סופי אי-שלילי (שלם); כל השאר ⇒ ברירת-המחדל. */
function seqCounterOf(v: unknown, fallback: number): number {
  return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? Math.floor(v) : fallback;
}

export function migrate(raw: unknown): Db | null {
  if (!raw || typeof raw !== 'object') return null;
  const db = raw as Partial<Db> & { v?: number };
  if (!db.v || db.v > DB_VERSION) return null;
  if (db.v !== DB_VERSION) migrateHealed = true; // שדרוג-גרסה = ריפוי שחייב להישמר
  const base = emptyDb();
  const merged: Db = {
    ...base,
    ...db,
    v: DB_VERSION,
    families: Array.isArray(db.families) ? db.families : [],
    // נחיל ב׳ (3.9): איבר null בשיבוצים/חוגים/תומכים (JSON ערוך-ידנית/חלקי) זרק TypeError בתוך
    // migrate (e.payments / c.sessions / s.donations) ⇒ loadDb נפל ⇒ האפליקציה נתקעה על מסך-
    // הטעינה. מסננים כמו families (:515) — אידמפוטנטי, נתונים תקינים ביט-זהים.
    enrollments: Array.isArray(db.enrollments) ? db.enrollments.filter(Boolean) : [],
    courses: Array.isArray(db.courses) ? db.courses.filter(Boolean) : [],
    events: Array.isArray(db.events) ? db.events : [],
    rooms: Array.isArray(db.rooms) ? db.rooms : [],
    teachers: Array.isArray(db.teachers) ? db.teachers : [],
    supporters: Array.isArray(db.supporters) ? db.supporters.filter(Boolean) : [],
    // קופות צדקה (מודול tzedaka) — תוספת אדיטיבית, DB_VERSION נשאר 5:
    // מפתח חסר בגיבוי ישן = מערך ריק מ-emptyDb
    tzCoordinators: Array.isArray(db.tzCoordinators) ? db.tzCoordinators : [],
    tzBoxes: Array.isArray(db.tzBoxes) ? db.tzBoxes : [],
    tzCampaigns: Array.isArray(db.tzCampaigns) ? db.tzCampaigns : [],
    tzEvents: Array.isArray(db.tzEvents) ? db.tzEvents : [],
    // חנות מוצרי-שירות (מודול shop) — תוספת אדיטיבית, DB_VERSION נשאר 5
    shopItems: Array.isArray(db.shopItems) ? db.shopItems : [],
    shopProducts: Array.isArray(db.shopProducts) ? db.shopProducts : [],
    shopStores: Array.isArray(db.shopStores) ? db.shopStores : [],
    shopCriteria: Array.isArray(db.shopCriteria) ? db.shopCriteria : [],
    shopAssignments: Array.isArray(db.shopAssignments) ? db.shopAssignments : [],
    shopEvents: Array.isArray(db.shopEvents) ? db.shopEvents : [],
    // SHOP6: יומן קליטות — תוספת אדיטיבית (גיבוי ישן = מערך ריק)
    shopIntakes: Array.isArray(db.shopIntakes) ? db.shopIntakes : [],
    // SHOP7: מתנדבים/ימי-חלוקה/מסירות — אדיטיבי (v5→v6; גיבוי ישן = מערך ריק)
    volunteers: Array.isArray(db.volunteers) ? db.volunteers : [],
    distributionDays: Array.isArray(db.distributionDays) ? db.distributionDays : [],
    deliveries: Array.isArray(db.deliveries) ? db.deliveries : [],
    // WORKPREP (20.8): משימות-עבודה — אדיטיבי (גיבוי/ענן ישן = מערך ריק)
    tasks: Array.isArray(db.tasks) ? db.tasks : [],
    // ורטיקל-הסטודיו: מלאי-מחסן — אדיטיבי (גיבוי/ענן ישן = מערך ריק)
    warehouse: Array.isArray(db.warehouse) ? db.warehouse : [],
    notif: { ...base.notif, ...db.notif },
    reports: { ...base.reports, ...db.reports },
    ui: { ...base.ui, ...db.ui },
    seq: Math.max(db.seq ?? 0, base.seq),
    // 🐛 swarm-audit: המונים התקבלו מהגיבוי/ענן בלי בדיקת-טיפוס — "donationSeq":"5"
    // (מחרוזת) הנפיק D-5 ואז "5"+1="51" ⇒ D-51, שבירת רציפות מספור §46. לא-מספר/
    // שלילי/אינסופי ⇒ נופלים ל-base (בטוח: זריעת maxRid בהמשך מרימה את המונה מעל
    // המספר הגבוה ביותר שכבר הונפק בפועל בנתונים — כמו שערי usdRate/budget השכנים).
    receiptSeq: seqCounterOf(db.receiptSeq, base.receiptSeq),
    donationSeq: seqCounterOf(db.donationSeq, base.donationSeq),
    shopReceiptSeq: seqCounterOf(db.shopReceiptSeq, base.shopReceiptSeq),
    // ציד-באגים 3.8.2026 (🟡): usdRate=0/null בגיבוי מושחת אִפֵּס את כל ערך-הדולר
    // של התורמים (סכום/דירוג/tier/ייצוא). מרפאים לברירת-מחדל חיובית. budget שלילי→0.
    usdRate: typeof db.usdRate === 'number' && db.usdRate > 0 ? db.usdRate : base.usdRate,
    budget: typeof db.budget === 'number' && db.budget >= 0 ? db.budget : base.budget,
    security: db.security ?? base.security,
  };
  // גרסאות ישנות מיספרו קבלות מתוך seq המשותף. מזריעים את המונים הרציפים
  // מעל המספר הגבוה ביותר שכבר הונפק, כדי שהמספור הבא יימשך רציף וללא התנגשות.
  const maxRid = (prefix: string, rids: string[]): number =>
    rids.reduce((mx, rid) => {
      const n = rid?.startsWith(prefix) ? parseInt(rid.slice(prefix.length), 10) : NaN;
      return Number.isFinite(n) && n >= mx ? n + 1 : mx;
    }, 0);
  const rNext = maxRid(
    'R-',
    merged.enrollments.flatMap((e) => (Array.isArray(e.payments) ? e.payments.filter(Boolean).map((p) => p.rid) : [])),
  );
  const dNext = maxRid(
    'D-',
    // נחיל ב׳ (3.9) EC-1: איבר-null בתרומות (מסמך פגום) נזרק כאן — לפני הריפוי המלא בהמשך
    merged.supporters.flatMap((s) => (Array.isArray(s.donations) ? s.donations.filter(Boolean).map((d) => d.rid) : [])),
  );
  // אישורי S- של החנות — אותו דפוס זריעה (רציפות גם בגיבוי שקדם למונה)
  const sNext = maxRid(
    'S-',
    merged.shopAssignments.flatMap((a) =>
      Array.isArray(a.redemptions) ? a.redemptions.map((r) => r.rid ?? '') : [],
    ),
  );
  if (rNext > merged.receiptSeq) { merged.receiptSeq = rNext; migrateHealed = true; }
  if (dNext > merged.donationSeq) { merged.donationSeq = dNext; migrateHealed = true; }
  if (sNext > merged.shopReceiptSeq) { merged.shopReceiptSeq = sNext; migrateHealed = true; }
  // הגנה על ייחודיות מספרי-קבלה בנתונים: מרוץ בין-מכשירי (אותו receiptSeq נקרא
  // בשני מכשירים) עלול להנפיק rid זהה לשתי קבלות. פס זה רץ בכל טעינה ובכל משיכה
  // מהענן (pullAll→migrate). #5.5a: הדדופ דטרמיניסטי — הקבלה המוקדמת-בתאריך שומרת
  // על מספרה (planRidRenumber), בלי תלות בסדר-המערך, כדי שמספר שכבר נמסר לתורם לא
  // יזוז בכל טעינה. הקבלה עצמה נוצרת on-demand מ-p.rid, כך שהמספר מתוקן.
  // מנרמלים גם את שדות-הרשימה הפנימיים ל-[] כשהם חסרים (לא רק כשהם כבר מערך) —
  // מסמך שהגיע מהענן/גיבוי ללא payments/absences/donations היה משאיר undefined,
  // וקוד ש-.map/.filter עליהם (paidOf, sessionsOf, דוחות) היה קורס.
  // ⚡ ביצועים (12.10.2026): migrate רץ בכל טעינה (ובכל משיכת-ענן) — אצל הלקוח האמיתי
  // (16,000 תורמים · 34MB) כל פס שמשכפל רשומה "נקייה" עלה זמן-CPU + זיכרון לשווא: רשומה
  // שאין בה מה לרפא מוחזרת **באותה הפניה**; רק רשומה פגומה משוכפלת — תוצאת-הריפוי ביט-זהה.
  merged.enrollments = merged.enrollments.map((e) =>
    Array.isArray(e.payments) && Array.isArray(e.absences)
      ? e
      : {
          ...e,
          payments: Array.isArray(e.payments) ? e.payments : [],
          absences: Array.isArray(e.absences) ? e.absences : [],
        },
  );
  // 🐛 נחיל-9×9 (13.8): חוג מגיבוי-ישן/ענן-חלקי יכול להגיע עם sessions===undefined —
  // כל קוד ש-.length/.map עליו (יצוא-CSV, עריכת-חוג) קרס. ריפוי: מערך תמיד.
  merged.courses = merged.courses.map((c) => (Array.isArray(c.sessions) ? c : { ...c, sessions: [] }));
  // key = מזהה-השיבוץ + סכום — זהות יציבה שסדר-המערך (מיזוג-ענן) אינו משנה (swarm-audit)
  const payCoords = merged.enrollments.flatMap((e, ei) =>
    e.payments.map((p, pi) => ({ ei, pi, rid: p.rid, date: p.date, key: e.id + '|' + p.amount + '|' + (p.method ?? '') })),
  );
  const rPlan = planRidRenumber(payCoords, merged.receiptSeq, 'R-');
  payCoords.forEach((c, k) => {
    if (!rPlan.newRid[k]) return;
    migrateHealed = true;
    // ⚡ (12.10): copy-on-write — מערך-התשלומים של רשומה נקייה הוא כעת הפניית-הקלט; לא כותבים לתוכו
    const e = merged.enrollments[c.ei];
    const payments = e.payments.slice();
    payments[c.pi] = { ...payments[c.pi], rid: rPlan.newRid[k]! };
    merged.enrollments[c.ei] = { ...e, payments };
  });
  merged.receiptSeq = rPlan.nextSeq;
  merged.supporters = merged.supporters.map((s) => {
    // נחיל ב׳ (3.9): תרומה בלי date (מסמך-ענן/גיבוי חלקי) הקריסה d.date.startsWith ב-hokRecordedThisMonth/
    // wallData ⇒ מסך-התורמים כולו נפל מרשומה אחת. ריפוי ⇒ '' (ה-rid לעולם לא נזרק — קבלה); איבר
    // null נזרק (אין לו rid). תרומה תקינה נשמרת באותה הפניה (ביט-זהה).
    // ⚡ (12.10): מערך שכל איבריו תקינים נשמר באותה הפניה (במקום filter+map חדשים לכל תורם —
    // 80,000 תרומות אצל הלקוח האמיתי).
    const donations: Supporter['donations'] = !Array.isArray(s.donations)
      ? []
      : s.donations.every((d) => !!d && typeof d === 'object' && typeof d.date === 'string')
        ? s.donations
        : s.donations.filter((d) => !!d && typeof d === 'object').map((d) => (typeof d.date === 'string' ? d : { ...d, date: '' }));
    // גלריית-תמונות: חיטוי-הגנתי (ייבוא/ענן/ישן) — רק data:URI תקינים מתחת-לתקרה.
    // נוגעים רק כשהשדה קיים ⇒ כרטיס בלי-תמונות נשאר ביט-זהה (undefined).
    // ⚡ (12.10): חיטוי שלא זרק/קיצץ דבר ⇒ אותו מערך (אותם איברים, אותו אורך).
    let photos = s.photos;
    if (photos !== undefined) {
      const clean = sanitizePhotos(photos);
      if (!Array.isArray(photos) || clean.length !== photos.length || clean.some((p, i) => p !== photos![i])) photos = clean;
    }
    // hist מהקובץ ההיסטורי (לגאסי {d,a,c}) — נרמול: לא-מערך → undefined;
    // איברים בלי תאריך d או סכום a מספרי — נזרקים. מטבע לא-מוכר → ברירת ₪ בתצוגה.
    // 🐛 נחיל-עמוק (13.8): המיגרציה שכתבה {d,a,c} בלבד ומחקה את מטא-דאטת-הסליקה
    // (ref/txn/receipt/brand/last4/clearer/pays/status — additive 13.8) בכל טעינה.
    // כעת שומרים את כל השדות ורק מנרמלים מטבע לא-מוכר.
    // ⚡ (12.10): hist שכל איבריו תקינים (d · a מספרי · c חסר או ₪/$) נשמר באותה הפניה — לפני
    // כן כל טעינה שכפלה כל שורת-hist ({...rest, c}); 128,000 שורות אצל הלקוח האמיתי.
    const histOk = (h: unknown): h is NonNullable<Supporter['hist']>[number] =>
      !!h && typeof h === 'object' && !!(h as { d?: unknown }).d &&
      typeof (h as { a?: unknown }).a === 'number' && Number.isFinite((h as { a?: unknown }).a as number);
    const curOk = (c: unknown): boolean => c === '$' || c === '₪';
    const hist: Supporter['hist'] = !Array.isArray(s.hist)
      ? undefined
      : s.hist.every((h) => histOk(h) && (!('c' in h) || curOk(h.c)))
        ? s.hist
        : s.hist.filter(histOk).map((h) => {
            const { c, ...rest } = h;
            return { ...rest, ...(curOk(c) ? { c } : {}) };
          });
    // לוח-מעקב 3.9 — הלגאסי יוצר ayin חלקי (`legacy-main-script.js:1596` — {stage,eyes,note,nextTalk,lastTouch}
    // בלי names/log/answers; המערכים נוצרים אצלו עצלנית) ⇒ eyesTotal (a.names.reduce) קרס את מסך-התורמים
    // כולו על רשומה אחת. ריפוי בנקודת-הכניסה היחידה: מיזוג emptyAyin (שדות קיימים גוברים) + שלב לא-מוכר
    // ⇒ 'new'. תומכ/ת בלי ayin נשאר/ת בלי המפתח (לא מוסיפים); ayin מלא ביט-זהה; אידמפוטנטי.
    // ⚡ (12.10): ayin שכל מפתחות-הבסיס קיימים בו והשלב מוכר — אותה הפניה (המיזוג היה מחזיר ערכים זהים).
    let ayin = s.ayin;
    if (ayin && typeof ayin === 'object') {
      const base = emptyAyin();
      const full = AYIN_STAGES.includes(ayin.stage) && Object.keys(base).every((k) => k in ayin!);
      if (!full) ayin = { ...base, ...ayin, stage: AYIN_STAGES.includes(ayin.stage) ? ayin.stage : 'new' };
    }
    // 🧬 (13.12.2026, מירי): מזהים כפולים בשמות-לטיפול/שמות-לתפילה ⇒ עריכה של אחד שינתה את כולם (dupIds)
    if (donations === s.donations && photos === s.photos && hist === s.hist && ayin === s.ayin) return healSupporterIds(s);
    return healSupporterIds({
      ...s,
      donations,
      ...(photos !== undefined ? { photos } : {}),
      hist,
      ...(ayin && typeof ayin === 'object' ? { ayin } : {}),
    });
  });
  // key = מזהה-התומכ/ת + סכום/מטבע/קטגוריה — זהות יציבה בלי תלות בסדר-המערך (swarm-audit)
  const donCoords = merged.supporters.flatMap((s, si) =>
    s.donations.map((d, di) => ({ si, di, rid: d.rid, date: d.date, key: s.id + '|' + d.amount + '|' + (d.cur ?? '') + '|' + (d.cat ?? '') })),
  );
  const dPlan = planRidRenumber(donCoords, merged.donationSeq, 'D-');
  donCoords.forEach((c, k) => {
    if (!dPlan.newRid[k]) return;
    migrateHealed = true;
    // ⚡ (12.10): copy-on-write — מערך-התרומות של תורם נקי הוא כעת הפניית-הקלט; לא כותבים לתוכו
    const s = merged.supporters[c.si];
    const donations = s.donations.slice();
    donations[c.di] = { ...donations[c.di], rid: dPlan.newRid[k]! };
    merged.supporters[c.si] = { ...s, donations };
  });
  merged.donationSeq = dPlan.nextSeq;
  // ריפוי-עצמי של מצבורי-התומכת (#14, הכרעת בעלים "כל מה שיעלה בקובץ"): count/ils/
  // usd = קבלות-בלבד (hist מתווסף בתצוגה, supporters/lib) — נמנע כפל-ספירה. first/last —
  // המחושב, ובהיעדר תאריכים נשמר הסימון הישן (fallback ל-supDonEvents לא נשבר).
  // ⚡ (12.10): מצבורים שכבר נכונים ⇒ אותה הפניה (הפס השני שכפל כל תורם בכל טעינה; 16,000
  // אצל הלקוח האמיתי). NaN שמור ≠ NaN מחושב ⇒ עדיין משוכפל ומרופא, כמו קודם.
  merged.supporters = merged.supporters.map((s) => {
    const agg = supporterAggregates(s);
    const first = agg.first || s.first;
    const last = agg.last || s.last;
    if (s.count === agg.count && s.ils === agg.ils && s.usd === agg.usd && s.first === first && s.last === last) return s;
    migrateHealed = true;
    return { ...s, count: agg.count, ils: agg.ils, usd: agg.usd, first, last };
  });
  // קופות צדקה — ריפוי פר-רשומה (מודול מבודד, אותה רוח כמו שאר הריפויים):
  // רכז: score לא-מספרי → 0, scoreLog לא-מערך → []; קופה: collections
  // לא-מערך → [], סטטוס זר → 'office'
  merged.tzCoordinators = merged.tzCoordinators.map((c) => ({
    ...c,
    score: typeof c.score === 'number' && Number.isFinite(c.score) ? c.score : 0,
    scoreLog: Array.isArray(c.scoreLog) ? c.scoreLog : [],
  }));
  const TZ_STATUSES = ['home', 'office', 'lost', 'retired'];
  merged.tzBoxes = merged.tzBoxes.map((b) => ({
    ...b,
    collections: Array.isArray(b.collections) ? b.collections : [],
    status: TZ_STATUSES.includes(b.status) ? b.status : 'office',
  }));
  // חנות — ריפוי פר-רשומה: components/redemptions/criterionIds → [], סטטוס
  // זר → 'active', discountPct נצמד ל-0–100 (לא-סופי → 0)
  merged.shopProducts = merged.shopProducts.map((p) => ({
    ...p,
    components: (Array.isArray(p.components) ? p.components : []).map((c) => {
      let out = c;
      // מלאי: לא-סופי → מוסר (בלי מעקב); שלילי → 0 (אזל)
      if (out.stock !== undefined) {
        if (typeof out.stock !== 'number' || !Number.isFinite(out.stock)) {
          const { stock: _dropStock, ...rest } = out;
          out = rest;
        } else if (out.stock < 0) out = { ...out, stock: 0 };
      }
      // ימי תוקף קופון: לא-סופי → מוסר (ללא תוקף); שלילי → 0
      if (out.validDays !== undefined) {
        if (typeof out.validDays !== 'number' || !Number.isFinite(out.validDays)) {
          const { validDays: _dropDays, ...rest } = out;
          out = rest;
        } else if (out.validDays < 0) out = { ...out, validDays: 0 };
      }
      return out;
    }),
  }));
  // פריטי קטלוג — ריפוי: holidays לא-מערך → מוסר (= כל החגים);
  // waits לא-מערך → מוסר (= אין ממתינים; SHOP6 חנות 27)
  merged.shopItems = merged.shopItems.map((i) => {
    let out = i;
    if (out.holidays !== undefined && !Array.isArray(out.holidays)) {
      const { holidays: _dropHol, ...rest } = out;
      out = rest;
    }
    if (out.waits !== undefined && !Array.isArray(out.waits)) {
      const { waits: _dropWaits, ...rest } = out;
      out = rest;
    }
    return out;
  });
  // SHOP4 (הכרעה 18): רכיבים→פריטים — כל רכיב בלי itemId מוליד ShopItem
  // מנתוניו; המלאי/התוקף עוברים לפריט (מקור-אמת יחיד) והרכיב הופך מצביע
  // בלי דריסות. דטרמיניסטי וחד-פעמי: רכיב עם itemId לא נוגעים —
  // כפל-ריצה לא יוצר פריטים כפולים. המימושים ממשיכים להיספר (componentId
  // לא משתנה), כך שהמלאי הנותר נשמר בדיוק.
  merged.shopProducts = merged.shopProducts.map((p) => {
    if (!p.components.some((c) => !c.itemId)) return p;
    return {
      ...p,
      components: p.components.map((c) => {
        if (c.itemId) return c;
        const itemId = 'shi' + merged.seq++;
        merged.shopItems = [
          ...merged.shopItems,
          {
            id: itemId,
            name: c.label || 'פריט',
            kind: c.kind,
            storeId: c.storeId || '',
            value: typeof c.value === 'number' && Number.isFinite(c.value) ? c.value : 0,
            basePrice: typeof c.basePrice === 'number' && Number.isFinite(c.basePrice) ? c.basePrice : 0,
            ...(c.stock !== undefined ? { stock: c.stock } : {}),
            ...(c.validDays !== undefined ? { validDays: c.validDays } : {}),
            active: true,
            notes: '',
          },
        ];
        const { stock: _mvStock, validDays: _mvDays, value: _mvVal, basePrice: _mvBase, ...rest } = c;
        return { ...rest, itemId };
      }),
    };
  });
  const SHOP_STATUSES = ['active', 'done', 'stopped'];
  // נרמול-רשומה בלבד (חותמת-ביטול מושחתת → מוסרת; המימוש חוזר להיחשב חי).
  merged.shopAssignments = merged.shopAssignments.map((a) => ({
    ...a,
    redemptions: Array.isArray(a.redemptions)
      ? a.redemptions.map((r) => {
          if (r.voidedAt !== undefined && typeof r.voidedAt !== 'string') {
            const { voidedAt: _dropVoid, ...rest } = r;
            return rest;
          }
          return r;
        })
      : [],
    criterionIds: Array.isArray(a.criterionIds) ? a.criterionIds : [],
    status: SHOP_STATUSES.includes(a.status) ? a.status : 'active',
  }));
  // ציד-באגים 3.8.2026 (🟡): ייחודיות S- דטרמיניסטית — אותו planRidRenumber כמו R-/D-
  // (המימוש המוקדם-בתאריך שומר על מספרו, בלי תלות בסדר-המערך שהענן עלול לשנות),
  // במקום seenS תלוי-הסדר. אישור S- שכבר נמסר למשפחה לא מחליף מספר בין טעינות.
  const sCoords = merged.shopAssignments.flatMap((a, ai) =>
    a.redemptions.map((r, ri) => ({ ai, ri, rid: r.rid, date: r.date })),
  );
  const sPlan = planRidRenumber(sCoords, merged.shopReceiptSeq, 'S-');
  sCoords.forEach((c, k) => {
    if (sPlan.newRid[k]) {
      migrateHealed = true;
      merged.shopAssignments[c.ai].redemptions[c.ri] = {
        ...merged.shopAssignments[c.ai].redemptions[c.ri],
        rid: sPlan.newRid[k]!,
      };
    }
  });
  merged.shopReceiptSeq = sPlan.nextSeq;
  merged.shopCriteria = merged.shopCriteria.map((c) => ({
    ...c,
    discountPct:
      typeof c.discountPct === 'number' && Number.isFinite(c.discountPct)
        ? Math.min(100, Math.max(0, c.discountPct))
        : 0,
  }));
  // היגיינה: מזהים חסרים, כפילויות, מערכים חסרים בתוך משפחות
  const seen = new Set<string>();
  // מזהי בני-משפחה חייבים להיות ייחודיים גלובלית: deleteMember מסנן שיבוצים
  // לפי memberId על פני כל ה-DB, ולכן id כפול בין שתי משפחות (מיובא/ממוזג)
  // היה גורם למחיקת בן-משפחה באחת למחוק בטעות את שיבוצי השנייה. משכפלים →
  // מזהה חדש ייחודי (השיבוצים הדו-משמעיים נשארים על ההופעה הראשונה).
  const seenMember = new Set<string>();
  // סורקים מראש את כל מזהי בני-המשפחה הגולמיים. 'mx'N נשמרים ל-DB וחוזרים
  // למיגרציה, ו-mSeq מתאפס בכל ריצה — לכן מזהה מחודש עלול להיווצר כ-'mx'N
  // שכבר שייך לבן-משפחה אמיתי שטרם בוקר ב-map. שער כפול: seenMember (מזהים
  // שכבר הוקצו בריצה) + allMemberIds (מזהים אמיתיים שטרם בוקרו) — מזהה חדש
  // חייב להימנע משניהם, אחרת נשחית מזהה אמיתי ונייתם את שיבוציו.
  const allMemberIds = new Set<string>();
  for (const f of merged.families) {
    if (!f) continue;
    for (const m of Array.isArray(f.members) ? f.members : []) {
      if (m?.id) allMemberIds.add(m.id);
    }
  }
  let mSeq = 0;
  const freshMemberId = (): string => {
    let id: string;
    do {
      id = 'mx' + mSeq++;
    } while (seenMember.has(id) || allMemberIds.has(id));
    return id;
  };
  merged.families = merged.families
    .filter(Boolean)
    .map((f, i) => {
      // 🧬 (13.12.2026): כפילות **בתוך** המשפחה מרופאת דטרמיניסטית (`id~j`, dupIds) — אותו ריפוי כמו בעדכון-החי
      // מהענן (cloud-merge), כדי שהטעינה והסנכרון יגיעו לאותם מזהים. המעבר הגלובלי למטה נשאר לכפילות בין-משפחות.
      const members = (Array.isArray(f.members) ? healFamilyIds(f).members! : []).map((m, j) => {
        let id = m?.id || 'fm' + i + '_' + j;
        // מזהה אמיתי: id===m.id, וכל האמיתיים כבר ב-allMemberIds — לכן פוסחים על
        // הבדיקה מולו. מזהה מסונתז ('fm'…): m?.id שקרי → נבדק גם מול allMemberIds
        // כדי שלא יתנגש במזהה אמיתי שטרם בוקר.
        if (seenMember.has(id) || (allMemberIds.has(id) && id !== m?.id)) id = freshMemberId();
        seenMember.add(id);
        return { ...m, id };
      });
      return {
        ...f,
        id: f.id || 'fx' + i,
        members,
        docs: migrateDocs(f.docs),
        cred: migrateCred(f.cred),
        // ריפוי-סטטוס (ביקורת-e2e 1.9): סטטוס לא-מוכר/חסר ⇒ 'active'. בלעדיו
        // STATUS_META[f.status] היה undefined ⇒ .bg זורק ⇒ **כל האפליקציה קורסת**
        // (error-boundary) מרשומה אחת פגומה. הערך התקין נשמר ביט-זהה.
        status: f.status === 'active' || f.status === 'pending' || f.status === 'inactive' ? f.status : 'active',
      };
    })
    .filter((f) => !seen.has(f.id) && !!seen.add(f.id));
  // שדות ארגון מגיבוי לגאסי (v:1 שומר orgName/orgSite/orgDonate ברמת השורש) —
  // ערך לא-מחרוזתי (undefined מפורש וכד') נופל לברירת המחדל ולא מזהם את ה-Db.
  // ביקורת-עומק 2.9: סוג-אירוע לא-מוכר קרס את בניית-הלוח (EV_META[type].bg); pri לא-תקין
  // במשימה קרס את ווידג'ט-הבית (PRI_LABELS[pri].slice). ריפוי בשער-הטעינה — ערך תקין ביט-זהה.
  const EVT = new Set(['reminder', 'call', 'wedding', 'memorial', 'anniversary', 'bday', 'org', 'custom']);
  merged.events = (merged.events as unknown as Array<Record<string, unknown>>).map((e) => (e && EVT.has(String(e.type)) ? e : { ...e, type: 'custom' })) as unknown as typeof merged.events;
  merged.tasks = (merged.tasks as unknown as Array<Record<string, unknown>>).map((t) => (t && [1, 2, 3].includes(t.pri as number) ? t : { ...t, pri: 2 })) as unknown as typeof merged.tasks;
  if (typeof merged.orgName !== 'string') merged.orgName = base.orgName;
  if (typeof merged.orgSite !== 'string') merged.orgSite = base.orgSite;
  if (typeof merged.orgDonate !== 'string') merged.orgDonate = base.orgDonate;
  // זריעת seq מעל כל המזהים המספריים בנתונים: הלגאסי מנפיק id בצורת prefix+seq
  // ('spi'/'fr'/'mi'/'ev'…, legacy-main-script.js:990 ועוד), ו-nextId שלנו מנפיק
  // prefix+seq באותה צורה — seq נמוך מהסיומת הגבוהה ביותר היה מנפיק id שכבר
  // תפוס (למשל 'ev'N) ודורס ישות קיימת. parseInt על 'spi42' לא תופס — סורקים
  // סיומת ספרתית בכל מזהי הישויות, כולל בני-משפחה ותומכות.
  let maxIdNum = -1;
  const scanId = (id: unknown): void => {
    const m = typeof id === 'string' ? id.match(/^[A-Za-z_]+(\d+)$/) : null;
    if (m && +m[1] > maxIdNum) maxIdNum = +m[1];
  };
  // 🧬 (14.12.2026, «מוחקים אחד והכול נמחק»): שתי רשומות-שלמות (משפחה/תורם/אירוע…) עם אותו מזהה — המחיקה מסננת
  // לפי id ⇒ שתיהן נעלמות; העריכה פוגעת בראשונה בלבד. ריפוי דטרמיניסטי כמו בפריטים-הפנימיים (dupIds): הראשונה
  // שומרת, הבאה `id~j` — ותיכתב לענן כמסמך נפרד (בענן מזהה=מסמך, כך שהכפולה הייתה נבלעת). אין כפילות ⇒ אותה הפניה.
  for (const col of ENTITY_COLLECTIONS) {
    const list = merged[col] as unknown as Array<{ id?: unknown }>;
    const healed = dedupeIds(list, col);
    if (healed !== list) { (merged as unknown as Record<string, unknown>)[col] = healed; migrateHealed = true; }
  }
  // 🧬 (לילה 16.12.2026): רשימות-פנימיות שנשארו בלי ריפוי — חיובים-מתוכננים (חיוב אחד סימן שני "תאומים" כחויבו),
  // מסמכי-משפחה ורכיבי-מוצר. אותו כלל כמו בעדכון-החי (cloud-merge.sanitizeIncoming); תקין ⇒ אותה הפניה.
  for (const col of NESTED_HEAL_COLLECTIONS) {
    const list = (merged as unknown as Record<string, unknown>)[col];
    if (!Array.isArray(list)) continue;
    let changed = false;
    const healed = (list as object[]).map((x) => {
      if (!x || typeof x !== 'object') return x;
      const h = healNestedIds(col, x);
      if (h !== x) changed = true;
      return h;
    });
    if (changed) { (merged as unknown as Record<string, unknown>)[col] = healed; migrateHealed = true; }
  }
  for (const f of merged.families) {
    scanId(f.id);
    for (const m of f.members) scanId(m.id);
  }
  for (const arr of [merged.enrollments, merged.courses, merged.events, merged.rooms, merged.teachers, merged.supporters] as { id?: unknown }[][]) {
    for (const x of arr) scanId(x?.id);
  }
  if (maxIdNum >= merged.seq) { merged.seq = maxIdNum + 1; migrateHealed = true; }
  // 🧬 (13.12.2026): מזהים שהמכשיר הזה הנפיק (`prefix+seq+tag`) לא נספרו בסריקה למעלה (לא מסתיימים בספרה) —
  // כשה-meta (שמחזיק את seq) לא נטען, nextId חזר על מזהים קיימים ⇒ פריטים "תאומים". רצפה לפי התג של המכשיר.
  const ownFloor = ownSeqFloor(allNestedIds(merged as unknown as Record<string, unknown>), deviceTag());
  if (ownFloor > merged.seq) { merged.seq = ownFloor; migrateHealed = true; }
  return merged;
}

export interface LoadResult {
  db: Db;
  corrupt: boolean;
  /** השמירה מוצפנת — נדרש קוד לפני שאפשר לפענח (db יהיה ריק עד decryptAndLoad). */
  encrypted?: boolean;
}

/** קורא את הערך הגולמי (מפוענח-JSON) מ-localStorage ואז מ-IndexedDB. */
async function readRaw(): Promise<unknown> {
  try {
    const raw = localStorage.getItem(LS_KEY);
    lsHasDoc = !!raw; // 🛟 P0-DATA: נלמד פעם אחת — לא getItem בכל עריכה
    if (raw) return JSON.parse(raw);
  } catch {
    /* חסום או JSON פגום — ננסה IndexedDB */
  }
  try {
    return await (await getIdb()).get(IDB_STORE, 'current');
  } catch {
    return null;
  }
}

/**
 * נחיל ב׳ (3.9): גשש-תחילית למעטפת מוצפנת — בלי לפרסר את כל ה-DB. encryptDb כותב `$enc` כמפתח
 * הראשון (crypto.ts:89-90) וה-spread ב-saveDb משמר את הסדר; ל-Db אין מפתח `$enc`, ובתוך מחרוזת-
 * JSON הגרשיים מוברחים (\") ולכן הליטרל לא יכול להופיע. ⇒ לכל מחרוזת שהכותבים שלנו מייצרים:
 * isEncrypted(JSON.parse(s)) === ENC_PROBE.test(s).
 */
const ENC_PROBE = /^\{[^{}]{0,40}"\$enc":2/;

/**
 * ⚠️ ביקורת (12.10): כותרת-המעטפת ב-IDB — רשומה זעירה (המעטפת בלי `data`, כמה מאות בייטים) שנכתבת
 * **באותה טרנזקציה** עם המסמך ('current'): מוצפן ⇒ הכותרת; גלוי ⇒ נמחקת. דרכה שער ריבוי-הטאבים
 * של saveDb (החלפת-סיסמה / הצפנה-מחדש / טאב-גלוי מול מעטפת) פעיל גם במשטר-IDB-בלבד — בלי
 * idb.get של 34MB. אטומיות: שתי הכתיבות באותה tx ⇒ אין מצב-ביניים "כותרת אומרת מוצפן, מסמך גלוי"
 * (שהיה תוקע כל שמירה גלויה ב-false לצמיתות).
 */
const ENC_HEADER_KEY = 'enc';
function envHeaderOf(env: EncEnvelope): EncEnvelope {
  return { $enc: env.$enc, iter: env.iter, saltPass: env.saltPass, saltRec: env.saltRec, wrapPass: env.wrapPass, wrapRec: env.wrapRec, data: '' };
}
/** כתיבת 'current' + כותרת-המעטפת (או מחיקתה) בטרנזקציה אחת. זורק כשה-IDB נכשל. */
async function putCurrent(value: unknown, env: EncEnvelope | null): Promise<void> {
  const tx = (await getIdb()).transaction(IDB_STORE, 'readwrite');
  await Promise.all([
    tx.store.put(value, 'current'),
    env ? tx.store.put(envHeaderOf(env), ENC_HEADER_KEY) : tx.store.delete(ENC_HEADER_KEY),
    tx.done,
  ]);
}

/**
 * המעטפת המאוחסנת (אם יש) — לשער ריבוי-הטאבים של saveDb. במקום readRaw (JSON.parse מלא של
 * ~5MB בכל שמירה, רק כדי לבדוק isEncrypted) בודקים תחילית; מפרסרים רק בהתאמה. null = גלוי/חסר.
 * ⚡ (12.10): LS ריק/חסום/נזנח ⇒ **אין** idb.get של המסמך כולו (34MB structured-clone לפני כל
 * put — המדידה: 3 מעברי-DB-מלאים לעריכה במשטר-המכסה). טאב-גלוי שכבר למד שיש מעטפת (דגל-הזיכרון)
 * מסרב בלי IDB; אחרת קוראים את **כותרת-המעטפת** (ENC_HEADER_KEY — בייטים, לא המסמך) — כך
 * החלפת-סיסמה/הצפנה-מחדש בטאב אחר נראות גם כשהמסמך לא נכנס ל-LS (ביקורת 12.10: לפני כן
 * הטאב השווה את מעטפת-הזיכרון שלו לעצמה ודרס סיסמה חדשה / מעטפת עם DEK אחר).
 * IDB חסום ⇒ נופלים לדגל-הזיכרון (כמו היום כש-idb.get נכשל ⇒ null).
 */
async function readStoredEnvelope(): Promise<EncEnvelope | null> {
  try {
    const raw = lsDropped ? null : localStorage.getItem(LS_KEY);
    if (raw) {
      if (!ENC_PROBE.test(raw)) return null;
      const parsed: unknown = JSON.parse(raw);
      return isEncrypted(parsed) ? parsed : null;
    }
  } catch {
    /* חסום או JSON פגום — נופלים ל-IDB */
  }
  if (storedIsEnvelope && !dek) return envelope ?? ENVELOPE_UNSEEN; // סירוב-זול של טאב-גלוי (אפס IDB)
  try {
    const h: unknown = await (await getIdb()).get(IDB_STORE, ENC_HEADER_KEY);
    if (isEncrypted(h)) return h;
    // אין כותרת: מסמך מלפני הכותרת (נכתבת בשמירה הבאה) — הדגל שנלמד בטעינה עדיין מכריע לטאב-גלוי
    return !dek && storedIsEnvelope ? (envelope ?? ENVELOPE_UNSEEN) : null;
  } catch {
    return storedIsEnvelope ? (envelope ?? ENVELOPE_UNSEEN) : null;
  }
}

/** מפתח ה-DB בתחום הנוכחי — לזיהוי אירוע storage הרלוונטי (שער ריבוי-הטאבים #3). */
export function currentDbKey(): string {
  return LS_KEY;
}

/**
 * קריאה סינכרונית של ה-DB המאוחסן הגלוי — לשער ריבוי-הטאבים (#3): טאב שראה
 * שטאב אחר כתב DB חדש יותר מאמץ אותו במקום לדרוס אותו בשמירה הבאה. מוצפן ⇒ null
 * (שער-ההצפנה ב-saveDb כבר מונע דריסת-מעטפת בטקסט גלוי; לא נוגעים כאן). null גם
 * בהיעדר/פגום.
 */
export function readStoredPlainDb(raw?: string | null): Db | null {
  try {
    const s = raw !== undefined ? raw : localStorage.getItem(LS_KEY);
    if (!s) return null;
    const parsed = JSON.parse(s);
    if (isEncrypted(parsed)) return null;
    return migrate(parsed);
  } catch {
    return null;
  }
}

/* ─────────── 🛟 יומן-עריכה (P0-DATA, 7.11.2026) ───────────
 * 🐛 במשטר IDB-בלבד (מסמך > מכסת localStorage — הלקוח-החי, 34MB) השמירה היא `put` אסינכרוני של כל המסמך
 * (0.6–1.4s) שמבוטל בפריקת-הדף; ביציאה מהירה ה-thread עוד עסוק ברינדור ו-pagehide לא רץ כלל ⇒ עריכה שנסגרה
 * תוך ~1ש׳ **אבדה בשקט** (e2e/p0-data-diag.mjs E1). התיקון: ברגע-העריכה (setDb / מיזוג-ענן) נכתב **סינכרונית**
 * ל-LS רק ה-diff מול המסמך-המאוחסן (diffDb), ובטעינה הוא מוחל.
 * שתי ביקורות-עוינות (7.11) ⇒ כללים **שמרניים**:
 *  (1) **מוחל רק יומן אחד, ורק אם הבסיס שלו (savedAt) == המסמך הנטען** — כלומר אף שמירה לא קרתה מאז שחושב.
 *      אחרת (לשונית אחרת/שמירה שהתחייבה) ⇒ **לא מוחל**: נשמר כעותק-הצלה צדדי (`maor_exitlog_rescue:<slug>`)
 *      עם הודעה גלויה. אובדן-גלוי עדיף על דריסה-שקטה — יומן-יתום לעולם לא נוגע בתרומות/קבלות/מונים של אחר.
 *  (2) כשהבסיס תואם, ה-diff הוא בדיוק מצב-הלשונית מול המאוחסן ⇒ meta מוחלף בשלמותו (בלי איחודים).
 *  (3) כל שמירה שהושלמה מבססת-מחדש את יומן-הלשונית (rebaseJournalAfterSave) או מוחקת אותו כשהוא מכוסה.
 *  (4) מפתח פר-לשונית `maor_exitlog:<slug>|<tabId>` — לשונית מוחקת רק את שלה.
 *  (5) הצפנה ⇒ אין יומן גלוי (לא נכתב; נמחק בהפעלת-הצפנה, בטעינה מוצפנת, בשחזור ובאיפוס).
 * מסמך שב-LS (≤ ~2,200 תורמים) ⇒ אפס שינוי (lsHasDoc נלמד בטעינה/כתיבה — בלי getItem בכל עריכה).
 */
let storedBase: Db | null = null; // המסמך שמונח כעת באחסון (נטען/נשמר/אומץ)
let lastJournaled: Db | null = null; // ה-db האחרון שנרשם ביומן של הלשונית הזו
let journalVersion = 0; // עולה בכל רישום-יומן — מכריע אם שמירה שהושלמה מכסה את היומן
let lsHasDoc = false; // האם מסמך-ה-DB נמצא כעת ב-LS (נלמד ב-readRaw/lsWrite/removeItem)
const TAB_ID = Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
const journalPrefix = () => LS_KEY.replace(/^maor_db/, 'maor_exitlog') + '|';
const journalKey = () => journalPrefix() + TAB_ID;
const rescueKey = () => LS_KEY.replace(/^maor_db/, 'maor_exitlog_rescue');
interface Journal {
  v: 2;
  base: string; // savedAt של המסמך שמולו חושב (תיעוד/אבחון)
  at: number; // סדר-החלה בין לשוניות בלבד (לא שער)
  diff: DbDiff;
}

function journalKeys(): string[] {
  const out: string[] = [];
  try {
    const pre = journalPrefix();
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (k && k.startsWith(pre)) out.push(k);
    }
  } catch {
    /* חסום */
  }
  return out;
}
function removeKey(k: string): void {
  try {
    localStorage.removeItem(k);
  } catch {
    /* חסום */
  }
}
function clearOwnJournal(): void {
  removeKey(journalKey());
  lastJournaled = null;
}
/** מחיקת כל היומנים של התחום (הפעלת-הצפנה · טעינה מוצפנת · שחזור/איפוס). */
export function clearAllJournals(): void {
  for (const k of journalKeys()) removeKey(k);
  removeKey(rescueKey()); // ביקורת-3 #1: גם עותק-ההצלה (PII גלוי) — לא שורד הצפנה
  lastJournaled = null;
}

/** יומן-עריכה (סינכרוני) — ברגע-העריכה (setDb) וביציאה. true = נכתב. */
export function writeExitJournal(next: Db): boolean {
  if (dek && envelope) return false; // (3) מוצפן — לא כותבים גלוי
  if (!lsDropped && lsHasDoc) return false; // מסמך שב-LS — המנגנון הקיים מספיק (ביט-זהה)
  const base = storedBase;
  if (!base || !base.savedAt) return false;
  // (1) גם כשהמצב-הנוכחי ≡ המאוחסן זוכרים אותו (lastJournaled): שמירה-בטיסה של מצב-ביניים (למשל עם
  // רשומה שנמחקה אחריה) עלולה להסתיים אחר-כך — ואז rebase יחשב מולה את המחיקה.
  lastJournaled = next;
  journalVersion++;
  if (next === base) {
    removeKey(journalKey());
    return false;
  }
  try {
    const diff = diffDb(base, next);
    if (!diff.sets.length && !diff.deletes.length && !diff.meta) {
      removeKey(journalKey());
      return false;
    }
    const j: Journal = { v: 2, base: base.savedAt, at: Date.now(), diff };
    localStorage.setItem(journalKey(), JSON.stringify(j));
    return true;
  } catch {
    return false; // יומן גדול מהמכסה (עריכה-המונית) ⇒ כמו לפני התיקון
  }
}

/**
 * (3) אחרי שמירה שהושלמה: לא נרשם דבר ביומן מאז **תחילת** השמירה ⇒ השמירה (שלוקחת את ה-db העדכני) מכסה
 * הכול ⇒ מוחקים. נרשם משהו בזמן-הטיסה ⇒ מבססים-מחדש את המצב האחרון מול המסמך החדש. (ביקורת-2: השוואת
 * הפניות לבדה הותירה `lastJournaled` ישן ⇒ ביסוס-מחדש החזיר רשומות שנמחקו בנתיב לא-מתועד.)
 */
function rebaseJournalAfterSave(versionAtStart: number): void {
  if (journalVersion === versionAtStart || !lastJournaled) {
    clearOwnJournal();
    return;
  }
  const latest = lastJournaled;
  writeExitJournal(latest);
}

/** החלת diff על Db (טהור): sets מחליפים/מוסיפים לפי id, deletes מסירים, meta מוחלף (2). */
export function applyDbDiff(db: Db, diff: DbDiff): Db {
  const out = { ...db } as unknown as Record<string, unknown>;
  const byCol = new Map<string, { sets: Map<string, unknown>; dels: Set<string> }>();
  const slot = (c: string) => {
    let x = byCol.get(c);
    if (!x) byCol.set(c, (x = { sets: new Map(), dels: new Set() }));
    return x;
  };
  for (const st of diff.sets ?? []) slot(st.col).sets.set(st.id, st.data);
  for (const d of diff.deletes ?? []) slot(d.col).dels.add(d.id);
  for (const [col, { sets, dels }] of byCol) {
    const list = Array.isArray(out[col]) ? (out[col] as Array<{ id: string }>) : [];
    const seen = new Set<string>();
    const next: unknown[] = [];
    for (const item of list) {
      if (dels.has(item.id)) continue;
      seen.add(item.id);
      next.push(sets.has(item.id) ? sets.get(item.id) : item);
    }
    for (const [id, data] of sets) if (!seen.has(id) && !dels.has(id)) next.push(data);
    out[col] = next;
  }
  if (diff.meta) {
    // (2) הבסיס תואם ⇒ ה-meta של היומן הוא המצב העדכני של הלשונית — מוחלף בשלמותו (בלי savedAt)
    const { savedAt: _ignored, ...meta } = diff.meta as Record<string, unknown>;
    Object.assign(out, meta);
  }
  return out as unknown as Db;
}

/* 🛟 P0-DATA E2 (7.11.2026): שער ריבוי-הלשוניות (#3) נשען על אירוע `storage` של localStorage — במשטר
 * IDB-בלבד אין כתיבת-LS ⇒ אין אירוע ⇒ לשונית ישנה דרסה בשקט עריכה של לשונית אחרת (p0-data-diag E2).
 * BroadcastChannel משחזר את אותו אות; המקבל מאמץ לפי אותם כללים (useApp startMultiTabGuard). */
let bc: BroadcastChannel | null = null;
let bcName = '';
function channel(): BroadcastChannel | null {
  if (typeof BroadcastChannel === 'undefined') return null;
  const name = 'maor-db:' + LS_KEY;
  if (!bc || bcName !== name) {
    try {
      bc?.close();
    } catch {
      /* סגור */
    }
    bc = new BroadcastChannel(name);
    bcName = name;
    // ביקורת-3 #3: עונים ל-ping של לשונית שנטענת — "אני חיה, אל תיגעי ביומן שלי"
    bc.addEventListener('message', (e: MessageEvent) => {
      const d = e.data as { t?: string } | null;
      if (d && d.t === 'ping') {
        try {
          bc?.postMessage({ t: 'pong', id: TAB_ID });
        } catch {
          /* סגור */
        }
      }
    });
  }
  return bc;
}
/** סגירת ערוץ-הלשונית (לשונית שנסגרת — ובבדיקות: הדמיית סגירה). */
export function closeTabChannel(): void {
  try {
    bc?.close();
  } catch {
    /* סגור */
  }
  bc = null;
  bcName = '';
}
function announceIdbSave(savedAt: string | undefined): void {
  try {
    channel()?.postMessage({ t: 'saved', savedAt: savedAt ?? '' });
  } catch {
    /* ערוץ לא זמין */
  }
}
/** מאזין לשמירות של לשוניות אחרות במשטר IDB-בלבד. מחזיר ביטול. */
export function onOtherTabIdbSave(cb: (savedAt: string) => void): () => void {
  const ch = channel();
  if (!ch) return () => {};
  const h = (e: MessageEvent) => {
    const d = e.data as { t?: string; savedAt?: string } | null;
    if (d && d.t === 'saved' && typeof d.savedAt === 'string') cb(d.savedAt);
  };
  ch.addEventListener('message', h);
  return () => ch.removeEventListener('message', h);
}
/** קריאת המסמך המאוחסן ב-IDB (גלוי) — לאימוץ אחרי שמירה של לשונית אחרת. מוצפן/פגום ⇒ null. */
export async function readStoredIdbPlainDb(): Promise<Db | null> {
  try {
    const raw = await (await getIdb()).get(IDB_STORE, 'current');
    if (!raw || isEncrypted(raw)) return null;
    const m = migrate(raw);
    if (m) storedBase = m; // אומץ מלשונית אחרת = זה מה שבאחסון
    return m;
  } catch {
    return null;
  }
}

let rescuedOnLoad = 0;
/** מספר היומנים שנשמרו כעותק-הצלה (לא הוחלו) בטעינה האחרונה — להודעה גלויה פעם אחת. */
export function takeRescuedJournals(): number {
  const n = rescuedOnLoad;
  rescuedOnLoad = 0;
  return n;
}

/* ביקורת-3 #2: עותק-ההצלה — תקרה כוללת + תפוגה, ונגיש לייצוא (הגדרות ← גיבוי ושחזור). */
const RESCUE_MAX_CHARS = 512_000;
const RESCUE_TTL_MS = 14 * 864e5;
interface RescueItem {
  savedAt: number;
  j: Journal;
}
function readRescue(now = Date.now()): RescueItem[] {
  try {
    const arr = JSON.parse(localStorage.getItem(rescueKey()) ?? '[]') as RescueItem[];
    return Array.isArray(arr) ? arr.filter((r) => r && r.j && now - (r.savedAt || 0) < RESCUE_TTL_MS) : [];
  } catch {
    return [];
  }
}
function writeRescue(items: RescueItem[]): boolean {
  let list = items.slice(-5);
  let json = JSON.stringify(list);
  while (list.length && json.length > RESCUE_MAX_CHARS) {
    list = list.slice(1); // הוותיק נדחק
    json = JSON.stringify(list);
  }
  try {
    if (list.length) localStorage.setItem(rescueKey(), json);
    else removeKey(rescueKey());
    return true;
  } catch {
    return false; // אין מקום — לא דוחקים כתיבות-LS אחרות
  }
}
/**
 * הוספת יומנים לעותק-ההצלה. ביקורת-4: יומן **יחיד** גדול מהתקרה לא נכנס — ולא דוחק את הוותיקים
 * (קודם: הלולאה רוקנה את כל הרשימה ומחקה את המפתח). מחזיר אילו נשמרו בפועל.
 */
function addToRescue(js: Journal[], now = Date.now()): Set<Journal> {
  const saved = new Set<Journal>();
  const fits = js.filter((j) => JSON.stringify({ savedAt: now, j }).length <= RESCUE_MAX_CHARS);
  if (!fits.length) return saved;
  const old = readRescue(now);
  let keep = old;
  const fresh = fits.map((j) => ({ savedAt: now, j }));
  // דוחקים רק ותיקים; החדשים נכנסים מהאחרון אחורה עד שהתקרה מתמלאת
  let chosen: RescueItem[] = [];
  for (let i = fresh.length - 1; i >= 0; i--) {
    const trial = [fresh[i], ...chosen];
    if (JSON.stringify(trial).length <= RESCUE_MAX_CHARS) chosen = trial;
  }
  while (keep.length && JSON.stringify([...keep, ...chosen]).length > RESCUE_MAX_CHARS) keep = keep.slice(1);
  if (!chosen.length) return saved;
  if (!writeRescue([...keep, ...chosen].slice(-5))) return saved;
  const written = new Set(readRescue(now).map((r) => r.j.at + '|' + r.j.base));
  for (const r of chosen) if (written.has(r.j.at + '|' + r.j.base)) saved.add(r.j);
  return saved;
}
let oversizedOnLoad = 0;
/** מספר הרשומות ביומנים שלא הוחלו וגם לא נכנסו לעותק-ההצלה (גדולים מדי) — להודעה גלויה. */
export function takeOversizedJournalRecords(): number {
  const n = oversizedOnLoad;
  oversizedOnLoad = 0;
  return n;
}

/** עותקי-ההצלה (בתוקף) — לייצוא ידני. מנקה פגי-תוקף בדרך. */
export function rescueJournals(): RescueItem[] {
  const live = readRescue();
  writeRescue(live);
  return live;
}

/* ביקורת-3 #3: לשונית חיה עונה ל-ping ⇒ יומן שלה לא נגנב בטעינת לשונית אחרת. מתה (נסגרה) — לא עונה. */
async function liveTabIds(waitMs = 150): Promise<Set<string>> {
  const ch = channel();
  const alive = new Set<string>();
  if (!ch) return alive;
  const h = (e: MessageEvent) => {
    const d = e.data as { t?: string; id?: string } | null;
    if (d && d.t === 'pong' && typeof d.id === 'string') alive.add(d.id);
  };
  ch.addEventListener('message', h);
  try {
    ch.postMessage({ t: 'ping' });
  } catch {
    /* ערוץ סגור */
  }
  await new Promise((r) => setTimeout(r, waitMs));
  ch.removeEventListener('message', h);
  return alive;
}

/**
 * (1) בטעינה: יומן אחד בלבד — האחרון שבסיסו == המסמך הנטען, **של לשונית שאינה חיה** — מוחל; יומנים של
 * לשוניות חיות לא נוגעים (הן ימשיכו לשמור בעצמן); כל השאר ⇒ עותק-הצלה, לא מוחלים.
 */
async function withExitJournal(db: Db): Promise<Db> {
  const keys = journalKeys().filter((k) => k !== journalKey());
  if (!keys.length) return db;
  const alive = await liveTabIds();
  const pre = journalPrefix();
  const mine = keys.filter((k) => !alive.has(k.slice(pre.length))); // יומנים של לשוניות שנסגרו
  if (!mine.length) return db;
  const js: Journal[] = [];
  const keyOf = new Map<Journal, string>();
  for (const k of mine) {
    try {
      const j = JSON.parse(localStorage.getItem(k) ?? 'null') as Journal | null;
      if (j && j.v === 2 && j.diff) {
        js.push(j);
        keyOf.set(j, k);
      }
    } catch {
      /* פגום ⇒ יימחק */
    }
  }
  const match = js.filter((j) => !!db.savedAt && j.base === db.savedAt).sort((x, y) => (y.at || 0) - (x.at || 0))[0];
  const rest = js.filter((j) => j !== match);
  const unsavedKeys = new Set<string>();
  if (rest.length) {
    const saved = addToRescue(rest);
    rescuedOnLoad += saved.size;
    for (const j of rest) {
      if (saved.has(j)) continue;
      oversizedOnLoad += (j.diff.sets?.length ?? 0) + (j.diff.deletes?.length ?? 0) || 1;
      const k = keyOf.get(j);
      if (k) unsavedKeys.add(k); // ביקורת-4: לא שומרים עותק ⇒ לא מוחקים את היומן
    }
  }
  let out = db;
  if (match) {
    const healed = migrate(applyDbDiff(db, match.diff));
    if (healed) {
      out = healed;
      migrateHealed = true; // init ⇒ scheduleSave ⇒ השמירה תכיל את היומן
    }
  }
  for (const k of mine) if (!unsavedKeys.has(k)) removeKey(k);
  if (out !== db) writeExitJournal(out); // רשת-ביטחון עד שהשמירה המרפאת תושלם
  return out;
}

/** טעינה: localStorage תחילה, נפילה ל-IndexedDB, ואז DB ריק. מזהה מעטפת מוצפנת. */
export async function loadDb(): Promise<LoadResult> {
  channel(); // 🛟 P0-DATA ביקורת-3 #3: הלשונית עונה ל-ping מרגע הטעינה (יומן של לשונית חיה לא נגנב)
  migrateHealed = false; // ⚠️ ביקורת (12.10): נלמד מחדש בטעינה זו — ראה takeMigrateHealed
  const raw = await readRaw();
  storedIsEnvelope = isEncrypted(raw); // ⚡ (12.10) נלמד פעם אחת — saveDb לא קורא עוד את ה-IDB לפני put
  if (isEncrypted(raw)) {
    // מוצפן — לא מפענחים כאן (אין קוד). מחזירים דגל; App יבקש קוד.
    envelope = raw;
    clearAllJournals(); // 🛟 P0-DATA (3): אין יומן גלוי לצד מסמך מוצפן
    return { db: emptyDb(), corrupt: false, encrypted: true };
  }
  const parsed = migrate(raw);
  if (parsed) {
    storedBase = parsed; // 🛟 P0-DATA: מה שבאחסון (לפני החלת-היומן)
    return { db: await withExitJournal(parsed), corrupt: false };
  }
  // ה-LS החזיר ערך תקין-JSON אך ש-migrate דחה (למשל '[]', ‏42, אובייקט ללא v,
  // או v גבוה מדי) → לפני שמכריזים פגום, מתייעצים עם העותק השני ב-IndexedDB.
  let idbRaw: unknown = null;
  try {
    idbRaw = await (await getIdb()).get(IDB_STORE, 'current');
  } catch {
    /* IDB חסום */
  }
  if (idbRaw && idbRaw !== raw) {
    if (isEncrypted(idbRaw)) {
      storedIsEnvelope = true;
      envelope = idbRaw as EncEnvelope;
      clearAllJournals(); // 🛟 P0-DATA (3)
      return { db: emptyDb(), corrupt: false, encrypted: true };
    }
    const idbParsed = migrate(idbRaw);
    if (idbParsed) {
      storedBase = idbParsed;
      return { db: await withExitJournal(idbParsed), corrupt: false };
    }
  }
  // לא-null אך לא תקין → פגום; שומרים עותק אם אפשר
  if (raw) {
    try {
      localStorage.setItem(LS_CORRUPT_KEY, JSON.stringify(raw));
    } catch {
      /* אין מקום */
    }
    return { db: emptyDb(), corrupt: true };
  }
  return { db: emptyDb(), corrupt: false };
}

/**
 * פענוח השמירה המוצפנת בעזרת קוד (סיסמה) או מפתח שחזור.
 * מצליח → קובע DEK+מעטפת בזיכרון ומחזיר את ה-Db. נכשל → null (קוד שגוי).
 */
export async function decryptAndLoad(secret: string, via: 'pass' | 'rec'): Promise<Db | null> {
  if (!envelope) return null;
  const key = await openDek(envelope, secret, via);
  if (!key) return null;
  try {
    const json = await decryptDb(envelope, key);
    migrateHealed = false; // ⚠️ ביקורת (12.10): ראה takeMigrateHealed
    const parsed = migrate(JSON.parse(json));
    if (!parsed) return null;
    dek = key;
    return parsed;
  } catch {
    return null;
  }
}

/**
 * ניקוי טבעת הצילומים היומיים. dailySnapshot כותב עותקי DB מלאים, ובמעבר בין
 * גלוי למוצפן (או להפך) נשארים בטבעת צילומים בעלי סיווג-הצפנה מעורב: הפעלת
 * הצפנה הייתה מותירה עד 30 צילומים גלויים קריאים ב-IndexedDB (משפחות, תורמים,
 * טלפונים), וכיבוי הצפנה מותיר צילומים מוצפנים שאין להם עוד DEK לפענוח.
 * צילומים אינם גיבוי אמיתי (ראה BackupSection) — מוחקים את כולם, כך שאין עותק
 * בסיווג הישן ששורד את החלפת מצב ההצפנה. עוטפים ב-try/catch: לא קריטי.
 */
async function purgeSnapshots(): Promise<void> {
  try {
    const d = await getIdb();
    for (const key of await d.getAllKeys(IDB_SNAPSHOTS)) {
      await d.delete(IDB_SNAPSHOTS, key);
    }
  } catch {
    /* לא קריטי — יש עוד שכבות */
  }
}

/** הפעלת הצפנה על DB קיים — מייצר מעטפת + מפתח שחזור, כותב, ומחזיר את המפתח. */
export async function beginEncryption(db: Db, password: string): Promise<string> {
  const recoveryKey = genRecoveryKey();
  const env = await encryptDb(JSON.stringify({ ...db, savedAt: new Date().toISOString() }), password, recoveryKey);
  const key = await openDek(env, password, 'pass');
  if (!key) throw new Error('כשל בהפעלת ההצפנה');
  dek = key;
  envelope = env;
  clearAllJournals(); // 🛟 P0-DATA (3): הפעלת-הצפנה ⇒ אין יומן גלוי ב-LS
  await writeEnvelope(env);
  // צילומים גלויים ישנים בטבעת ינגחו את ההצפנה — מנקים אותם.
  await purgeSnapshots();
  return recoveryKey;
}

/** כיבוי הצפנה — כותב את ה-DB כטקסט גלוי ומנקה את מצב ההצפנה. */
export async function stopEncryption(db: Db): Promise<void> {
  dek = null;
  envelope = null;
  // כיבוי מכוון — עוקפים את שער ה-multi-tab של saveDb (שאחרת היה מסרב לדרוס
  // את המעטפת המוצפנת בטקסט גלוי) כדי שהכיבוי אכן ייכתב.
  await saveDb(db, { plaintext: true }); // נכתב גלוי (אין DEK)
  try {
    // ודא שהעותק המוצפן הישן לא נשאר ב-IndexedDB
    await putCurrent({ ...db, savedAt: new Date().toISOString() }, null); // + מחיקת כותרת-המעטפת (ביקורת 12.10)
    storedIsEnvelope = false;
  } catch {
    /* לא קריטי */
  }
  // צילומים מוצפנים ישנים כבר לא ניתנים לפענוח (אין DEK) — מנקים לשם סימטריה.
  await purgeSnapshots();
}

/** החלפת סיסמה — מאמת ישן, עוטף מחדש את ה-DEK בסיסמה חדשה. false = ישן שגוי. */
export async function changeEncryptionPassword(oldPw: string, newPw: string): Promise<boolean> {
  if (!envelope || !dek) return false;
  const check = await openDek(envelope, oldPw, 'pass');
  if (!check) return false;
  const next = await rewrapPassword(envelope, dek, newPw);
  // ביקורת-עומק 2.9: כתיבה-שנכשלה (מכסה/IDB) החזירה true ⇒ הסיסמה "הוחלפה" רק בזיכרון;
  // אחרי רענון פתחה רק הישנה. עכשיו false אמיתי — והמעטפה-בזיכרון לא מוחלפת.
  if (!(await writeEnvelope(next))) return false;
  envelope = next;
  return true;
}

/** כתיבת מעטפת מוצפנת לשתי השכבות. */
async function writeEnvelope(env: EncEnvelope): Promise<boolean> {
  const json = JSON.stringify(env);
  let idbOk = false;
  const lsOk = lsWrite(json); // ⚡ (12.10) משטר-המכסה — מעטפת של מסמך-ענק לא תיכנס ל-LS ממילא
  try {
    await putCurrent(env, env); // + כותרת-המעטפת באותה טרנזקציה (ביקורת 12.10)
    idbOk = true;
    storedIsEnvelope = true;
    // LS נכשל אך IDB הצליח → מוחקים את העותק הישן ב-LS כדי ש-readRaw ייפול
    // לעותק הטרי ב-IndexedDB במקום להחזיר snapshot מיושן וקריא.
    if (!lsOk) {
      try {
        localStorage.removeItem(LS_KEY);
        lsHasDoc = false;
      } catch {
        /* חסום — אין מה לעשות */
      }
    }
  } catch {
    /* IndexedDB נכשל */
  }
  return lsOk || idbOk;
}

/**
 * שמירה לשתי השכבות. מחזיר false אם שתיהן נכשלו. מצפין אם ההצפנה פעילה.
 * opts.plaintext=true = כתיבה גלויה מכוונת (stopEncryption) שעוקפת את שער
 * ה-multi-tab למטה.
 */
export async function saveDb(db: Db, opts?: { plaintext?: boolean }): Promise<boolean> {
  const journalAtStart = journalVersion; // 🛟 P0-DATA (3)
  const doc: Db = { ...db, savedAt: new Date().toISOString() };
  // ⚡ (12.10): במשטר-IDB-בלבד וגלוי אין JSON.stringify כלל — ה-put עובד על האובייקט (structured
  // clone). המדידה: 50–800ms של stringify לכל עריכה אצל הלקוח האמיתי, רק כדי ש-setItem ייכשל.
  const encrypting = !!dek && !!envelope;
  const json: string | null = encrypting || !lsDropped ? JSON.stringify(doc) : null;
  // ⚠️ רב-טאבי: מצב ההצפנה (dek/envelope) הוא ברמת-מודול ולכן פרטי לכל טאב,
  // בלי סנכרון בין טאבים. לפני שדורסים את הערך המאוחסן, קוראים אותו מחדש:
  //  • טאב גלוי (dek==null) שרואה מעטפת מוצפנת = טאב אחר הפעיל הצפנה → אסור
  //    לדרוס אותה בטקסט גלוי (היה מדליף משפחות/טלפונים/תורמים בגלוי).
  //  • טאב מוצפן שהמעטפת בזיכרונו התיישנה (טאב אחר החליף סיסמה) → מאמצים את
  //    עטיפת-הסיסמה הטרייה מהמאוחסן, אחרת reencryptDb היה משחזר את הסיסמה הישנה.
  if (!opts?.plaintext) {
    // נחיל ב׳ (3.9): גשש-תחילית (readStoredEnvelope) במקום readRaw — אותה תוצאה, בלי parse מלא בכל שמירה
    const stored = await readStoredEnvelope();
    if (dek && envelope) {
      if (stored) {
        // wrapRec/saltRec זהים ⇒ אותו DEK (רק החלפת סיסמה) → מאמצים את עטיפת
        // הסיסמה הטרייה. שונים ⇒ הצפנה הופעלה מחדש עם DEK אחר בטאב אחר; ה-DEK
        // שבידינו מיושן וכתיבה תשחית — נמנעים מדריסה.
        if (stored.wrapRec === envelope.wrapRec && stored.saltRec === envelope.saltRec) {
          envelope = { ...envelope, saltPass: stored.saltPass, wrapPass: stored.wrapPass, iter: stored.iter };
        } else {
          return false;
        }
      }
      // stored גלוי/חסר → המעטפת שבזיכרון מוסמכת (למשל מיד אחרי beginEncryption)
    } else if (stored) {
      return false; // טאב גלוי מול מעטפת מוצפנת של טאב אחר — לא דורסים
    }
  }
  // הצפנה פעילה → כותבים מעטפת מוצפנת (אותו DEK, data מעודכן)
  const payload: string | null =
    dek && envelope ? JSON.stringify((envelope = await reencryptDb(envelope, dek, json!))) : json;
  const idbValue: unknown = dek && envelope ? envelope : doc;
  let ok = false;
  let idbOk = false;
  const lsSkipped = lsDropped; // ה-LS דולג במשטר-המכסה (לא נוסה בשמירה זו)
  let lsOk = payload !== null && lsWrite(payload);
  if (lsOk) ok = true;
  try {
    await putCurrent(idbValue, dek && envelope ? envelope : null); // + כותרת-המעטפת / מחיקתה (ביקורת 12.10)
    ok = true;
    idbOk = true;
    storedIsEnvelope = !!(dek && envelope); // ⚡ (12.10) מה שיש עכשיו ב-IDB — בלי לקרוא אותו
    storedBase = doc; // 🛟 P0-DATA: מה שמונח כעת באחסון
    rebaseJournalAfterSave(journalAtStart); // (3) מכוסה ⇒ נמחק; נרשם בזמן-הטיסה ⇒ מבוסס-מחדש מול doc
    if (lsSkipped || !lsOk) announceIdbSave(doc.savedAt); // 🛟 P0-DATA E2: אין אירוע-storage במשטר IDB-בלבד
    // LS נכשל (מכסה מלאה) אך IDB הצליח → מוחקים את העותק הישן ב-LS. אחרת
    // readRaw היה מחזיר את ה-snapshot הקריא שקדם למכסה, וכל עריכה שנשמרה
    // רק ל-IndexedDB לאחר מכן הייתה נעלמת בטעינה הבאה (איבוד נתונים שקט).
    if (!lsOk) {
      try {
        localStorage.removeItem(LS_KEY);
        lsHasDoc = false;
      } catch {
        /* חסום — אין מה לעשות */
      }
    }
  } catch {
    /* IndexedDB נכשל */
  }
  // ⚠️ ביקורת (12.10): שתי השכבות נכשלו במשטר-IDB-בלבד (IDB חסום — Safari פרטי) ⇒ ניסיון-אחרון
  // ישיר ב-LS, גם במחיר stringify (המסמך אולי הצטמצם מאז הזריקה; LS הוא העותק היחיד). עד היום
  // (origin/main) setItem נוסה בכל שמירה ⇒ ספק-יחיד-LS מעולם לא איבד שמירה בגלל הסף/הזיכרון.
  if (!ok && lsSkipped) {
    try {
      localStorage.setItem(LS_KEY, payload ?? JSON.stringify(doc));
      lsHasDoc = true;
      ok = lsOk = true;
      lsDropped = false; // נכנס ⇒ LS שוב שכבה חיה (השמירות הבאות ינסו כמו היום)
    } catch {
      /* באמת לא נכנס */
    }
  }
  // מעקב שכבת-הגיבוי: LS נכתב אך IDB נכשל = אין עותק שני (Safari פרטי / IDB חסום).
  if (lsOk && !idbOk) idbBackupMissing = true;
  else if (idbOk) idbBackupMissing = false;
  return ok;
}

/** האם שכבת הגיבוי (IndexedDB) חסרה בשמירה האחרונה — לאזהרה חד-פעמית ב-UI. */
export function isIdbBackupMissing(): boolean {
  return idbBackupMissing;
}

/**
 * שמירה סינכרונית ומיטבית ביציאה (pagehide/visibility hidden), לפני ש-debounce
 * של scheduleSave הספיק לירות. גלוי בלבד — הצפנה אינה אפשרית סינכרונית, ואז
 * נופלים ל-saveDb האסינכרוני (best-effort). כמו saveDb, לא דורסים מעטפת מוצפנת
 * של טאב אחר בטקסט גלוי.
 */
export function flushSaveSync(db: Db): void {
  if (isCryptoActive()) {
    void saveDb(db);
    return;
  }
  // ⚡ (12.10): במשטר-IDB-בלבד אין כתיבה סינכרונית אפשרית (IDB אסינכרוני) — stringify של 34MB
  // ב-pagehide רק כדי ש-setItem ייכשל שוב נחסך; במקומו כתיבה-מיטבית אסינכרונית כמו בנתיב-המוצפן.
  if (lsDropped) {
    writeExitJournal(db); // 🛟 P0-DATA: סינכרוני — שורד פריקה גם כשה-put הבא מבוטל
    void saveDb(db);
    return;
  }
  try {
    const cur = localStorage.getItem(LS_KEY);
    // נחיל ב׳ (3.9): גשש-תחילית לפני parse מלא (pagehide — כל מילישנייה חשובה); זהות: ראה ENC_PROBE
    if (cur && ENC_PROBE.test(cur) && isEncrypted(JSON.parse(cur))) return; // טאב אחר הצפין — לא לדרוס גלוי
  } catch {
    /* JSON פגום — ממשיכים לכתיבה */
  }
  // 🛟 P0-DATA: יציאה ראשונה בסשן במסמך-ענק — היומן נכתב **לפני** ה-stringify של 34MB (שנמשך מעבר לחלון
  // הפריקה ונקטע); כשאין מסמך ב-LS בלבד (lsHasDoc), כך שמסמך-קטן רגיל לא נוגע ביומן.
  writeExitJournal(db);
  // ⚡ (12.10) אותו משטר-מכסה כמו saveDb: כישלון/חריגה-מהסף כאן נלמדים לשאר הסשן
  if (!lsWrite(JSON.stringify({ ...db, savedAt: new Date().toISOString() }))) void saveDb(db);
}

/** צילום יומי ל-IndexedDB — טבעת של SNAPSHOT_KEEP ימים. מוצפן אם ההצפנה פעילה. */
export async function dailySnapshot(db: Db): Promise<void> {
  try {
    const d = await getIdb();
    const key = isoLocal(new Date());
    const doc = { ...db, savedAt: new Date().toISOString() };
    // הצפנה פעילה → הצילום נשמר מוצפן, אחרת נדלוף נתונים גלויים ב-IndexedDB
    const value: unknown = dek && envelope ? await reencryptDb(envelope, dek, JSON.stringify(doc)) : doc;
    await d.put(IDB_SNAPSHOTS, value, key);
    const keys = (await d.getAllKeys(IDB_SNAPSHOTS)).sort();
    while (keys.length > SNAPSHOT_KEEP) {
      await d.delete(IDB_SNAPSHOTS, keys.shift()!);
    }
  } catch {
    /* לא קריטי — יש עוד שכבות */
  }
}

/**
 * ⚡ (12.10.2026) הרצה ב-idle **וכשהטאב גלוי**: requestIdleCallback (עם timeout — מובטח לרוץ),
 * נפילה ל-setTimeout בדפדפן בלי rIC (Safari); טאב מוסתר בטעינה ⇒ ממתינים ל-visibilitychange
 * הראשון לגלוי ורק אז מתזמנים. הכול חד-פעמי. (בלי window/document — מיד.)
 */
export function runWhenIdleVisible(fn: () => void, timeoutMs: number): void {
  const w = typeof window !== 'undefined'
    ? (window as Window & { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number })
    : null;
  const doc = typeof document !== 'undefined' ? document : null;
  const go = () => {
    if (w && typeof w.requestIdleCallback === 'function') w.requestIdleCallback(fn, { timeout: timeoutMs });
    else setTimeout(fn, w ? Math.min(timeoutMs, 3000) : 0);
  };
  if (doc && doc.visibilityState === 'hidden') {
    const onVis = () => {
      if (doc.visibilityState !== 'visible') return;
      doc.removeEventListener('visibilitychange', onVis);
      go();
    };
    doc.addEventListener('visibilitychange', onVis);
    return;
  }
  go();
}

/**
 * ⚡ (12.10) הרצה ב-idle **בלי** תנאי-גלוי: rIC עם timeout (מובטח לרוץ), נפילה ל-setTimeout.
 * ⚠️ ביקורת (12.10): הצילום-היומי חייב להיכתב גם בטאב שנטען מוסתר (שחזור-סשן/לינק-ברקע) — עד היום
 * נכתב מיד בטעינה בלי קשר לגלוי; המתנה-ל-visible השאירה חור בטבעת-30-הימים. ה-structured-clone
 * בטאב מוסתר לא מפריע לאיש. (תנאי-הגלוי נשאר רק להודעה למשתמש — runWhenIdleVisible.)
 */
export function runWhenIdle(fn: () => void, timeoutMs: number): void {
  const w = typeof window !== 'undefined'
    ? (window as Window & { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number })
    : null;
  if (w && typeof w.requestIdleCallback === 'function') w.requestIdleCallback(fn, { timeout: timeoutMs });
  else setTimeout(fn, w ? Math.min(timeoutMs, 3000) : 0);
}

/**
 * ⚡ (12.10) הצילום היומי — נדחה ל-idle במקום מיד אחרי הציור הראשון: המדידה אצל הלקוח
 * האמיתי — dailySnapshot עשה structured-clone של 34MB ל-IDB בזמן שהמשתמש מחכה לבית (טעינה
 * 3.3s CPU / 6s קיר). getDb נקרא רק ברגע הריצה ⇒ הצילום משקף את המצב-החי דאז (לא ישן יותר).
 * עדיין מובטח פעם ביום (rIC עם timeout של 10s; מפתח-היום ב-dailySnapshot לא השתנה), וגם בטאב מוסתר.
 */
export function scheduleDailySnapshot(getDb: () => Db): void {
  runWhenIdle(() => void dailySnapshot(getDb()), 10_000);
}

export async function listSnapshots(): Promise<string[]> {
  try {
    const d = await getIdb();
    return (await d.getAllKeys(IDB_SNAPSHOTS)).map(String).sort().reverse();
  } catch {
    return [];
  }
}

export async function loadSnapshot(key: string): Promise<Db | null> {
  try {
    const raw = await (await getIdb()).get(IDB_SNAPSHOTS, key);
    // צילום מוצפן — מפענחים עם ה-DEK הפעיל (המשתמש כבר מחובר)
    if (isEncrypted(raw)) {
      if (!dek) return null;
      return migrate(JSON.parse(await decryptDb(raw, dek)));
    }
    return migrate(raw);
  } catch {
    return null;
  }
}

/**
 * תוכן קובץ-הגיבוי (טהור-יחסית — בלי DOM): JSON **מרווח** (JSON.stringify(doc, null, 1)) — ביט-זהה
 * לקובץ ההיסטורי. מוצפן אם ההצפנה פעילה.
 * ⚡ ידע (12.10.2026): אצל הלקוח האמיתי (16,000 תורמים) הקובץ המרווח הוא 123MB (קומפקטי: 34MB),
 * וגיבוי-סוף-היום האוטומטי הקפיא את הממשק 30.9s באמצע עבודה. ⚠️ ביקורת (12.10): שינוי-הפורמט
 * = קובץ אחר למשתמש (ייצוא-ידני, רשתות-הביטחון-לענן, סוף-היום) ⇒ **לא שונה** בלי הכרעת-בעלים;
 * הפורמט הקומפקטי זמין כ-opt-in (`compact`) ואינו מחובר. הריצה האוטומטית נדחתה ל-idle (App).
 */
export async function backupFileContent(db: Db, opts?: { compact?: boolean }): Promise<string> {
  const doc = { ...db, savedAt: new Date().toISOString() };
  const ser = (v: unknown): string => (opts?.compact ? JSON.stringify(v) : JSON.stringify(v, null, 1));
  // הצפנה פעילה → הגיבוי יורד מוצפן (שחזור ידרוש סיסמה/מפתח שחזור)
  return dek && envelope ? ser((envelope = await reencryptDb(envelope, dek, JSON.stringify(doc)))) : ser(doc);
}

/** ייצוא קובץ גיבוי JSON (הורדה בדפדפן). מוצפן אם ההצפנה פעילה. */
export async function exportBackupFile(db: Db): Promise<void> {
  const content = await backupFileContent(db);
  const blob = new Blob([content], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  const enc = dek ? '-encrypted' : '';
  a.download = `maor-backup${enc}-${isoLocal(new Date())}.json`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

/** האם טקסט הגיבוי הוא מעטפת מוצפנת (שחזורו דורש סיסמה/מפתח שחזור). */
export function isEncryptedBackup(text: string): boolean {
  try {
    return isEncrypted(JSON.parse(text));
  } catch {
    return false;
  }
}

/** ייבוא קובץ גיבוי גלוי — מחזיר DB תקין או זורק שגיאה בעברית. */
export function parseBackupFile(text: string): Db {
  let raw: unknown;
  try {
    raw = JSON.parse(text);
  } catch {
    throw new Error('הקובץ אינו JSON תקין');
  }
  if (isEncrypted(raw)) {
    throw new Error('זהו קובץ גיבוי מוצפן — יש לשחזר אותו דרך "שחזור גיבוי מוצפן" עם הסיסמה או מפתח השחזור');
  }
  const db = migrate(raw);
  if (!db) throw new Error('הקובץ אינו קובץ גיבוי של מאור החסד (או גרסה חדשה מדי)');
  return db;
}

/**
 * ייבוא קובץ גיבוי מוצפן עם סיסמה/מפתח שחזור.
 * null = הסוד שגוי (openDek נכשל) → המסך יציע לנסות מפתח שחזור.
 * זריקה = הסוד נכון אך התוכן המפוענח פגום או מגרסה חדשה מדי → אין טעם לנסות
 * מפתח שחזור; המסך מציג את הודעת השגיאה כפי שהיא (במקום "סיסמה שגויה").
 */
export async function decryptBackupFile(text: string, secret: string, via: 'pass' | 'rec'): Promise<Db | null> {
  let raw: unknown;
  try {
    raw = JSON.parse(text);
  } catch {
    return null;
  }
  if (!isEncrypted(raw)) return null;
  const key = await openDek(raw, secret, via);
  if (!key) return null; // סוד שגוי — הבחנה שנשמרת עבור זרימת ה-fallback במסך
  // מכאן הסוד נכון: כישלון פענוח/JSON/מיגרציה = קובץ פגום/חדש מדי, לא סוד שגוי.
  let json: string;
  try {
    json = await decryptDb(raw, key);
  } catch {
    throw new Error('הקובץ המוצפן פוענח אך תוכנו פגום — לא ניתן לשחזר ממנו');
  }
  let parsed: Db | null;
  try {
    parsed = migrate(JSON.parse(json));
  } catch {
    throw new Error('הקובץ המוצפן פוענח אך תוכנו פגום — לא ניתן לשחזר ממנו');
  }
  if (!parsed) throw new Error('הקובץ אינו קובץ גיבוי של מאור החסד (או גרסה חדשה מדי)');
  return parsed;
}
