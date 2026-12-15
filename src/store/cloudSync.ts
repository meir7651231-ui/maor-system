/**
 * הדבק בין ה-store לענן — מתוזמר כולו מ-useApp (בטעינה דינמית, רק כשלארגון
 * יש config.firebase):
 *
 * 1. בהתחברות: pullAll(). ענן ריק + נתונים מקומיים → העלאה מלאה (הגירה
 *    ראשונה). ענן עם נתונים → החלפת ה-DB המקומי (שכבות ההתמדה המקומיות
 *    ממשיכות לכתוב כרגיל — הענן הוא שכבה נוספת, לא תחליף).
 * 2. subscribeAll → מיזוג שינויים מרוחקים לתוך ה-store, בלי לייצר הד-דחיפה
 *    (דגל applyingRemote + נתיב setDbFromRemote שלא קורא ל-cloudOnDbChange).
 * 3. cloudOnDbChange(prev, next) — נקרא מנתיב setDb של ה-store, debounce
 *    800ms, מחשב diffDb ודוחף. תור לא-מקוון מנוהל ע"י Firestore עצמו.
 */
import { allNestedIds, ownSeqFloor } from '../lib/dupIds';
import { AUTO_COMPAT_TRIED_KEY, compatModeOn, planAutoCompat, setCompatMode } from '../lib/fsCompat';
import { deviceTag } from '../lib/ids';
import { mergeDonationsPreserving } from '../lib/cloud-merge';
import { mergeDelLogs, type AuditEntry, type Db } from '../types/domain';
import { diffDb, emptyDiff, ENTITY_COLLECTIONS, fullDbDiff, stripSupporterDonations, type DbDiff } from '../lib/cloud-diff';
import { applyEntityPartial, applyMetaPartial } from '../lib/cloud-merge';
import { auditWriterEmail, cloudMarkKey, deltaCapable, donationSplitActive, lastPullInfo, pullAll, pullAuditRing, pushAuditRing, pushDiff, pushDonations, subscribeAll, supEnforceActive, type RemotePartial } from '../lib/cloud';
import { addDirty, deltaSince, dirtyDiff, dirtyKeysOf, isMark, newTombs, nextMark, parseDirty, planPullMode, removeDirty, type DirtyKey } from '../lib/deltaSync';
import { donationPartitionDiff } from '../lib/donationPartition';
import { supKeyMapOf } from '../lib/supporterPartition';

/**
 * מסלול-B — דחיפה מפוצלת-מודעת. במצב-כבוי: pushDiff רגיל (ביט-זהה). במצב-פיצול:
 * מסמכי-התומך בלי donations (עוברים לאוסף-הנפרד) + דחיפת diff-אוסף-התרומות.
 * מטפל בעצמו ב-diff ריק (כולל מקרה שרק ייעוד-תרומה השתנה ⇒ diff-ישויות ריק).
 */
async function pushSplitAware(prevSups: Db['supporters'], nextSups: Db['supporters'], diff: DbDiff): Promise<void> {
  // אכיפת-נתונים (dormant): מפת spId→skey לגזירת מפתח-אירוע בדחיפה. כבוי ⇒ מפה
  // ריקה, ו-pushDiff לא מזריק skey (ביט-זהה). נבנית מהתומכים-שאחרי-השינוי.
  const supKeyMap = supEnforceActive() ? supKeyMapOf(nextSups) : new Map<string, string>();
  if (!donationSplitActive()) {
    if (!emptyDiff(diff)) await pushDiff(diff, cloudDek, supKeyMap);
  } else {
    const stripped = stripSupporterDonations(diff);
    if (!emptyDiff(stripped)) await pushDiff(stripped, cloudDek, supKeyMap);
    const dd = donationPartitionDiff(prevSups, nextSups);
    if (dd.sets.length || dd.deletes.length) await pushDonations(dd, cloudDek);
  }
  // לוג-מנהל מסונכרן: כשאכיפה דלוקה והלוג השתנה (רוכב על diff.meta), דוחפים את
  // טבעת-הפעולות **של המחובר-בלבד** (who===email שלו) למסמכו auditlog/{uid}.
  const audit = (diff.meta as { audit?: AuditEntry[] } | null | undefined)?.audit;
  if (supEnforceActive() && Array.isArray(audit)) {
    const mine = audit.filter((e) => (e.who ?? '').trim().toLowerCase() === auditWriterEmail());
    await pushAuditRing(mine, cloudDek);
  }
}

// מפתח-הצפנת-הענן (opt-in) — null עד שהמשתמש מפעיל הצפנה ומזין סיסמה. כל עוד
// null, כל קריאות הענן זהות-בייט להיום (ratchet ב-cloud.ts). האחסון בזיכרון בלבד.
let cloudDek: CryptoKey | null = null;
export function setCloudDek(dek: CryptoKey | null): void {
  cloudDek = dek;
}
export function getCloudDek(): CryptoKey | null {
  return cloudDek;
}

// יצוא-מחדש של שכבת ה-auth — ל-useApp יש import דינמי אחד בלבד (המודול הזה)
export { changePassword, encryptExistingCloud, fetchIncomingPayments, fetchOutboxIssues, retryOutboxItem, fetchNedarimDonors, fetchProviderRows, initCloud, markIncomingPayment, pullNedarim, pullSola, migrateDonationsToCollection, migrateSupportersToKeyed, readCloudEnvelope, resetPassword, setAllowedPurposes, setAuditContext, setCloudScope, setDonationSplit, setSupEnforce, signIn, signOutCloud, signUp, supEnforceActive, watchAuth, watchIncomingPayments, writeCloudEnvelope, writeMailOutbox, writeSmsOutbox } from '../lib/cloud';
export type { CloudUser, IncomingPayment, NedarimDonor, OutboxIssue } from '../lib/cloud';
// קונפיג-בענן (CLOUD2 ענן 2) — נטען עם מודול הענן, לא עם ה-bundle הראשי
export { deleteOrgCompletely, deleteOrgRequest, deleteOrgJoinRequest, deleteOrgMemberConfig, fetchAllOrgs, fetchOrgCloudConfig, fetchOrgJoinRequests, fetchOrgLeads, fetchOrgRequests, findMemberOrgSlugs, patchOrgCloudConfig, watchOrgCloudConfig, watchPlatformInbox, writeOrgCloudConfig, writeOrgCloudDoc, writeOrgJoinRequest, writeOrgLead, writeOrgRequest } from '../lib/cloudConfig';
export type { ConfigWriteMeta, EmployeeOverride, OrgCloudDoc, OrgJoinRequestDoc, OrgLeadDoc, OrgRequestDoc } from '../lib/cloudConfig';
// 💬 צ׳אט-תמיכה חי (17.8) — onSnapshot אמיתי, נטען עם מודול-הענן
export { sendSupportMessage, sendSupportReply, watchSupportMessages, watchSupportThreadMeta, watchAllSupportThreads, markSupportRead } from '../lib/cloudConfig';
// 💬 צ׳אט-צוות תוך-ארגוני (17.8)
export { sendTeamMessage, watchTeamMessages } from '../lib/cloudConfig';
export { refreshEmailVerified, resendEmailVerification } from '../lib/cloud';
export { createPublicSite, fetchPublicSiteDoc, savePublicSite, setPublicSiteEditors, type PublicSiteDoc } from '../lib/cloudConfig';

export type CloudStatus = 'idle' | 'connecting' | 'pending' | 'synced' | 'error';

// 🔵 חיווי-"ממתין" (ביקורת-האמון 24.8): בזמן ה-debounce והדחיפה הסטטוס נשאר
// 'synced' — למשתמש לא היה שום סימן שיש שינויים שטרם הגיעו לענן. המטמון
// מאפשר לעבור ל-'pending' פעם-אחת-לצבר בלי הצפת-רינדורים.
let statusCache: CloudStatus = 'idle';
function setStat(h: CloudSyncHooks | null, s: CloudStatus): void {
  statusCache = s;
  h?.setStatus(s);
}

export interface CloudSyncHooks {
  getDb: () => Db;
  /** החלפת ה-DB ב-store + שמירה מקומית — בלי להפעיל דחיפת ענן חוזרת. */
  setDbFromRemote: (db: Db) => void;
  toast: (text: string) => void;
  setStatus: (status: CloudStatus) => void;
  /** שגיאת-סנכרון אחרונה לתצוגה בממשק (null = אין) — בקשת-שטח 25.8. */
  setLastError?: (msg: string | null) => void;
}

let hooks: CloudSyncHooks | null = null;
let active = false;
// 📛 שגיאה אחרונה של הסנכרון (בקשת-שטח 25.8 — "נהיה אדום, לא ברור למה").
// הודעת-טקסט לצריכה בממשק; null = אין שגיאה פעילה.
let lastError: string | null = null;

/** מפרש שגיאת-Firestore/רשת להודעה קצרה + סימון האם היא קבועה (permission-denied). */
function describeErr(e: unknown): { msg: string; perm: boolean } {
  const err = e as { code?: string; message?: string } | undefined;
  const code = String(err?.code ?? '');
  const raw = String(err?.message ?? e ?? '');
  const perm = code === 'permission-denied' || /permission[- ]denied/i.test(raw);
  const map: Record<string, string> = {
    'permission-denied': 'הרשאה חסרה (Rules)',
    unauthenticated: 'ההתחברות פגה — כניסה מחדש',
    unavailable: 'ענן זמנית לא-זמין',
    'failed-precondition': 'תקלת-קדם בענן',
    'resource-exhausted': 'מכסת-הענן מוצתה — נסי שוב מאוחר יותר',
    // נחיל ב׳ (3.9): מסמך >1MB (גלריית-תמונות) / שדה-פגום — Firestore דוחה; retry לא יעזור
    'invalid-argument': 'מסמך גדול/פגום בענן — לא ניתן לדחוף',
  };
  const msg = map[code] || raw.slice(0, 120) || 'שגיאה לא-ידועה';
  return { msg, perm };
}

/** השגיאה האחרונה של הסנכרון (לתצוגה בממשק). null = אין שגיאה. */
export function getSyncLastError(): string | null { return lastError; }

/** ⚡ ניסיון-חוזר מיידי (בלי להמתין ל-5 שניות של ה-backoff). */
export function retrySyncNow(): void {
  if (!active) return;
  clearTimeout(pushTimer);
  if (pushBase && pushLatest) void flushPush();
}
/** דגל הד: true בזמן החלת שינוי מרוחק — cloudOnDbChange מדלג. */
let applyingRemote = false;
let unsubAll: (() => void) | null = null;

let pushTimer: ReturnType<typeof setTimeout> | undefined;
let pushBase: Db | null = null;
let pushLatest: Db | null = null;
// נחיל ב׳ (3.9): רצף-כשלונות-דחיפה — backoff מעריכי (5s→5min) + טוסט פעם-לרצף (במקום כל 5 שניות לנצח).
let pushFails = 0;

const PUSH_DEBOUNCE_MS = 800;

function withRemoteFlag(fn: () => void): void {
  // 🐛 נחיל-9×9 (13.8): שמירה/שחזור של הערך הקודם (במקום =false קשיח) — כדי
  // שקינון תחת cloudReplaceNow (שמדליק applyingRemote) לא ינקה את הדגל באמצע.
  const prev = applyingRemote;
  applyingRemote = true;
  try {
    fn();
  } finally {
    applyingRemote = prev;
  }
}

function onRemote(partial: RemotePartial): void {
  const h = hooks;
  if (!h || !active) return;
  // 🐛 נחיל-9×9 (13.8): במהלך כתיבה-סמכותית (cloudReplaceNow: reset/restore)
  // applyingRemote=true — snapshot מרוחק שמגיע תוך-כדי הוא מרוץ ומחיה נמחקים; מדלגים.
  if (applyingRemote) return;
  const db = h.getDb();
  let next =
    'meta' in partial
      ? applyMetaPartial(db, partial.meta)
      : applyEntityPartial(db, partial.col, partial.docs);
  // ⚡ דלתא: המאזינים לא רואים מחיקה של רשומה ישנה ⇒ מצבות חדשות שהגיעו ב-meta מורידות אותה גם כאן.
  if ('meta' in partial && deltaLive) {
    const tombs = newTombs(db.delLog, next.delLog);
    if (tombs.length) {
      const byCol = new Map<string, Set<string>>();
      for (const t of tombs) (byCol.get(t.col) ?? byCol.set(t.col, new Set()).get(t.col)!).add(t.id);
      const patch: Record<string, unknown> = {};
      for (const [col, ids] of byCol) {
        if (!(ENTITY_COLLECTIONS as readonly string[]).includes(col)) continue;
        const list = next[col as keyof Db] as unknown as Array<{ id: string }>;
        const kept = list.filter((x) => !ids.has(x.id));
        if (kept.length !== list.length) patch[col] = kept;
      }
      if (Object.keys(patch).length) next = { ...next, ...patch } as Db;
    }
  }
  if (next === db) return;
  // 🧬 (13.12.2026): רשומות שהגיעו מהענן עשויות לשאת מזהים שהמכשיר הזה כבר הנפיק מעל המונה המקומי (כשה-meta
  // לא נטען) — מרימים את seq מעליהם, אחרת nextId יחזור עליהם ("תאומים" שנערכים יחד).
  if (!('meta' in partial)) {
    const floor = ownSeqFloor(allNestedIds({ [partial.col]: partial.docs.filter((d) => !d.deleted).map((d) => ({ ...(d.data as Record<string, unknown>), id: d.id })) }), deviceTag());
    if (floor > next.seq) next = { ...next, seq: floor };
  }
  withRemoteFlag(() => h.setDbFromRemote(next));
}

export const AUTO_COMPAT_MS = 25000;
let cancelCompatWatch: () => void = () => undefined;

/* ── ⚡ טעינת-שינויים-בלבד (15.12.2026, deltaSync) — פעיל רק במצב-תאימות (מכשירים מאחורי סינון) ── */
/** המאזינים החיים רצים בדלתא ⇒ מחיקות מגיעות ממצבות ה-meta (לא מ-'removed'). */
let deltaLive = false;
const DIRTY_BASE = 'maor_sync_dirty:';
/** מעקב "נכתב-מקומית-ולא-אושר" — רק במצב-תאימות (שם אין תור-כתיבה מתמיד ב-SDK שישרוד רענון). */
function trackDirty(): boolean {
  return compatModeOn() && cloudMarkKey() !== '';
}
function readDirtyList(): DirtyKey[] {
  try { return parseDirty(localStorage.getItem(DIRTY_BASE + cloudMarkKey())); } catch { return []; }
}
function writeDirtyList(v: DirtyKey[]): void {
  try {
    if (v.length) localStorage.setItem(DIRTY_BASE + cloudMarkKey(), JSON.stringify(v));
    else localStorage.removeItem(DIRTY_BASE + cloudMarkKey());
  } catch { /* אחסון חסום — לא חוסם סנכרון */ }
}
/** עוטף דחיפה: מסמן לפני, מנקה רק אחרי אישור-שרת. כשל ⇒ נשאר מסומן ויידחף בלחיצת-היד הבאה. */
async function withDirty(diff: DbDiff, push: () => Promise<void>): Promise<void> {
  if (!trackDirty()) return push();
  const keys = dirtyKeysOf(diff);
  writeDirtyList(addDirty(readDirtyList(), keys));
  await push();
  writeDirtyList(removeDirty(readDirtyList(), keys));
}

/** טיימר מצב-תאימות-אוטומטי; מחזיר ביטול. ניסיון אחד לכל מכשיר (planAutoCompat). */
function armAutoCompat(): () => void {
  let t: ReturnType<typeof setTimeout> | null = null;
  try {
    if (planAutoCompat(compatModeOn(), localStorage.getItem(AUTO_COMPAT_TRIED_KEY)) === 'arm') {
      t = setTimeout(() => {
        try { localStorage.setItem(AUTO_COMPAT_TRIED_KEY, new Date().toISOString()); } catch { /* חסום */ }
        setCompatMode(true);
        location.reload();
      }, AUTO_COMPAT_MS);
    }
  } catch { /* בלי DOM/אחסון — אין מה לחמש */ }
  return () => { if (t) clearTimeout(t); t = null; };
}

/**
 * הפעלת הסנכרון אחרי התחברות מוצלחת. כל כשל → טוסט + status 'error',
 * והעבודה המקומית ממשיכה כרגיל.
 */
export async function startCloudSync(h: CloudSyncHooks): Promise<void> {
  hooks = h;
  setStat(h, 'connecting');
  // 🛜 (14.12.2026) מצב-תאימות אוטומטי: סינון-אינטרנט תוקע את הערוץ-החי ⇒ המשיכה הראשונית לא מסתיימת לעולם.
  // לא מסתיימת תוך AUTO_COMPAT_MS והמצב כבוי ⇒ מדליקים פעם אחת ומרעננים (בלי לבקש מהמשתמש ללחוץ בכל מחשב).
  // מכשיר שמתחבר רגיל ⇒ הטיימר מבוטל, אפס-השפעה.
  cancelCompatWatch();
  const compatWatch = armAutoCompat();
  cancelCompatWatch = compatWatch;
  // ⚡ דלתא (15.12): מכשיר במצב-תאימות עם סימן תקף ⇒ מושכים רק מה שהשתנה (בדיקת-ספירה מהשרת לכל אוסף).
  const markKey = cloudMarkKey();
  const eligible = compatModeOn() && deltaCapable() && markKey !== '';
  const local0 = h.getDb();
  const pullMode = planPullMode({ eligible, mark: local0.syncMark, key: markKey, now: Date.now() });
  let liveSince: number | undefined;
  try {
    const cloudDb = await pullAll(cloudDek, compatWatch, pullMode === 'delta' && isMark(local0.syncMark) ? { local: local0, since: deltaSince(local0.syncMark) } : undefined);
    compatWatch();
    // לוג-מנהל מסונכרן: כשאכיפה דלוקה, הלוג לא רוכב על meta — מנהל/מייל-על ממזג
    // את כל טבעות-auditlog; עובד/ת ⇒ null (בלי גישה, נשאר עם הלוג המקומי).
    if (cloudDb && supEnforceActive()) {
      const ring = await pullAuditRing(cloudDek);
      if (ring) cloudDb.audit = ring;
    }
    // אם stopCloudSync רץ במקביל (יציאה/פקיעת טוקן במהלך ה-pull) hooks כבר אופס —
    // אין להמשיך ולהפעיל מחדש סנכרון לחשבון שיצא.
    if (hooks !== h) return;
    const local = h.getDb();
    // המצב שהענן מחזיק אחרי לחיצת-היד — בסיס לדחיפת-ההשלמה (#2 למטה).
    let syncedBaseline: Db = local;
    if (cloudDb === null) {
      // פרויקט ענן ריק — הגירה ראשונה: מעלים את כל הנתונים המקומיים
      if (ENTITY_COLLECTIONS.some((c) => local[c].length)) {
        await pushSplitAware([], local.supporters, fullDbDiff(local));
        h.toast('הנתונים הועלו לענן ✓');
      }
    } else {
      // בענן יש נתונים — הם האמת בקונפליקט, אך רשומות מקומיות-בלבד (עבודה
      // לא-מקוונת לפני החיבור הראשון) אסור שיידרסו. מאחדים לפי id: הענן מנצח
      // בהתנגשות, והתוספות המקומיות נשמרות ונדחפות לענן. בלי זה, כל עבודה
      // מקומית שקדמה לחיבור הראשון נמחקת בשקט.
      const merged: Db = { ...cloudDb };
      // 🪦 ביקורת-האמון 24.8: id-מקומי שחסר בענן היה תמיד "תוספת" ונדחף חזרה —
      // גם כשנמחק בענן בזמן שהמכשיר הזה היה אופליין (תחיית-מתים). המצבות
      // (delLog, איחוד מקומי+ענן) מבדילות: יש-מצבה ⇒ המחיקה גוברת והרשומה
      // יורדת גם כאן; אין-מצבה ⇒ תוספת-אופליין אמיתית שנשמרת ונדחפת.
      const tombs = new Set(mergeDelLogs(local.delLog, cloudDb.delLog).map((e) => e.col + '|' + e.id));
      merged.delLog = mergeDelLogs(local.delLog, cloudDb.delLog);
      for (const col of ENTITY_COLLECTIONS) {
        const localList = local[col] as Array<{ id: string }>;
        const localById = new Map(localList.map((x) => [x.id, x]));
        const localIds = new Set(localList.map((x) => x.id));
        // ביקורת-עומק 2.9 (א): מצבה-מקומית על רשומה שעדיין בענן (המחיקה טרם נדחפה) ⇒
        // המחיקה גוברת — לא מחיים אותה מהענן. (ב): id בשני הצדדים ⇒ **איחוד-לפי-rid**
        // (תרומה/תשלום שנרשמו בזמן שהסנכרון לא היה פעיל אינם נדרסים — קבלה לא אובדת).
        const cloudList = (cloudDb[col] as Array<{ id: string }>)
          .filter((c) => !(local.delLog ?? []).some((e) => e.col === col && e.id === c.id && !localIds.has(c.id)))
          .map((c) => {
            const l = localById.get(c.id);
            return l ? (mergeDonationsPreserving(col, l as unknown as Record<string, unknown>, c as unknown as Record<string, unknown>) as unknown as { id: string }) : c;
          });
        const cloudIds = new Set(cloudList.map((x) => x.id));
        const localOnly = localList.filter((x) => !cloudIds.has(x.id) && !tombs.has(col + '|' + x.id));
        (merged[col] as Array<{ id: string }>) = [...cloudList, ...localOnly];
      }
      // 🐛 נחיל-עמוק (13.8): מוני-הקבלות חייבים לעלות בלבד. merged ירש את מונה-הענן
      // (אולי נמוך ממה שהמכשיר כבר הנפיק local-first לפני החיבור) ⇒ הקבלה הבאה קיבלה
      // מספר-מס שכבר הונפק (כפילות §46). מרימים לערך החי — כמו restoreDb.
      merged.seq = Math.max(local.seq, cloudDb.seq);
      merged.receiptSeq = Math.max(local.receiptSeq, cloudDb.receiptSeq);
      merged.donationSeq = Math.max(local.donationSeq, cloudDb.donationSeq);
      merged.shopReceiptSeq = Math.max(local.shopReceiptSeq ?? 0, cloudDb.shopReceiptSeq ?? 0);
      // ⚡ סימן-הדלתא נשמר בתוך המסד (אטומי עם הנתונים שהוא מתאר). לא-זכאי ⇒ אין סימן (משיכה-מלאה כמקודם).
      const info = lastPullInfo();
      if (eligible) {
        merged.syncMark = nextMark(isMark(local.syncMark) ? local.syncMark : null, { key: markKey, maxSeen: info.maxStamp, now: Date.now(), full: info.mode === 'full' });
        liveSince = deltaSince(merged.syncMark);
      } else delete merged.syncMark;
      withRemoteFlag(() => h.setDbFromRemote(merged));
      syncedBaseline = merged;
      // diffDb(cloudDb, merged) = רק התוספות המקומיות (merged ⊇ ישויות הענן, אין
      // מחיקות), וללא שינוי meta (merged שומר את meta של הענן) → הענן נשאר סמכותי.
      const additions = diffDb(cloudDb, merged);
      await pushSplitAware(cloudDb.supporters, merged.supporters, additions);
      // ⚡ דלתא: עריכות-מקומיות שלא אושרו בענן (נסגר הדפדפן לפני האישור) — הגרסה המקומית נדחפת עכשיו.
      // משיכה-מלאה ⇒ הענן ניצח (כמו תמיד) ⇒ הרשימה מתאפסת.
      if (trackDirty()) {
        const dirty = readDirtyList();
        if (info.mode === 'delta' && dirty.length) {
          const dd = dirtyDiff(dirty, merged as unknown as Record<string, unknown>, ENTITY_COLLECTIONS);
          if (dd.sets.length || dd.deletes.length) await pushSplitAware(merged.supporters, merged.supporters, { ...dd, meta: null });
        }
        writeDirtyList([]);
      }
    }
    // התנתקות (logout) יכולה לרוץ סינכרונית במהלך ה-push-ים למעלה; אז hooks אופס
    // ו-stopCloudSync כבר סיים. בלי שער נוסף כאן היינו מחיים active=true, מתקינים
    // מנוי Firestore חי לחשבון שיצא (דליפה — stopCloudSync כבר רץ), וכותבים
    // 'synced' אחרי ה-'idle'. מגן על שני ה-await (81 ו-100), כמו השער בשורה 76.
    if (hooks !== h) return;
    active = true;
    // 🔧 בקשת-שטח 24.8 ("אני כל הזמן מאבד סנכרון" H5): כשמנוי-Firestore נופל, האדום
    // היה נותר לצמיתות עד רענון-דף. עכשיו: onError שוטף את המנוי, ממתין 3 שניות
    // ומחזיר אותו — טוקן-blip/רשת-חלשה מתאוששים בשקט. attemptResubscribe מגודר
    // ב-active/hooks כדי לא להריץ אחרי stopCloudSync (יציאה מהחשבון).
    let recoverTimer: ReturnType<typeof setTimeout> | null = null;
    deltaLive = liveSince !== undefined && deltaCapable();
    const subscribe = () => {
      unsubAll = subscribeAll(
        onRemote,
        (err?: unknown) => {
          const info = describeErr(err);
          lastError = info.msg; hooks?.setLastError?.(info.msg);
          setStat(hooks, 'error');
          if (info.perm) return; // הרשאה — לא מנסים שוב בלולאה, מציגים שגיאה יציבה
          if (recoverTimer) return;
          recoverTimer = setTimeout(() => {
            recoverTimer = null;
            if (!active || hooks !== h) return; // הסנכרון נעצר (logout) — לא מחדשים
            try {
              unsubAll?.();
            } catch {
              /* ignore — the old sub may already be dead */
            }
            unsubAll = null;
            setStat(hooks, 'connecting');
            subscribe();
          }, 3000);
        },
        cloudDek,
        deltaLive ? liveSince : undefined,
      );
    };
    subscribe();
    // 🐛 נחיל-עמוק (13.8): עריכות שנעשו בזמן לחיצת-היד (לפני active) נשמרו מקומית אך
    // cloudOnDbChange דילג עליהן (!active) ולא נדחפו לעולם. דחיפת-השלמה חד-פעמית:
    // diff בין מה שהענן מחזיק (syncedBaseline) לבין המצב החי כעת.
    const liveDb = h.getDb();
    await pushSplitAware(syncedBaseline.supporters, liveDb.supporters, diffDb(syncedBaseline, liveDb));
    lastError = null; hooks?.setLastError?.(null);
    setStat(h, 'synced');
  } catch (e) {
    compatWatch();
    active = false;
    lastError = describeErr(e).msg; hooks?.setLastError?.(lastError);
    setStat(h, 'error');
    h.toast(e instanceof Error ? `⚠ ${e.message}` : '⚠ הסנכרון לענן נכשל — ממשיכים בעבודה מקומית');
  }
}

/** עצירת הסנכרון (יציאה מהחשבון) — הנתונים המקומיים נשארים. */
export function stopCloudSync(): void {
  cancelCompatWatch(); // יציאה באמצע-משיכה ⇒ לא מרעננים אחריה
  deltaLive = false;
  active = false;
  unsubAll?.();
  unsubAll = null;
  clearTimeout(pushTimer);
  pushBase = null;
  pushLatest = null;
  pushFails = 0;
  setStat(hooks, 'idle');
  hooks = null;
}

async function flushPush(): Promise<void> {
  if (!active || !pushBase || !pushLatest) return;
  const base = pushBase;
  // מבססים את הדחיפה על ה-store החי אחרי מיזוג-מרוחק, לא על ה-snapshot שנתפס
  // ב-cloudOnDbChange. במהלך ה-debounce ‏(800ms) ייתכן ש-onRemote החליף את ה-DB
  // (applyingRemote חוסם עדכון של pushLatest), וכך pushLatest התיישן והיה מחייה
  // מסמך ישן של מכשיר A מעל השינוי המאושר של B. hooks מובטח לא-null בזמן active.
  const latest = hooks?.getDb() ?? pushLatest;
  pushBase = null;
  pushLatest = null;
  const diff = diffDb(base, latest);
  if (emptyDiff(diff)) {
    // נחיל ב׳ (3.9): עריכה+ביטול בתוך ה-debounce ⇒ diff ריק, אבל cloudOnDbChange כבר סימן
    // 'pending' — הנקודה הכחולה נתקעה עד הדחיפה הלא-ריקה הבאה. אין מה לדחוף = מסונכרן.
    if (active && statusCache === 'pending') setStat(hooks, 'synced');
    return; // כל שינוי-תרומה משנה גם את מסמך-התומך ⇒ diff לא-ריק (גם בפיצול)
  }
  try {
    await withDirty(diff, () => pushSplitAware(base.supporters, latest.supporters, diff));
    pushFails = 0;
    if (active) { lastError = null; hooks?.setLastError?.(null); setStat(hooks, 'synced'); }
  } catch (e) {
    // כשל שאינו-offline: משחזרים את הדלתא הממתינה כדי שתידחף בעריכה הבאה.
    // base תמיד המוקדם ביותר; latest נשמר אם עריכה מקבילה כבר קבעה חדש יותר.
    if (active) {
      const info = describeErr(e);
      lastError = info.msg; hooks?.setLastError?.(info.msg);
      pushBase = base;
      pushLatest ??= latest;
      setStat(hooks, 'error');
      // הצגת השגיאה המדויקת (בקשת-שטח 25.8): המשתמש צריך לדעת מה קורה במקום
      // לראות "אדום סתום". permission-denied ⇒ בעיית-Rules/הרשאה שלא תתוקן ע"י
      // ניסיון-חוזר; משאירים אדום עם ההודעה, בלי retry-לולאה.
      // נחיל ב׳ (3.9): גם invalid-argument (מסמך >1MB / שדה-פגום) קבוע — retry אינסופי לא יעזור.
      // טוסט פעם-לרצף (לא כל ניסיון), ו-backoff מעריכי 5s·2^n עד 5 דקות במקום 5s קבוע.
      const code = String((e as { code?: string } | undefined)?.code ?? '');
      const fatal = info.perm || code === 'invalid-argument';
      if (pushFails === 0 || fatal) {
        hooks?.toast(info.perm ? '🔒 שגיאת-הרשאה בענן — ' + info.msg : '⚠ הדחיפה לענן נכשלה: ' + info.msg + ' — הנתונים שמורים מקומית');
      }
      pushFails++;
      if (!fatal) {
        clearTimeout(pushTimer);
        pushTimer = setTimeout(() => void flushPush(), Math.min(5000 * 2 ** (pushFails - 1), 300_000));
      }
    }
  }
}

/**
 * נקודת הכניסה מנתיב setDb של ה-store: debounce 800ms על בסיס-prev יציב
 * (ה-prev הראשון מאז הדחיפה האחרונה), כך שגם רצף שינויים מהיר נדחף כ-diff
 * אחד. אסור לחסום שמירה מקומית — הפונקציה סינכרונית ולעולם לא זורקת.
 */
export function cloudOnDbChange(prev: Db, next: Db): void {
  if (!active || applyingRemote) return;
  // שינוי מקומי שטרם נדחף ⇒ הנקודה מחווה "ממתין" (חוזרת ל"מסונכרן" אחרי flush)
  if (statusCache === 'synced') setStat(hooks, 'pending');
  pushBase ??= prev;
  pushLatest = next;
  clearTimeout(pushTimer);
  pushTimer = setTimeout(() => {
    void flushPush();
  }, PUSH_DEBOUNCE_MS);
}

/**
 * החלפה סמכותית מיידית (איפוס/שחזור) — 12.8, תיקון "האיפוס לא מוחק תורמים
 * מהענן". הזרימה הרגילה (cloudOnDbChange) עוברת debounce 800ms ו-flushPush
 * שקורא-מחדש את ה-DB **החי** — וכך snapshot-ענן שנכנס בחלון-ההשהיה מחזיר את
 * הישויות שנמחקו מקומית אל ה-live, והמחיקה אובדת (הישות "קמה לתחייה"). כאן:
 * מבטלים דחיפה ממתינה, מחשבים diff מ-prev המקושר **הקפוא** (לא מ-live),
 * חוסמים מיזוג-מרוחק תוך-כדי (applyingRemote), ודוחפים מיד וממתינים.
 */
export async function cloudReplaceNow(prev: Db, next: Db): Promise<void> {
  if (!active) return;
  // ביטול כל דחיפה מושהית — היא הייתה מבוססת live ומחיה את הנמחקים
  clearTimeout(pushTimer);
  pushBase = null;
  pushLatest = null;
  const diff = diffDb(prev, next);
  if (emptyDiff(diff)) return;
  const wasApplying = applyingRemote;
  applyingRemote = true; // חוסם flushPush/מיזוג-מרוחק מלרוץ תוך-כדי הכתיבה הסמכותית
  try {
    // מסלול-B: reset/restore בפיצול מוחק/כותב גם את מסמכי-אוסף-התרומות (מונע קבלות-יתומות).
    await withDirty(diff, () => pushSplitAware(prev.supporters, next.supporters, diff));
    // 🐛 נחיל-עמוק (13.8): עריכת-משתמש בזמן חלון-הדחיפה (applyingRemote חסם את
    // cloudOnDbChange) לא נדחפה ונבלעה עד העריכה הבאה. דחיפת-השלמה: diff מול המצב
    // החי אם השתנה מ-next.
    const live = hooks?.getDb();
    if (live && live !== next) {
      await pushSplitAware(next.supporters, live.supporters, diffDb(next, live));
    }
    if (active) setStat(hooks, 'synced');
  } catch {
    if (active) {
      setStat(hooks, 'error');
      hooks?.toast('⚠ מחיקת הנתונים בענן נכשלה — נסו שוב כשהחיבור יציב');
      // 🐛 נחיל-9×9 (13.8): כשל-רשת באמצע reset/restore (pushDiff לא-אטומי, אצוות
      // ≤400) השאיר מחיקות חלקיות בענן בלי retry. מציבים דחייה ממתינה ומתזמנים
      // ניסיון-חוזר (כמו flushPush) כדי שהמצב הסמכותי יגיע במלואו.
      pushBase = prev;
      pushLatest = next;
      clearTimeout(pushTimer);
      pushTimer = setTimeout(() => void flushPush(), 5000);
    }
  } finally {
    applyingRemote = wasApplying;
  }
}

/** לחשיפה בבדיקות/דיבוג — האם כרגע מוחל שינוי מרוחק. */
export function isApplyingRemote(): boolean {
  return applyingRemote;
}
