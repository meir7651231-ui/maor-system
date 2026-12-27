// שכבת API מול הבקאנד של גבי (FastAPI, dry-run בלבד). אותו origin כשהממשק מוגש מ-/app/,
// או ?api=http://127.0.0.1:8000 בפיתוח. אין בקאנד ⇒ הממשק נופל לנתוני מוק (data/demo.ts).
import type { DesignSettings } from './lib/settings.ts';
import type { PlanProgress } from './lib/plans.ts';
import type { Channel, Customer, Invoice, InvoiceStatus, Reminder, Step } from './lib/domain.ts';
import { STEP_ORDER } from './lib/message.ts';
import { loginErrorText, readToken } from './lib/auth.ts';
import { failureText, validationText, writeOutcomeUnknown } from './lib/failure.ts';
import type { WeekPoint } from './lib/series.ts';
import type { OwnerMsg } from './lib/notices.ts';
import type { DsrRow } from './lib/dsr.ts';
import type { AuditRow } from './lib/auditLog.ts';
import type { Role, Team, TeamReset } from './lib/team.ts';
import type { PromiseDecision } from './lib/promiseRequest.ts';
import { reminderHeldNote } from './lib/draftQueue.ts';

/** השרת ענה 401 — צריך קוד גישה של בעל העסק. */
export class AuthError extends Error {}
/** שגיאת שרת עם קוד HTTP (כדי להציג הסבר לפי סוג הכשל). */
export class ApiError extends Error {
  status: number;
  /** הפעלה 146: השרת סימן (X-Gabi-Already) שההכרעה שביקשנו כבר נרשמה קודם: 'approved' / 'rejected'. לא כשל. */
  already: string | null;
  /** הפעלה 149: השרת סימן (X-Gabi-Stale) שהאישור נשלח על נוסח ישן ⇒ הממשק טוען את התצוגה המקדימה מחדש. */
  stale: boolean;
  /** מנהל 706: השרת סימן (403 + X-Gabi-Reauth) שהפעולה דורשת אישור-מחדש של סיסמה + קוד אימות. לא כשל — המסך מבקש ומנסה שוב. */
  reauth: boolean;
  /** גבי עיצוב 26.12 (שארית 905 ג, backend 1b765589): 409 + X-Gabi-Needs-Confirm — «שולם» על לקוח שנקב יתרה ⇒ המסך מבקש
   *  אישור סגירה מלאה ושולח שוב עם confirm_full:true. לא כשל. */
  needsConfirm: string | null;
  constructor(msg: string, status: number, already: string | null = null, stale = false, needsConfirm: string | null = null) { super(msg); this.status = status; this.already = already; this.stale = stale; this.reauth = false; this.needsConfirm = needsConfirm; }
}
const session = (): Storage | undefined => { try { return sessionStorage; } catch { return undefined; } };

const base = (() => {
  try { return new URLSearchParams(location.search).get('api')?.replace(/\/$/, '') ?? ''; } catch { return ''; }
})();

/** הפעלה 144: אירועים שה-store מאזין להם (נרשמים ב-AppProvider). כך כל קריאה, מכל מסך, מטופלת באותו מקום.
 *  authLost: השרת דחה בקשה **עם** טוקן (401) ⇒ הסשן פג. writeUnknown: פעולת כתיבה נקטעה ולא ידוע אם נרשמה. */
export const apiEvents: { authLost: (() => void) | null; writeUnknown: (() => void) | null } = { authLost: null, writeUnknown: null };

async function j<T>(path: string, init?: RequestInit): Promise<T> {
  const tok = readToken(session());
  const auth: Record<string, string> = tok ? { Authorization: `Bearer ${tok}` } : {};
  const write = (init?.method ?? 'GET').toUpperCase() !== 'GET';
  let r: Response;
  // הפעלה 143: כשל רשת הוא ApiError עם סטטוס 0 והסבר בעברית (היה TypeError «Failed to fetch» שהוצג למשתמש)
  try { r = await fetch(base + path, { ...init, headers: { 'Content-Type': 'application/json', ...auth, ...init?.headers } }); }
  catch { if (write) apiEvents.writeUnknown?.(); throw new ApiError(failureText(0, null, write), 0); }
  if (r.status === 401) {
    // הפעלה 144: 401 באמצע פעולה (לא רק ברענון) ⇒ ה-store מעביר מיד למסך הכניסה ומנקה את הנתונים מהמסך
    if (tok) apiEvents.authLost?.();
    throw new AuthError('תוקף הכניסה פג. היכנסו שוב כדי להמשיך');
  }
  if (!r.ok) {
    let detail = '';
    try { const b = await r.json(); detail = typeof b.detail === 'string' ? b.detail : b.detail == null ? '' : validationText(b.detail); } catch { /* גוף לא-JSON */ }
    if (write && writeOutcomeUnknown(r.status, detail)) apiEvents.writeUnknown?.();
    const msg = failureText(r.status, detail, write);
    // מנהל 706: 403 + X-Gabi-Reauth ⇒ לא סירוב סופי — המסך מבקש סיסמה + קוד ומנסה שוב
    if (r.status === 403 && r.headers.get('X-Gabi-Reauth') === 'required') { const e = new ApiError(msg, 403); e.reauth = true; throw e; }
    throw new ApiError(msg, r.status, r.status === 409 ? r.headers.get('X-Gabi-Already') : null, r.status === 409 && r.headers.get('X-Gabi-Stale') === 'preview',
      r.status === 409 ? r.headers.get('X-Gabi-Needs-Confirm') : null);
  }
  return r.json() as Promise<T>;
}

/** כניסת עובד (מייל+סיסמה+TOTP) ⇒ טוקן סשן. כשל ⇒ AuthError עם הודעה בעברית לפי הסטטוס (401/429/403/רשת). */
export async function loginRequest(email: string, password: string, code: string): Promise<string> {
  let r: Response;
  try {
    r = await fetch(base + '/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.trim(), password, code: code.trim() }) });
  } catch { throw new AuthError(loginErrorText(0)); }
  if (!r.ok) throw new AuthError(loginErrorText(r.status, r.headers.get('Retry-After')));
  return (await r.json() as { token: string }).token;
}

/** יציאה: מבטל את הסשן בשרת (לא רק מוחק מהלשונית). כשל רשת לא חוסם — המחיקה המקומית קורית בכל מקרה. */
export async function logoutRequest(): Promise<void> {
  const tok = readToken(session());
  if (!tok) return;
  try { await fetch(base + '/auth/logout', { method: 'POST', headers: { Authorization: `Bearer ${tok}` } }); } catch { /* השרת לא זמין */ }
}

/** מי מחובר: עובד (שם תצוגה) או הטוקן המשותף (owner). */
export interface Me { actor: string; kind: 'user' | 'owner'; name: string; /** critic 179: עובד מחובר בתפקיד בעלים */ owner?: boolean }

export interface Health { status: string; dry_run: boolean; sms_provider: string; channels: string[]; /** REQUIRE_USER_LOGIN=1 ⇒ אין קוד משותף */ login_required?: boolean; /** מבקר 306 K: סימולציית תשובת לקוח זמינה (הדגמה בלבד) */ demo_sim?: boolean }
/** בקאנד חי? רק אם מצהיר dry_run — אחרת מסרבים להתחבר (מעקה: הממשק לא מדבר עם שרת ששולח באמת). */
export async function detectBackend(): Promise<Health | null> {
  try {
    const ctl = new AbortController();
    const t = setTimeout(() => ctl.abort(), 1500);
    const h = await j<Health>('/health', { signal: ctl.signal });
    clearTimeout(t);
    return h.status === 'ok' && h.dry_run === true ? h : null;
  } catch { return null; }
}

export interface DashRow {
  invoice_id: number; number: string; customer: string; phone: string; email: string;
  customer_id?: number; paused_reason?: string | null;
  /** גבי עיצוב: מצב המייל — 'bounced' (חזר) / 'spam' (סומן ספאם) / null. חסר בשרת ישן. */ email_state?: 'bounced' | 'spam' | null;
  /** d018a41: מועד מוערך (הנפקה+30) */ due_estimated?: boolean;
  source?: 'api' | 'csv';
  amount_agorot: number; currency: string; due: string | null; status: 'open' | 'closed' | string;
  days_overdue: number; reminders_sent: number;
  /** הפעלה 137: התזכורת האחרונה שבאמת יצאה (מתי ובאיזה ערוצים). חסר בשרת ישן. */
  last_sent?: null | { sent_at: string | null; channels: string[]; unknown?: boolean; not_sent?: boolean };
  last_reminder: null | { id: number; step: number; status: string; template_key: string; sent_at: string | null; block_reason: string | null;
    /** הפעלה 159: תזכורת מאושרת שהסכום שלה השתנה במקור. חסר בשרת ישן. */ amount_drift?: { was_text: string | null; now_text: string } | null;
    /** מנהל 448: מאושרת וממתינה — למה לא יצאה (trial_expired / restore_hold / outside_window). חסר בשרת ישן. */ queued_reason?: string | null;
    /** מנהל 449: בתור מאז (YYYY-MM-DD) + ימים שלמים עד approval_expired. null כשאין queued_reason; חסר בשרת ישן. */
    queued_since?: string | null; queued_days_left?: number | null };
  customer_block: string | null;
  hold_with?: string | null;   // q26-10: מי כתב/ה מאותה כתובת (כש-customer_block = shared_contact_hold)
}
/** סיכום למטבע שאינו ₪ (app/service.py _other_currency). הסכומים ב-totals הם ₪ בלבד. */
export interface OtherCurrency { currency: string; open_invoices: number; open_agorot: number; overdue_agorot: number; at_risk_agorot: number; collected_agorot: number }
import type { SendWindow } from './lib/holidays.ts';
import type { CsvFreshness } from './lib/csvFreshness.ts';
import type { SmsOutage } from './lib/smsOutage.ts';
export interface Dashboard {
  today: string;
  totals: { open_invoices: number; open_agorot: number; overdue_agorot: number; closed_invoices: number; pending_approval: number; sent_sms: number; sent_email: number; sent_owner?: number; owner_inbox: number;
    other_currency?: OtherCurrency[];
    collected_agorot?: number; recovery_rate_pct?: number; avg_days_overdue?: number; at_risk_agorot?: number;
    reminders_sent?: number; customers_messaged?: number; reply_rate_pct?: number;
    /** חשבוניות CSV פתוחות שלא הופיעו בייבוא האחרון — אולי כבר שולמו */ csv_unverified?: number;
    /** critic סבב 79: חשבוניות פתוחות שממתינות לאישור בעל העסק (שער רשימת הפתוחות). חסר בשרת ישן. */ open_unreviewed?: number };
  series?: WeekPoint[];
  invoices: DashRow[];
  /** חלון השליחה + פקיעת לוח החגים (critic סבב 119). חסר בשרת ישן. */
  send_window?: SendWindow;
  /** critic סבב 177: עצירת שליחה אחרי שחזור מגיבוי (null = אין). חסר בשרת ישן. */
  restore_hold?: RestoreHold | null;
  /** b050cc8: עסק CSV — טריות הקובץ (null למקור אחר). חסר בשרת ישן. */
  csv_freshness?: CsvFreshness | null;
  /** 2902654a: שני ספקי ה-SMS נכשלים מעל שעה (null = אין). חסר בשרת ישן. */
  sms_outage?: SmsOutage | null;
}
export interface RestoreHold { restored_at: string; ledger_applied: number }
export interface PreviewMsg {
  channel: 'sms' | 'email'; provider: string; to: string; body: string;
  request: { headers?: Record<string, string> };
  length?: { chars: number; encoding: string; segments: number };
}
export interface AmountCheck { number: string; amount_agorot: number; usual_agorot: number; currency: string }
export interface Preview { reminder_id: number; status: string; /** critic סבב 56: גיבוב הנוסח שהוצג ⇒ seen_hash באישור */ body_hash?: string; block_reason: string | null; template_key: Step; scheduled_for: string; messages: PreviewMsg[]; /** מנהל 603: payload פגום ⇒ אין הודעות */ corrupt?: boolean; amount_check?: AmountCheck[];
  /** הפעלה 135: תזכורת מאוחדת — כל המספרים, כמה חשבוניות, הסה״כ לפי מטבע, והאם יש בה חשבונית מ-CSV */
  needs_confirm_open?: boolean; numbers?: string[]; invoice_count?: number; total_text?: string;
  /** הפעלה 154: תזכורת מאושרת שהסכום שלה השתנה במקור (הנוסח עדיין על הסכום הקודם, ולא יישלח כך) */
  amount_drift?: { was_text: string | null; now_text: string } | null;
  /** d018a41: מספרי החשבוניות בתזכורת שהמועד שלהן מוערך */ due_estimated?: string[];
  /** מנהל 365: קטין/מצוקה/משפטי מכתובת משותפת ⇒ «אף אחד מהם» */ shared_warning?: unknown;
  /** מנהל 543: שם הלקוח נתפס במסנן הניסוח והושמט מהפנייה («שלום,») */ name_omitted?: boolean }
/** תזכורת שממתינה לאישור, לפי חשבונית העוגן. count/totalText רק כשהתזכורת כוללת יותר מחשבונית אחת. */
export interface PendingRef { reminderId: number; block: string | null; count?: number; totalText?: string;
  /** הפעלה 171: תזכורת מאוחדת — מזהי כל החשבוניות שבה (כולל העוגן), לחיפוש בתור לפי כל מספר */
  ids?: string[];
  /** גבייה עיצוב (מבקר 333): הבטחה שעבר מועדה בלי תשלום — תאריך ISO */
  promiseLapsed?: string;
  /** גבי עיצוב 22.12 (741/743): התאריך שהלקוח/ה נקב/ה בהבטחה (ISO) — רק כשנאמר */
  promiseSaid?: string;
  /** גבי עיצוב 23.12 (מבקר 760): הסכום החלקי שהובטח, מפורמט («500 ₪») — רק בהבטחה על חלק מהחוב */
  promiseAmount?: string;
  /** גבי עיצוב 23.12 (משפט §6): יום הטענה «שילמתי לחשבון שגוי» לפני התזכורת הזו (ISO) */
  wrongAccount?: string }
export interface PendingRow { id: number; invoice_id: number; invoice_ids?: number[]; block_reason: string | null; invoice_count?: number; total_text?: string;
  /** גבייה עיצוב (מבקר 333): תאריך הבטחת תשלום שעבר בלי תשלום (ISO). רק כשנכון; חסר בשרת ישן. */
  promise_lapsed?: string;
  /** גבי עיצוב 22.12 (מבקר 741/743): התאריך שהלקוח/ה נקב/ה (ISO). רק כשנאמר; חסר בשרת ישן. */
  promise_said?: string;
  /** גבי עיצוב 23.12 (מבקר 760): הסכום החלקי שהובטח, מפורמט. רק בהבטחה חלקית; חסר בשרת ישן. */
  promise_amount_text?: string;
  /** גבי עיצוב 23.12 (משפט 23.12 §6): «שילמתי לחשבון שגוי» לפני התזכורת הזו — יום הטענה (ISO). רק כשנכון. */
  wrong_account_claim?: string }
export interface Plan { id: number; customer_id: number; invoice_id: number; status: string; installments: { n: number; due: string; amount_agorot: number }[]; amount_check?: AmountCheck[]; progress?: PlanProgress | null; currency?: string; offer_queued?: boolean; queued_reason?: string; queued_since?: string | null; queued_days_left?: number | null; /** מנהל 599: installments פגום ב-DB ⇒ installments=[] ו-progress=null (השורה לא מוצגת בלוח). חסר בשרת ישן. */ corrupt?: boolean; /** מנהל 686: «הוחמץ» והתזכורות לא חזרו (opted_out / exhausted / promise / paused). חסר ⇒ חזרו. */ reminders_held?: string;
  /** מנהל 628 (מבקר 408 · AAAAAA): הצעה (proposed) ללקוח מסומן ר-6 — תיאור הסימון; השרת דוחה את האישור. חסר בשרת ישן. */
  owner_hold?: string }
export interface Draft {
  id: number; customer_id: number; customer: string; channel: 'sms' | 'email'; to_addr: string; body: string;
  intent: string; status: 'pending_approval' | 'needs_owner' | string; escalate: 'urgent' | 'normal' | 'none' | string;
  owner_summary: string; owner_actions: string[]; /** מנהל 600: owner_actions פגום ב-DB ⇒ true והוראת בדיקה ידנית. חסר בשרת ישן. */ corrupt?: boolean; plan_id: number | null; created_at: string;
  amount_check?: AmountCheck[];
  /** מנהל 622: הלקוח בהשהיה (מצוקה/עו״ד/מחלוקת) והטיוטה כוללת גבייה ⇒ אישור מפורש (confirm_pause). חסר בשרת ישן. */
  pause_check?: string | null;
  /** מנהל 625 (WWWWW): הלקוח מסומן ר-6 (קטין/ה · נפטר/ה · חדלות פירעון) ⇒ כל אישור (גם טיוטת מערכת, מנהל 626) רק עם confirm_hold. חסר בשרת ישן. */
  hold_check?: string | null;
  /** הכרעת Grok 16.12: כרטיס «אל תפנו אליי» ⇒ 'owner_opt_out' (הסרה = הפעולה המומלצת). חסר בשרת ישן / בכרטיס אחר. */
  route?: 'owner_opt_out' | null;
  /** status=approved בלבד: למה עוד לא נשלח (outside_window / trial_expired / restore_hold / retry) */
  queued_reason?: string; decided_at?: string | null;
  /** מנהל 450: בתור מאז + ימים שלמים עד חזרה לאישור / ביטול (inbox._queued_age). חסר בשרת ישן. */
  queued_since?: string | null; queued_days_left?: number | null;
  /** מנהל 562: תגי מנוע מותרים לכרטיס (inbox._CARD_TAGS) — paid_foreign_currency · owner_hold_money · hard_pause_money (623). חסר בשרת ישן. */
  /** מנהל 623 (מבקר 405 · VVVVV): תיאור חי של השהיית הלקוח (מצוקה/עו״ד/מחלוקת/«מסומן/ת: …») — לכל כרטיס, גם בלי גבייה. חסר בשרת ישן. */
  customer_pause?: string | null;
  tags?: string[];
  /** גבי עיצוב 25.12 (שארית 905 (ג)): היתרה שהלקוח/ה נקב/ה, מעוצבת במטבע החוב (רק עם התג stated_remainder). חסר בשרת ישן. */
  stated_remainder_text?: string | null;
}
export interface InboundResult { intent: string; escalate?: boolean; escalation?: string; auto_reply?: string | null; draft_id?: number | null; owner_summary?: string; owner_actions?: string[] }
export interface OutMsg { id: string; channel: 'sms' | 'email'; to: string; body: string }

/** critic סבב 79: שער «אישור רשימת הפתוחות» — בלי אישור אין תזכורת. */
export interface OpenItem { id: number; number: string; customer: string; amount_agorot: number; currency: string; due: string | null; source: string;
  /** d018a41: אין מועד במקור ⇒ הנפקה+30; ניתן לתיקון באישור */ due_estimated?: boolean }
export interface OpenList { enabled: boolean; pending: OpenItem[]; confirmed: OpenItem[]; planned?: number[]; already_closed?: number[] }

import type { ContactCoverage } from './lib/contactCoverage.ts';

export const api = {
  /** H10 · R4 (גבי חיבורים a9fa8f7f): כיסוי פרטי הקשר של החשבוניות הפתוחות — מספרים בלבד. */
  contactCoverage: () => j<ContactCoverage>('/contact-coverage'),
  openList: () => j<OpenList>('/open-list'),
  /** stillOpen ⇒ מותר לתזכר · paid ⇒ שולם מחוץ למערכת: נסגר כאן ולא יתוזכר */
  confirmOpenList: (stillOpen: number[], paid: number[], due: Record<string, string> = {}) =>
    j<OpenList>('/open-list/confirm', { method: 'POST', body: JSON.stringify({ still_open: stillOpen, paid, ...(Object.keys(due).length ? { due } : {}) }) }),
  me: () => j<Me>('/auth/me'),
  dashboard: () => j<Dashboard>('/dashboard'),
  // invoice_id = העוגן של תזכורת מאוחדת; invoice_ids = כל החשבוניות שבהודעה
  pending: () => j<PendingRow[]>('/reminders?status=pending_approval&view=summary'),
  preview: (rid: number) => j<Preview>(`/reminders/${rid}/preview`),
  /** confirmOpen: לחשבונית מ-CSV בעל העסק מאשר במפורש שהסכום עדיין פתוח (השרת מחייב; תוקף 24 ש׳). */
  /** confirmAmount (הפעלה 123): סכום חריג מאוד מהרגיל ללקוח — בעל העסק מאשר במפורש שהסכום נכון (השרת מחייב). */
  approve: (rid: number, confirmOpen = false, confirmAmount = false, seenHash?: string) => {
    // critic סבב 56: seen_hash = הנוסח שבעל העסק ראה. השרת מסרב אם התזכורת נבנתה מחדש מאז (סכום אחר)
    const body = { ...(confirmOpen ? { confirm_open: true } : {}), ...(confirmAmount ? { confirm_amount: true } : {}), ...(seenHash ? { seen_hash: seenHash } : {}) };
    return j<unknown>(`/reminders/${rid}/approve`, { method: 'POST', ...(Object.keys(body).length ? { body: JSON.stringify(body) } : {}) });
  },
  dispatch: () => j<{ dry_run: true; sent: unknown[]; held?: string | null }>('/dispatch', { method: 'POST' }),
  // הפעלה 181: רק מה שהדשבורד מציג (6 האחרונות) — לא כל היומן בכל רענון
  outbox: (limit = 6) => j<{ dry_run: true; messages: OutMsg[]; total?: number }>(`/outbox?limit=${limit}`),
  resume: (cid: number) => j<unknown>(`/customers/${cid}/resume`, { method: 'POST' }),
  // מנהל 490 (מבקר 307🟡 M): «שולם מחוץ למערכת» ב-/app/ החי — אותו מסלול של /ui (סוגר + מבטל תזכורות + audit)
  // גבי עיצוב 26.12 (905 ג): הממשק תמיד מבקש בדיקה (confirm_full:false) ⇒ יתרה מוצהרת = 409 needsConfirm; אחרי אישור — true
  markPaid: (iid: number, confirmFull = false) => j<{ number?: string; stated_remainder_text?: string | null }>(`/invoices/${iid}/mark-paid`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ confirm_full: confirmFull }) }),
  /** גבי עיצוב 27.12: «ביטול» בהודעה שאחרי «שולם» — מנהל 570 (בעל העסק בלבד; החשבונית חוזרת לגבייה) */
  unmarkPaid: (iid: number) => j<unknown>(`/invoices/${iid}/unmark-paid`, { method: 'POST' }),
  /** מנהל 310: בקשת עיון — כל המידע על לקוח אחד (קריאה בלבד; נרשם ב-access_log וב-audit בשרת) */
  customerData: (cid: number) => j<Record<string, unknown>>(`/customers/${cid}/data`),
  /** מנהל 429 (מבקר 259🟡): ייצוא כל נתוני העסק + יומן הביקורת המלא — בעל העסק בלבד (403 לעובד/ת), נרשם ב-audit */
  businessExport: () => j<Record<string, unknown>>('/export'),
  /** critic סבב 172ב: מרשם בקשות עיון/תיקון/מחיקה + סגירה עם תיעוד (השרת דורש ≥5 תווים) */
  /** מנהל 634: יומן פעולות — 200 אחרונות; all=true ⇒ המלא (בעל העסק בלבד, 403 לעובד/ת, נרשם ב-audit) */
  audit: (all = false) => j<AuditRow[]>(all ? '/audit?all=1' : '/audit'),
  dsr: () => j<DsrRow[]>('/dsr'),
  dsrDone: (id: number, note: string) => j<DsrRow>(`/dsr/${id}/done`, { method: 'POST', body: JSON.stringify({ note }) }),
  plans: () => j<Plan[]>('/plans'),
  ownerInbox: () => j<OwnerMsg[]>('/owner/inbox'),
  /** critic סבב 177ב: חידוש שליחה אחרי שחזור — בעל העסק בלבד (403 לעובד), תיעוד ≥5 תווים (422) */
  releaseRestoreHold: (note: string) => j<unknown>('/owner/restore-hold/release', { method: 'POST', body: JSON.stringify({ note }) }),
  /** מנהל 328: צוות ותפקידים — בעל העסק בלבד (403 לעובד; 422 לבעלים האחרון / השבתה עצמית) */
  team: () => j<Team>('/team'),
  setRole: (uid: number, role: Role) => j<Team>(`/team/${uid}/role`, { method: 'POST', body: JSON.stringify({ role }) }),
  deactivate: (uid: number) => j<Team>(`/team/${uid}/deactivate`, { method: 'POST' }),
  reactivate: (uid: number) => j<Team>(`/team/${uid}/reactivate`, { method: 'POST' }),
  /** Grok 8.12 (מבקר 382): איפוס כניסה לעובד/ת אחר/ת — בעל העסק בלבד; 422 לעצמכם / למושבת/ת */
  resetLogin: (uid: number) => j<TeamReset>(`/team/${uid}/reset-login`, { method: 'POST' }),
  /** מנהל 706: אישור-מחדש (סיסמה + קוד אימות של המחובר/ת) ⇒ חלון קצר לפעולות צוות רגישות. 403 = שגוי · 429 = ננעל זמנית */
  reauth: (password: string, code: string) => j<{ ok: boolean; minutes: number }>('/auth/reauth', { method: 'POST', body: JSON.stringify({ password, code }) }),
  ownerDone: (id: number) => j<unknown>(`/owner/inbox/${id}/done`, { method: 'POST' }),
  /** critic סבב 192 (q22-04): הכרעה על DSN שלא אומת — confirm=true ⇒ הכתובת נחסמת למייל · false ⇒ המיילים חוזרים */
  /** הכרעת ראש צוות q21-19: approve=true ⇒ ההשהיה עד המועד המבוקש · false ⇒ נשאר 14 יום, ואז התזכורות חוזרות */
  promiseRequest: (cid: number, approve: boolean) => j<PromiseDecision>(
    `/customers/${cid}/promise-request`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ approve }) }),
  /** מנהל 405 (מבקר 240א): «זה אדם אחר» — ביטול הסרה שעברה בירושה מקובץ (בעל העסק בלבד; השרת: 403 לעובד/ת) */
  /** מנהל 416 (מבקר 249): «כולן באמת שולמו» על כרטיס api_mass_vanish (בעל העסק בלבד; עובד/ת ⇒ 403) */
  /** מנהל 756: «בדקתי — חדש תזכורות» על כרטיס בדיקת זיכוי ⇒ חידוש ללקוח + הכרטיס יורד (פעולה אחת בשרת). */
  resumeCreditReview: (id: number) => j<{ id: number; done: boolean; resumed: boolean }>(`/owner/inbox/${id}/resume-credit-review`, { method: 'POST' }),
  acceptMassClose: (id: number) => j<{ id: number; closed: number }>(`/owner/inbox/${id}/accept-close`, { method: 'POST' }),
  liftInheritedOptout: (cid: number) => j<unknown>(`/customers/${cid}/lift-inherited-optout`, { method: 'POST' }),
  liftWrongNumber: (cid: number) => j<unknown>(`/customers/${cid}/lift-wrong-number`, { method: 'POST' }),
  emailBounce: (cid: number, confirm: boolean) => j<{ customer: number; email: 'blocked' | 'resumed' }>(`/customers/${cid}/email-bounce`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ confirm }) }),
  // critic סבב 149: שיוך כרטיס כתובת משותפת (החלטה 5) — לקוח נבחר, או null = «אף אחד מהם»
  assignShared: (cardId: number, customerId: number | null) => j<unknown>(`/owner/shared-cards/${cardId}/assign`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ customer_id: customerId }) }),
  /** confirmAmount (critic סבב 49): הסדר על סכום חריג — אישור מפורש (השרת מחייב). */
  approvePlan: (pid: number, confirmAmount = false) => j<{ text: string; queued?: boolean; queued_reason?: string; draft_status?: string }>(`/plans/${pid}/approve`, { method: 'POST', ...(confirmAmount ? { body: JSON.stringify({ confirm_amount: true }) } : {}) }),
  drafts: () => j<Draft[]>('/conversation/drafts'),
  /** מבקר 270🟡: תשובות שאושרו וממתינות בתור (שירות עצור / חלון שליחה) — עם queued_reason */
  queuedDrafts: () => j<Draft[]>('/conversation/drafts?status=approved'),
  /** confirmAmount (critic סבב 48): טיוטה עם כסף ללקוח עם סכום חריג — אישור מפורש (השרת מחייב). */
  approveDraft: (id: number, body?: string, confirmAmount = false, confirmPause = false, confirmHold = false) => j<{ status: string; queued_reason?: string }>(`/conversation/drafts/${id}/approve`, { method: 'POST', body: JSON.stringify({ ...(body === undefined ? {} : { body }), ...(confirmAmount ? { confirm_amount: true } : {}), ...(confirmPause ? { confirm_pause: true } : {}), ...(confirmHold ? { confirm_hold: true } : {}) }) }),
  rejectDraft: (id: number) => j<unknown>(`/conversation/drafts/${id}/reject`, { method: 'POST' }),
  /** critic סבב 97: בעל העסק קרא בקשת הסרה שהמנוע לא זיהה ⇒ מסיר את הלקוח (סופי, כמו קישור ההסרה). */
  optOut: (cid: number) => j<unknown>(`/customers/${cid}/opt-out`, { method: 'POST' }),
  settings: () => j<DesignSettings>('/settings'),
  saveSettings: (patch: Record<string, unknown>) => j<DesignSettings>('/settings', { method: 'PUT', body: JSON.stringify(patch) }),
  /** גבי חיבורים: הקובץ נשלח כבייטים (File/Blob) — Excel עברי שומר Windows-1255/UTF-16, והשרת מזהה את הקידוד.
   *  `file.text()` פענח תמיד כ-UTF-8 ⇒ העברית הפכה ל-� ⇒ «חסרות עמודות חובה». */
  importCsv: (csv: Blob | string) => j<{ imported: number; credits?: number; closed?: number; date_order?: string; /** מנהל 681: מספרי חשבוניות שנקלטו בלי מועד (לא תצא תזכורת) */ no_due?: string[]; /** 3a8f8b1a: שם עמודה עמומה («תאריך תשלום») שפורשה כמועד; ריק ⇒ לא פורשה */ due_guessed?: string; /** מנהל 743: מספר בקובץ שזוהה כחשבונית קיימת למרות אפסים מובילים שונים (Excel) */ number_aliases?: { file: string; existing: string }[]; /** H10 · R4: כיסוי פרטי קשר אחרי הייבוא (חסר בשרת ישן) */ contacts?: ContactCoverage | null; amount_check?: AmountCheck[]; rejected: { row: number; reason: string }[] }>('/settings/source/csv',
    { method: 'POST', body: csv, headers: { 'Content-Type': 'text/csv' } }),
  inbound: (channel: 'sms' | 'email', sender: string, text: string) =>
    j<InboundResult>('/inbound', { method: 'POST', body: JSON.stringify({ channel, sender, text }) }),
};

/** עמוד החייב — ציבורי (בלי טוקן), מינימום מידע. */
export interface PayerView {
  code: string; business: string; number: string; amount: string; amount_agorot: number; currency: string;
  due: string | null; open: boolean; opted_out: boolean; can_pay: boolean; methods: PayMethod[]; plan_options: number[]; dry_run: boolean;
  pay_host?: string; pay_provider?: string;
  /** critic 15.1/2.12: הודעה מאוחדת ⇒ כל החשבוניות שבה (לפי מועד) + סה״כ. אחת ⇒ invoices.length===1 */
  invoices?: PayerInvoice[]; count?: number; total?: string; total_agorot?: number;
  /** קישור תשלום אחד לכולן (עמוד קבוע של העסק) ⇒ כפתור אחד; אחרת כפתור לכל חשבונית */
  pay_shared?: boolean;
  /** critic 166: השהיה מגינה (קטין/מצוקה/פטירה/חדלות פירעון) ⇒ בלי תשלום/פריסה/«שילמתי»; הסרה נשארת */
  held?: boolean;
  /** ר-13: «למה קיבלתם» ופרטיות — אותו מקור כמו /p ו-/u בשרת (legal.privacy_points) */
  legal?: { why: string; controller: string; use: string; retention: string; hold?: string; contact: string; label: string };
}
export interface PayerInvoice { number: string; due: string | null; amount: string; amount_agorot: number; code: string; can_pay: boolean }
// review חור 4: כפתור ניטרלי אחד לעמוד התשלום של העסק (בלי Bit/Apple — סימני מסחר)
export type PayMethod = 'page';
export const payer = {
  view: (code: string) => j<PayerView>(`/api/pay/${encodeURIComponent(code)}`),
  act: (code: string, action: 'paid' | 'plan' | 'stop', installments?: number) =>
    j<{ action: string; ok: boolean }>(`/api/pay/${encodeURIComponent(code)}/${action}`, { method: 'POST', body: JSON.stringify(installments ? { installments } : {}) }),
  goUrl: (code: string, m: PayMethod) => `${base}/pay/${encodeURIComponent(code)}/go?method=${m}`,
};

export const BLOCK_LABEL: Record<string, string> = {
  no_contact: 'אין נייד או מייל תקין', no_payment_link: 'אין קישור תשלום מאובטח',
  opted_out: 'הלקוח ביקש הסרה',
  // מבקר 263: הסרה שעברה עם חשבונית מפרטי קשר קודמים — הלקוח הזה לא ביקש (אין שליחה עד הכרעתכם)
  inherited_optout: 'חשבונית עברה מפרטי קשר שביקשו הסרה — הלקוח לא ביקש, מוחזק עד אישורכם', disputed: 'במחלוקת', plan_active: 'בהסדר תשלומים', paid_claim: 'טוען ששילם — לבדיקתך',
  credit_review: 'זיכוי לא משויך — לבדיקתך',
  // critic סבב 64: הלקוח כתב והודעתו ממתינה לך ⇒ אין תזכורות עד שתענה או תסגור את הכרטיס
  awaiting_owner: 'הלקוח כתב לך — התזכורות ממתינות לתשובה שלך',
  // סט #26 q26-10: לקוח אחר על אותו טלפון/מייל כתב — לא הלקוח הזה (התווית המלאה עם השם: holdLabel)
  shared_contact_hold: 'הטלפון משותף עם לקוח אחר — ממתין להכרעתכם על ההודעה שלו/שלה',
  compliance: 'הנוסח נחסם במסנן הניסוח — לתקן את שם העסק או את הנוסח',
  no_reply_to: 'ללקוח יש רק מייל ולא הוגדרה כתובת תשובה לעסק — להגדיר בהגדרות',
  // מנהל 565: שם העסק סומן כפרסומי ועוד לא אושר — אישור חד-פעמי בהגדרות משחרר
  business_name_ack: 'שם העסק נראה כמו פרסומת ועוד לא אושר — לאשר אותו פעם אחת בהגדרות',
  // מנהל 734: שם העסק הנוכחי לא עובר את בדיקות ההגדרות של היום — זהה ל-BLOCK ב-app/ui.html
  business_name_invalid: 'שם העסק לא עובר את בדיקות ההגדרות (למשל כתובת אתר בתוך השם) — לתקן אותו בהגדרות',
  sms_sender_unverified: 'שם השולח ב-SMS עוד לא אומת אצל ספק ה-SMS ואין ללקוח מייל תקין — להוסיף מייל או להמתין לאימות',
  // מנהל 609: תזכורת שנתוניה נפגמו בוטלה (באישור או בריצת השליחה) — זהה ל-BLOCK ב-app/ui.html
  payload_corrupt: 'נתוני התזכורת היו פגומים — בוטלה ולא נשלחה. התכנון הבא ייצור תזכורת חדשה',
};

/** מנהל 609: התצוגה המקדימה חזרה עם corrupt:true (603) — אין נוסח להציג ⇒ אין אישור. זהה ל-app/ui.html. */
export const REMINDER_CORRUPT = 'נתוני התזכורת פגומים — אין נוסח להציג, ולכן אי אפשר לאשר אותה. דחו אותה, והתכנון הבא ייצור תזכורת חדשה.';
/** מנהל 609: אפשר לאשר רק תצוגה שיש בה נוסח תקין (טהור — נבדק ב-tests/lib.check.ts). */
export const previewApprovable = (pv: Pick<Preview, 'corrupt'> | null | undefined) => !!pv && !pv.corrupt;

/** מנהל 322: תזכורת **מאושרת** שלא יצאה כי הרענון מול המקור נכשל (ר-4). לא חסימה ולא «לאשר מחדש» —
 *  השרת מנסה שוב בכל ריצה. היה: /app/ לא הציג כלום, ו-/ui הציג «מושהה עד שתבדקו». זהה ל-BLOCK ב-app/ui.html. */
export const REFRESH_LABEL: Record<string, string> = {
  refresh_failed: 'מאושרת, ממתינה: לא הצלחנו לוודא את הסכום מול מערכת החשבוניות. ננסה שוב אוטומטית',
  refresh_page_cap: 'מאושרת, ממתינה: יותר מ-10,000 קבלות/זיכויים מאז תאריך החשבונית, אי אפשר לוודא שלא שולמה. לבדוק ידנית',
};

/** critic סבב 32: סיבות שבהן התזכורת רק **חזרה לאישור** (השרת מאשר אותן). הממשק השבית אותן כ«חסום». */
export const REAPPROVE_LABEL: Record<string, string> = {
  approval_expired: 'האישור הקודם פג (חיכה יותר מ-7 ימים) — לאשר מחדש',
  approval_invalidated: 'הנוסח השתנה מאז האישור — לאשר מחדש',
  amount_changed: 'הסכום התעדכן מהמקור — לבדוק ולאשר מחדש',
  // מנהל 683: זהה ל-REAPPROVE ב-app/ui.html
  due_moved: 'מועד התשלום של אחת החשבוניות נדחה, והיא הוצאה מההודעה — לבדוק ולאשר מחדש',
  amount_check: 'סכום חריג מאוד מהרגיל ללקוח — לבדוק שהוא נכון ולאשר במפורש',
  sms_sender_unverified_email: 'שם השולח ב-SMS עוד לא אומת — התזכורת תישלח במייל במקום SMS. לבדוק ולאשר',
  csv_stale: 'עברו יותר מ-24 שעות מאישור «הסכום עדיין פתוח» — לוודא שוב ולאשר מחדש',
  csv_missing_from_import: 'החשבונית לא הופיעה בייבוא ה-CSV האחרון (אולי שולמה?) — לבדוק ולאשר מחדש',
  csv_not_in_source: 'החשבונית הגיעה מהקובץ (לפני המעבר למערכת החשבוניות) ולא נמצאה שם — שולמה? לסמן «שולם»; עדיין פתוחה? לאשר מחדש',
  csv_from_previous_source: 'החשבונית הגיעה מהמקור הקודם (לפני המעבר לקובץ) ועוד לא הופיעה בקובץ — להעלות קובץ שכולל אותה, או לסמן «שולם»',
  api_from_previous_source: 'החשבונית הגיעה ממערכת החשבוניות הקודמת (לפני המעבר) ולא נמצאה בחדשה — שולמה? לסמן «שולם»; עדיין פתוחה? לאשר מחדש',
};

/** הפעלה 160: לטבלת החשבוניות של /app/. התווית זהה ל-DRIFT ב-app/ui.html (נעול בבדיקה); ההסבר מקביל ל-driftText שם. */
export const DRIFT_LABEL = 'הסכום השתנה במקור, תחזור לאישורך';
export const driftText = (d: { was: string | null; now: string }) =>
  `הסכום במקור השתנה${d.was ? ` מ-${d.was}` : ''} ל-${d.now} אחרי שאישרתם. התזכורת לא תישלח על הסכום הקודם: לפני השליחה היא תחזור אליכם לאישור עם הסכום המעודכן.`;

/** 'hard' = אסור לאשר (כפתור מושבת) · 'reapprove' = מותר, עם הסבר · 'refresh' = כבר אושרה, ממתינה לרענון מול המקור · null = אין. לא מוכר ⇒ 'hard' (שמרני). */
/** סט #26 q26-10: «הטלפון משותף עם {שם} — ממתין להכרעתכם על ההודעה שלו/שלה» (במקום «הלקוח כתב לך»). */
export function holdLabel(block: string, holdWith?: string | null): string {
  if (block === 'shared_contact_hold' && holdWith) return `הטלפון משותף עם ${holdWith} — ממתין להכרעתכם על ההודעה שלו/שלה`;
  return BLOCK_LABEL[block] ?? block;
}

export function blockKind(b: string | null | undefined): 'hard' | 'reapprove' | 'refresh' | null {
  if (!b) return null;
  if (b in REFRESH_LABEL) return 'refresh';   // מנהל 322: מאושרת וממתינה לרענון — לא «⛔ חסום: refresh_failed»
  return b in REAPPROVE_LABEL ? 'reapprove' : 'hard';
}

/** ממיר את תמונת המצב של הבקאנד למודל של הממשק. טהור (נבדק ב-tests). */
export function fromDashboard(d: Dashboard, pending: PendingRow[]) {
  const customers: Customer[] = [];
  const invoices: Invoice[] = [];
  const pendingBy = new Map<string, PendingRef>();
  for (const p of pending) pendingBy.set(String(p.invoice_id), { reminderId: p.id, block: p.block_reason,
    ...((p.invoice_count ?? 1) > 1 ? { count: p.invoice_count, totalText: p.total_text } : {}),
    ...((p.invoice_ids?.length ?? 0) > 1 ? { ids: p.invoice_ids!.map(String) } : {}),
    ...(p.promise_lapsed ? { promiseLapsed: p.promise_lapsed } : {}), ...(p.promise_said ? { promiseSaid: p.promise_said } : {}),
    ...(p.promise_amount_text ? { promiseAmount: p.promise_amount_text } : {}),
    ...(p.wrong_account_claim ? { wrongAccount: p.wrong_account_claim } : {}) });
  // הפעלה 136: שאר החשבוניות של תזכורת מאוחדת (לא העוגן) ⇒ מזהה חשבונית העוגן, כדי לסמן אותן «בתזכורת מאוחדת»
  const mergedBy = new Map<string, string>();
  for (const p of pending) for (const iid of p.invoice_ids ?? []) if (iid !== p.invoice_id) mergedBy.set(String(iid), String(p.invoice_id));
  for (const r of d.invoices) {
    const cid = `c${r.invoice_id}`;
    customers.push({ id: cid, name: r.customer, phone: r.phone || undefined, email: r.email || undefined, optedOut: r.customer_block === 'opted_out' || r.customer_block === 'inherited_optout',
      backendId: r.customer_id, paused: r.paused_reason ?? null, emailState: r.email_state ?? null });
    const status: InvoiceStatus = r.status !== 'open' ? 'paid'
      : r.customer_block === 'disputed' ? 'disputed'
      : r.customer_block === 'paid_claim' || r.customer_block === 'plan_active' ? 'promised'
      : r.reminders_sent > 0 ? 'reminded' : 'open';
    // הפעלה 137: המועד והערוץ מ-last_sent (מה שיצא בפועל). last_reminder הוא השלב הגבוה, ויכול להיות
    // טיוטה בתור בלי sent_at ⇒ פעם הוצג כאן התאריך של היום. שרת ישן (בלי last_sent) ⇒ כמו קודם.
    const ls = r.last_sent;
    const sentChannels = (ls?.channels ?? []).filter((c): c is Channel => c === 'sms' || c === 'email');
    const at = (ls !== undefined ? ls?.sent_at ?? '' : r.last_reminder?.sent_at ?? d.today).slice(0, 10);
    const channel: Channel = sentChannels.length && !sentChannels.includes('sms') ? 'email' : 'sms';
    const reminders: Reminder[] = Array.from({ length: r.reminders_sent }, (_, i) => ({ at, step: STEP_ORDER[Math.min(i, 3)], channel, status: 'sent' }));
    // critic סבב 53: הניסיון האחרון נקטע (send_unknown) ⇒ לא מציגים תאריך/ערוץ של תזכורת ישנה יותר
    const lastSent = ls ? { at: at || null, channels: sentChannels, unknown: !!ls.unknown, ...(ls.not_sent ? { notSent: true } : {}) } : undefined;
    // הפעלה 160: כמו טבלת החובות ב-/ui — רק לחשבונית פתוחה שהלקוח שלה לא מושהה (שם הסטטוס הוא ההשהיה)
    const drift = r.status === 'open' && !r.customer_block ? r.last_reminder?.amount_drift : null;
    const lr = r.last_reminder;
    const refreshNote = r.status === 'open' && lr?.status === 'approved' && lr.block_reason ? REFRESH_LABEL[lr.block_reason] : undefined;
    // מנהל 448 (מבקר 274ℹ️): מאושרת ונשארה בתור ⇒ «⏳ אושרה, טרם נשלחה: <סיבה>» (לא רק באנר העצירה)
    const heldNote = r.status === 'open' && !drift ? reminderHeldNote(lr) : undefined;
    const blockNote = r.customer_block ? holdLabel(r.customer_block, r.hold_with) : refreshNote ?? heldNote;
    invoices.push({
      id: String(r.invoice_id), source: r.source === 'csv' ? 'csv' : 'api', number: r.number, customerId: cid, amount: r.amount_agorot / 100,
      issuedAt: r.due ?? d.today, dueAt: r.due ?? d.today, dueEstimated: !!r.due_estimated, status, payUrl: '', reminders, note: blockNote,
      ...(r.currency && r.currency !== 'ILS' ? { currency: r.currency } : {}),
      ...(lastSent ? { lastSent } : {}),
      ...(heldNote && !r.customer_block ? { queued: true } : {}),
      ...(drift ? { amountDrift: { was: drift.was_text, now: drift.now_text, ...(r.last_reminder?.id ? { reminderId: r.last_reminder.id } : {}) } } : {}),
    });
  }
  return { customers, invoices, pendingBy, mergedBy, today: d.today };
}
