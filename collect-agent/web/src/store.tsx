// מצב הממשק. שני מקורות: "חי" — הבקאנד של גבי ב-dry-run (אותו origin), או "מוק" — נתוני דמו בזיכרון.
// בשני המצבים אין שליחה אמיתית: בחי השליחה היא DryRunSender של הבקאנד; במוק רק רשומה בזיכרון.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { DEMO_TODAY, demoBusiness, demoCustomers, demoInvoices } from './data/demo.ts';
import type { Business, Channel, Customer, Invoice, Step } from './lib/domain.ts';
import { needsReminder } from './lib/stats.ts';
import { api, apiEvents, loginRequest, logoutRequest, AuthError, ApiError, detectBackend, fromDashboard, type Dashboard, type RestoreHold, type Health, type Draft, type Me, type OutMsg, type PendingRef, type Plan } from './api.ts';
import { TOKEN_KEY, readToken } from './lib/auth.ts';
const sessionStore = () => { try { return sessionStorage; } catch { return undefined; } };
import type { WeekPoint } from './lib/series.ts';
import { systemNotices, type Notice } from './lib/notices.ts';
import { ALREADY_APPROVED, alreadyDone, failPrefix, refreshOnReturn, retryDelayMs } from './lib/failure.ts';
import { settingsDraft } from './lib/settings.ts';
import { toastMs } from './lib/toast.ts';
import { canUndoPaid, closedFullToast, UNDO_PAID_LABEL, undonePaidToast } from './lib/paidClaim.ts';
import { cpLen } from './lib/textLength.ts';
import { reminderQueuedText } from './lib/draftQueue.ts';

/** locked = שרת חי שדורש קוד גישה (401) — לא נופלים למוק בשקט.
 *  error = יש שרת (או שיש בלשונית כניסה שמורה) אבל הטעינה נכשלה — מסך שגיאה עם «נסו שוב», לא נתוני מוק. */
export type Mode = 'loading' | 'live' | 'mock' | 'locked' | 'error';
/** תוצאת קוד הגישה המשותף: ok · bad = השרת דחה את הקוד (401) · down = השרת לא ענה או נכשל (5xx/רשת), הקוד לא נבדק. */
export type UnlockResult = 'ok' | 'bad' | 'down';
interface Ctx {
  mode: Mode;
  health: Health | null;
  today: string;
  business: Business;
  setBusiness: (b: Business) => void;
  customers: Customer[];
  invoices: Invoice[];
  /** התור לאישור: במוק — נגזר מכללי הסולם; בחי — התזכורות שהבקאנד תכנן ומחכות לאישור. */
  queue: Invoice[];
  pendingOf: (invoiceId: string) => PendingRef | undefined;
  /** חשבונית שכלולה בתזכורת מאוחדת ואינה העוגן ⇒ חשבונית העוגן (שעליה התזכורת מוצגת ומאושרת). */
  mergedAnchorOf: (invoiceId: string) => Invoice | undefined;
  totals: Dashboard['totals'] | null;
  series: WeekPoint[] | null;
  /** /dashboard send_window — לבאנר פקיעת לוח החגים */
  sendWindow: Dashboard['send_window'] | null;
  /** b050cc8: באנר «העלו קובץ CSV עדכני» */
  csvFreshness: Dashboard['csv_freshness'] | null;
  smsOutage: Dashboard['sms_outage'] | null;
  /** critic סבב 177: עצירת שליחה אחרי שחזור (null = אין) — לבאנר החידוש */
  restoreHold: RestoreHold | null;
  /** הדבקת קוד גישה (מצב locked) ⇒ ניסיון חיבור מחדש. */
  unlock: (token: string) => Promise<UnlockResult>;
  /** הפעלה 142: רענון מהשרת נכשל באמצע עבודה (מצב חי) ⇒ מה שמוצג אולי כבר לא עדכני. מתאפס ברענון מוצלח. */
  stale: boolean;
  /** הפעלה 144: עולה ב-1 בכל רענון מוצלח מהשרת. מסכים שמחזיקים עותק משלהם (הגדרות) מתרעננים לפיו. */
  dataSeq: number;
  /** מצב error ⇒ ניסיון חיבור מחדש (בדיקת שרת + טעינה). */
  retry: () => Promise<void>;
  /** כניסת עובד: מייל+סיסמה+קוד. מחזיר null בהצלחה, אחרת הודעת שגיאה בעברית. */
  login: (email: string, password: string, code: string) => Promise<string | null>;
  /** יציאה: מבטל את הסשן בשרת, מוחק אותו מהלשונית ומנקה את הנתונים מהזיכרון. */
  logout: () => Promise<void>;
  /** מי מחובר בחי (עובד ⇒ שם; טוקן משותף ⇒ owner). null במוק/לפני כניסה. */
  me: Me | null;
  /** הסבר למסך הכניסה (למשל: פג תוקף הסשן באמצע עבודה). */
  authNote: string | null;
  outbox: OutMsg[];
  plans: Plan[];
  drafts: Draft[];
  /** הודעות מערכת לבעל העסק (סוף ניסיון, 3 תזכורות מוצו, חשבונית ישנה, SMS לא נמסר) — חי בלבד. */
  notices: Notice[];
  customerOf: (id: string) => Customer;
  approveAndSend: (invoiceId: string, step: Step, channels: Channel[], opts?: { confirmOpen?: boolean; confirmAmount?: boolean; seenHash?: string }) => Promise<void>;
  /** גבי עיצוב 26.12 (905 ג): מחזיר את הודעת השרת כשנדרש אישור סגירה מלאה (409 needsConfirm) — שום דבר לא נסגר;
   *  המסך מציג אותה וקורא שוב עם confirmFull=true. */
  markPaid: (invoiceId: string, confirmFull?: boolean) => void | Promise<void | string>;
  reload: () => Promise<void>;
  toast: string | null;
  showToast: (t: string) => void;
  /** הפעלה 151: הודעת כשל («לא בוצע», «לא אושר», «לא נשלח»). נשארת על המסך עד סגירה ידנית או עד ההודעה הבאה. */
  showFail: (t: string) => void;
  toastSticky: boolean;
  closeToast: () => void;
  /** גבי עיצוב 27.12: הודעה עם פעולה אחת («ביטול») — נעלמת לבד אחרי זמן ארוך יותר; הודעה חדשה מחליפה אותה. */
  toastAction: { label: string; run: () => void } | null;
}
const C = createContext<Ctx | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<Mode>('loading');
  const [health, setHealth] = useState<Health | null>(null);
  const [business, setBusiness] = useState(demoBusiness);
  const [customers, setCustomers] = useState<Customer[]>(demoCustomers);
  const [invoices, setInvoices] = useState<Invoice[]>(demoInvoices);
  const [today, setToday] = useState(DEMO_TODAY);
  const [pendingBy, setPendingBy] = useState(new Map<string, PendingRef>());
  const [mergedBy, setMergedBy] = useState(new Map<string, string>());
  const [totals, setTotals] = useState<Dashboard['totals'] | null>(null);
  const [series, setSeries] = useState<WeekPoint[] | null>(null);
  const [sendWindow, setSendWindow] = useState<Dashboard['send_window'] | null>(null);
  const [csvFreshness, setCsvFreshness] = useState<Dashboard['csv_freshness'] | null>(null);
  const [smsOutage, setSmsOutage] = useState<Dashboard['sms_outage'] | null>(null);
  const [restoreHold, setRestoreHold] = useState<RestoreHold | null>(null);
  const [outbox, setOutbox] = useState<OutMsg[]>([]);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [notices, setNotices] = useState<Notice[]>([]);
  const [toast, setToast] = useState<string | null>(null);
  const [me, setMe] = useState<Me | null>(null);
  const [authNote, setAuthNote] = useState<string | null>(null);
  const [stale, setStale] = useState(false);
  const [dataSeq, setDataSeq] = useState(0);
  const modeRef = useRef<Mode>('loading');
  useEffect(() => { modeRef.current = mode; }, [mode]);
  // הפעלה 148: טיימר אחד ל-toast. קודם כל הודעה השאירה טיימר משלה, והטיימר של הודעה ישנה מחק הודעה חדשה אחרי שבריר שנייה
  const toastTimer = useRef<number | undefined>(undefined);
  const [toastAction, setToastAction] = useState<{ label: string; run: () => void } | null>(null);
  const showToast = useCallback((t: string) => {
    window.clearTimeout(toastTimer.current);
    setToast(t); toastTimer.current = window.setTimeout(() => setToast(null), toastMs(t));
    setSticky(false); setToastAction(null);
  }, []);
  const showToastAction = useCallback((t: string, label: string, run: () => void) => {
    window.clearTimeout(toastTimer.current);
    setToast(t); setSticky(false); setToastAction({ label, run });
    toastTimer.current = window.setTimeout(() => { setToast(null); setToastAction(null); }, Math.max(10000, toastMs(t)));
  }, []);
  // הפעלה 151: הודעת כשל לא נעלמת לבד. בעל עסק שהסיט מבט ל-4 שניות לא ידע שהפעולה לא בוצעה.
  // בלי טיימר; הודעה חדשה (כל סוג) מחליפה אותה, וסגירה ידנית או יציאה מהסשן מסירות אותה.
  const [toastSticky, setSticky] = useState(false);
  const showFail = useCallback((t: string) => { window.clearTimeout(toastTimer.current); setToast(t); setSticky(true); setToastAction(null); }, []);
  const closeToast = useCallback(() => { window.clearTimeout(toastTimer.current); setToast(null); setSticky(false); setToastAction(null); }, []);

  /** מנקה את הסשן ואת המידע האישי מהזיכרון (יציאה / סשן שפג) ⇒ מסך הכניסה. */
  const dropSession = useCallback((note: string | null) => {
    try { sessionStorage.removeItem(TOKEN_KEY); } catch { /* פרטי/חסום */ }
    // הפעלה 145: סשן שפג ⇒ מה שהוקלד בהגדרות נשמר בזיכרון ויוחזר אחרי כניסה; יציאה יזומה מוחקת אותו
    if (note) settingsDraft.keep = settingsDraft.value !== null; else { settingsDraft.value = null; settingsDraft.keep = false; settingsDraft.owner = null; }
    closeToast();   // הפעלה 151: הודעת כשל עם שם לקוח או סכום לא נשארת מעל מסך הכניסה
    setMe(null); setCustomers([]); setInvoices([]); setPendingBy(new Map()); setMergedBy(new Map()); setTotals(null); setSeries(null); setSendWindow(null); setCsvFreshness(null); setRestoreHold(null);
    setOutbox([]); setPlans([]); setDrafts([]); setNotices([]);
    setAuthNote(note); setStale(false); setMode('locked');
  }, [closeToast]);
  // הפעלה 151: 401 באמצע פעולה ⇒ הפעולה מדווחת «לא בוצע» אחרי שהסשן כבר נוקה. במסך הכניסה מוצגת הסיבה
  // («תוקף הכניסה פג»), ולכן הודעת כשל שנשארת עד סגירה לא מוצגת מעליו.
  useEffect(() => { if (mode === 'locked' && toastSticky) closeToast(); }, [mode, toastSticky, closeToast]);

  // הפעלה 143: שני רענונים במקביל (מעבר מסך מיד אחרי חיבור) חזרו לפעמים בסדר הפוך, והתשובה הישנה דרסה את
  // החדשה: נתונים ישנים על המסך, או פס «לא עודכנו» שנכבה אף שהרענון האחרון נכשל. רק הרענון האחרון קובע.
  const loadSeq = useRef(0);
  const load = useCallback(async (): Promise<boolean> => {
    const my = ++loadSeq.current;
    const d = await api.dashboard(); // בקשה אחת קודם: קוד שגוי ⇒ 401 יחיד, לא חמישה
    const [p, o, pl, dr, ib, who, st] = await Promise.all([api.pending(), api.outbox(), api.plans(), api.drafts().catch(() => [] as Draft[]),
      api.ownerInbox().catch(() => []), api.me().catch(() => null), api.settings().catch(() => null)]);
    if (my !== loadSeq.current) return false;   // התחיל רענון חדש יותר ⇒ התשובה הזו כבר לא עדכנית
    setMe(who);
    const m = fromDashboard(d, p);
    setCustomers(m.customers); setInvoices(m.invoices); setPendingBy(m.pendingBy); setMergedBy(m.mergedBy); setToday(m.today);
    setTotals(d.totals); setSeries(d.series ?? null); setSendWindow(d.send_window ?? null); setCsvFreshness(d.csv_freshness ?? null); setSmsOutage(d.sms_outage ?? null); setRestoreHold(d.restore_hold ?? null); setOutbox(o.messages); setPlans(pl); setDrafts(dr); setNotices(systemNotices(ib));
    // שם העסק בחי = ההגדרות בשרת (GET /settings). גבי מכירות, ערכת בטא: קודם נלקח רק מקידומת הודעות ה-SMS,
    // ולפני האישור הראשון (outbox ריק) נשאר שם עסק הדמו («סטודיו לוטם עיצוב», «בוקר טוב, לוטם») — עסק בבטא
    // היה רואה שם של עסק אחר. נפילה לקידומת ההודעות רק כשההגדרות לא זמינות.
    const fromSettings = st?.business_name?.trim();
    const biz = fromSettings || o.messages.find(x => x.channel === 'sms')?.body.split(':')[0];
    if (biz && cpLen(biz) <= 40) setBusiness(b => ({ ...b, name: biz, ownerName: st?.owner_name?.trim() || biz }));
    // מנהל 488 (מבקר 305🟡 I): מקור העסק מהשרת ⇒ כותרת מסך החשבוניות לפי המקור (עסק CSV לא «מחשבונית ירוקה»)
    const src = st?.source;
    if (src?.system || src?.type) setBusiness(b => ({ ...b, ...(src.system ? { sourceSystem: src.system } : {}),
      dataSource: src.system === 'csv' || src.type === 'csv' ? 'csv' : 'api' }));
    return true;
  }, []);
  // 401 באמצע עבודה (הסשן פג אחרי 12 ש׳, העובד הושבת, יציאה מלשונית אחרת) ⇒ חזרה למסך הכניסה עם הסבר,
  // בלי להשאיר נתוני חייבים על המסך. לפני הכניסה (מצב locked) 401 הוא פשוט «קוד שגוי».
  const lastOk = useRef(0);   // מנהל 403: זמן הרענון המוצלח האחרון (לרענון בחזרה ללשונית)
  const reload = useCallback(async () => {
    const seq = loadSeq.current + 1;   // המספר שהרענון הזה יקבל ב-load
    try { if (await load()) { lastOk.current = Date.now(); setStale(false); setDataSeq(n => n + 1); } } catch (e) {
      if (e instanceof AuthError) { if (modeRef.current === 'live') dropSession('תוקף הכניסה פג. היכנסו שוב כדי להמשיך'); }
      // הפעלה 142: רענון שנכשל (5xx/רשת) במצב חי נבלע בשקט והמסך המשיך להציג נתונים ישנים בלי סימן.
      else if (modeRef.current === 'live' && seq === loadSeq.current) setStale(true);
      throw e;
    }
  }, [load, dropSession]);

  // הפעלה 144 (1): 401 באמצע פעולה (אישור, שמירה, ייבוא) הציג הודעה אבל השאיר את נתוני החייבים על המסך עד
  // הרענון הבא. עכשיו כל 401 על בקשה עם טוקן במצב חי מעביר מיד למסך הכניסה. לפני כניסה (locked) = «קוד שגוי».
  // (2): פעולת כתיבה שנקטעה ⇒ לא ידוע אם נרשמה. מסמנים stale (הפס), ורענון שכבר באוויר לא מכבה את הסימון.
  useEffect(() => {
    apiEvents.authLost = () => { if (modeRef.current === 'live') dropSession('תוקף הכניסה פג. היכנסו שוב כדי להמשיך'); };
    apiEvents.writeUnknown = () => { if (modeRef.current === 'live') { loadSeq.current++; setStale(true); } };
    return () => { apiEvents.authLost = null; apiEvents.writeUnknown = null; };
  }, [dropSession]);
  // הפעלה 144 (2): כל עוד הנתונים לא עדכניים (מצב חי) מנסים לרענן לבד: בהמתנה גדלה (2–15 ש׳), מיד כשהדפדפן
  // מדווח שהחיבור חזר (online), וכשהלשונית חוזרת לחזית. כך המשתמש רואה את המצב האמיתי לפני ניסיון חוזר.
  useEffect(() => {
    if (mode !== 'live' || !stale) return;
    let n = 0, timer = 0, off = false, running = false;
    const attempt = () => {
      if (off || running) return;
      window.clearTimeout(timer);
      if (document.visibilityState === 'hidden') return;   // לשונית ברקע: מחכים לחזרה לחזית
      running = true;
      void reload().catch(() => { /* עדיין אין חיבור ⇒ הפס נשאר; 401 ⇒ מסך הכניסה */ })
        .finally(() => { running = false; if (!off) timer = window.setTimeout(attempt, retryDelayMs(++n)); });
    };
    timer = window.setTimeout(attempt, retryDelayMs(0));
    const now = () => { n = 0; attempt(); };
    window.addEventListener('online', now);
    document.addEventListener('visibilitychange', now);
    return () => { off = true; window.clearTimeout(timer); window.removeEventListener('online', now); document.removeEventListener('visibilitychange', now); };
  }, [mode, stale, reload]);

  // מנהל 403 (ממצא QA 401): הנתונים עדכניים (לא stale) אבל ייתכן שהשתנו ממכשיר אחר — ייבוא קובץ בטלפון השאיר את
  // המחשב עם כרטיס שכבר ירד. חזרה ללשונית אחרי ≥60 ש׳ מהרענון המוצלח האחרון ⇒ רענון שקט. כשל ⇒ הפס של 142
  // (stale) והלולאה שלמעלה; 401 ⇒ מסך הכניסה. stale ⇒ הלולאה שלמעלה כבר מטפלת, לא כפול.
  useEffect(() => {
    if (mode !== 'live' || stale) return;
    const onVis = () => {
      if (document.visibilityState !== 'visible' || !refreshOnReturn(lastOk.current, Date.now())) return;
      lastOk.current = Date.now();   // לא שני רענונים מחזרות מהירות; הצלחה תעדכן שוב
      void reload().catch(() => { /* reload כבר סימן stale / העביר לכניסה */ });
    };
    document.addEventListener('visibilitychange', onVis);
    return () => document.removeEventListener('visibilitychange', onVis);
  }, [mode, stale, reload]);

  // הפעלה 141: טעינה שנכשלת אחרי שהשרת ענה ל-/health (או כשיש כניסה שמורה והשרת לא עונה) נפלה למוק בשקט,
  // ובעל עסק מחובר ראה לקוחות וסכומים בדויים כאילו הם שלו. עכשיו: מצב error עם «נסו שוב». מוק = רק כשאין שרת ואין כניסה.
  const gen = useRef(0);
  const connect = useCallback(async () => {
    const my = ++gen.current;
    const set = (m: Mode) => { if (gen.current === my) setMode(m); };
    set('loading');
    const h = await detectBackend();
    if (gen.current !== my) return;
    const tok = readToken(sessionStore());
    if (!h) { set(tok ? 'error' : 'mock'); return; }
    setHealth(h);
    if (!tok) { set('locked'); return; } // אין קוד ⇒ ישר לשער, בלי בקשות שנועדו להיכשל
    try {
      await reload();
      setBusiness(b => ({ ...b, smsProvider: (['019', 'inforu'].includes(h.sms_provider) ? h.sms_provider : b.smsProvider) as Business['smsProvider'] }));
      set('live');
    } catch (e) { set(e instanceof AuthError ? 'locked' : 'error'); }
  }, [reload]);
  useEffect(() => {
    void connect();
    return () => { gen.current++; };
  }, [connect]);

  const value = useMemo<Ctx>(() => {
    const live = mode === 'live';
    const customerOf = (id: string) => customers.find(c => c.id === id)!;
    return {
      mode, health, today, business, setBusiness, customers, invoices, totals, series, sendWindow, restoreHold, csvFreshness, smsOutage, outbox,
      unlock: async (token: string) => {
        try { sessionStorage.setItem(TOKEN_KEY, token.trim()); } catch { /* פרטי/חסום */ }
        try { await reload(); setAuthNote(null); setMode('live'); return 'ok'; } catch (e) {
          try { sessionStorage.removeItem(TOKEN_KEY); } catch { /* */ }   // קוד שלא אומת לא נשאר בלשונית
          // הפעלה 142: רק 401 הוא «קוד שגוי». 5xx/רשת ⇒ הקוד לא נבדק בכלל, ואסור לומר למשתמש שהוא שגוי.
          return e instanceof AuthError ? 'bad' : 'down';
        }
      },
      login: async (email: string, password: string, code: string) => {
        let tok: string;
        try { tok = await loginRequest(email, password, code); } catch (e) { return e instanceof Error ? e.message : 'הכניסה נכשלה'; }
        try { sessionStorage.setItem(TOKEN_KEY, tok); } catch { /* פרטי/חסום */ }
        try { await reload(); setAuthNote(null); setMode('live'); return null; } catch (e) {
          if (e instanceof AuthError) { try { sessionStorage.removeItem(TOKEN_KEY); } catch { /* */ } return 'הכניסה לא הושלמה. נסו שוב'; }
          // הפעלה 143: הכניסה הצליחה והסשן שמור, רק הטעינה נכשלה. היה: הודעת «נסו לרענן» והמשתמש נתקע במסך
          // הכניסה (קוד חד-פעמי שכבר נוצל). עכשיו: מסך השגיאה עם «נסו שוב», שמתחבר עם הסשן השמור.
          setAuthNote(null); setMode('error'); return null;
        }
      },
      logout: async () => {
        await logoutRequest();
        dropSession(null);
        showToast('יצאת מהמערכת. הסשן בוטל גם בשרת');
      },
      me, authNote, stale, dataSeq, plans, drafts, notices, reload, toast, showToast, showFail, toastSticky, closeToast, toastAction, customerOf, retry: connect,
      // התור של המוק מוצג רק במצב מוק (לא בזמן טעינה/שגיאה — אחרת התג בניווט מציג ספירה בדויה)
      queue: live ? invoices.filter(i => pendingBy.has(i.id)) : mode === 'mock' ? needsReminder(invoices, today) : [],
      pendingOf: id => pendingBy.get(id),
      mergedAnchorOf: id => { const a = mergedBy.get(id); return a ? invoices.find(i => i.id === a) : undefined; },
      approveAndSend: async (id, step, channels, opts) => {
        if (live) {
          const p = pendingBy.get(id);
          if (!p) throw new Error('אין תזכורת שממתינה לאישור לחשבונית הזו');
          // הפעלה 146: ניסיון חוזר של אישור שכבר נרשם (התשובה הקודמת אבדה) ⇒ השרת עונה 409 «כבר אושרה».
          // זה לא כשל: ממשיכים לשליחה ולרענון כרגיל, וההודעה אומרת «כבר אושרה» במקום «לא אושר».
          let already = false;
          try { await api.approve(p.reminderId, !!opts?.confirmOpen, !!opts?.confirmAmount, opts?.seenHash); }
          catch (e) { if (!alreadyDone(e, 'approved')) throw e; already = true; }
          // הפעלה 143: האישור כבר נרשם בשרת. כשל בשליחה/ברענון שאחריו לא מוצג כ«לא אושר» (היה מטעה ⇒ ניסיון חוזר).
          let r: { sent: unknown[]; held?: string | null };
          try { r = await api.dispatch(); } catch (e) { if (e instanceof AuthError) throw e; r = { sent: [] }; }
          await reload().catch(() => { /* stale ⇒ הפס «הנתונים לא עודכנו»; 401 ⇒ מסך הכניסה */ });
          showToast(`${already ? ALREADY_APPROVED : '✓ אושר'} · ${r.sent.length ? `${r.sent.length} תזכורות יצאו ב-dry-run (ביומן היוצאים)` : reminderQueuedText(r.held)} · לא נשלחה הודעה אמיתית`);
          return;
        }
        setInvoices(list => list.map(i => i.id !== id ? i : {
          ...i, status: i.status === 'open' ? 'reminded' : i.status,
          reminders: [...i.reminders, ...channels.map(channel => ({ at: today, step, channel, status: 'sent' as const }))],
        }));
        showToast('✓ אושר ונכנס לתור השליחה (דמו — לא נשלחה הודעה אמיתית)');
      },
      markPaid: async (id, confirmFull = false) => {
        if (!live) { setInvoices(l => l.map(i => i.id === id ? { ...i, status: 'paid' } : i)); showToast('סומן כשולם 🎉'); return; }
        // מנהל 490 (מבקר 307🟡 M): בחי — POST /invoices/{iid}/mark-paid. השרת סוגר, מבטל תזכורות ומוריד כרטיס «שילמתי».
        // 400 «כבר לא פתוחה» (לחיצה כפולה / מכשיר אחר) ⇒ הודעת כשל + רענון, בלי «סומן».
        let res: { number?: string; stated_remainder_text?: string | null } | undefined;
        try { res = await api.markPaid(Number(id), confirmFull); }
        catch (e) {
          if (e instanceof AuthError) throw e;
          if (e instanceof ApiError && e.needsConfirm && !confirmFull) return e.message;
          await reload().catch(() => { /* stale */ });
          showFail(failPrefix('לא סומן כשולם', (e as Error).message)); return;
        }
        const num = (res && typeof res.number === 'string' && res.number) || invoices.find(x => x.id === id)?.number || '';
        await reload().catch(() => { /* stale ⇒ הפס «הנתונים לא עודכנו» */ });
        // גבי עיצוב 27.12 (905 ג): נסגר מעל יתרה מוצהרת ⇒ הודעה עם «ביטול» (בעל העסק בלבד — לעובד/ת בלי כפתור)
        const stated = res && typeof res.stated_remainder_text === 'string' && res.stated_remainder_text.trim() ? res.stated_remainder_text : null;
        if (stated && num) {
          const undo = async () => {
            closeToast();
            try { await api.unmarkPaid(Number(id)); }
            catch (e) { if (e instanceof AuthError) throw e; showFail(failPrefix('לא בוטל', (e as Error).message)); return; }
            await reload().catch(() => { /* stale */ });
            showToast(undonePaidToast(num));
          };
          if (canUndoPaid(me)) showToastAction(closedFullToast(num, stated), UNDO_PAID_LABEL, () => { void undo(); });
          else showToast(closedFullToast(num, stated));
          return;
        }
        showToast('✓ סומן כשולם — התזכורות ללקוח/ה על החשבונית הזו בוטלו');
      },
    };
  }, [mode, health, today, business, customers, invoices, pendingBy, mergedBy, totals, series, sendWindow, restoreHold, csvFreshness, smsOutage, outbox, plans, drafts, notices, reload, toast, showToast, showFail, toastSticky, closeToast, toastAction, showToastAction, me, authNote, stale, dataSeq, dropSession, connect]);
  return <C.Provider value={value}>{children}</C.Provider>;
}
export const useApp = () => {
  const v = useContext(C);
  if (!v) throw new Error('useApp מחוץ ל-AppProvider');
  return v;
};
