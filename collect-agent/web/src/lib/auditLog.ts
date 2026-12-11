// מנהל 634 («הבא» 5 של 627–633): מסך «יומן פעולות» — קריאה מ-GET /audit (200 אחרונות; בעל העסק: ?all=1 = המלא).
// עד עכשיו היומן היה רק API/ייצוא, ובעל העסק לא ראה בממשק מי אישר שליחה לקטין/ה (overrides, 632), מי נחסם/ה
// (owner_hold_send_refused, *_refused) ומה קרה בלילה. כאן: תצוגה טהורה — תווית עברית, קבוצה, «דורש תשומת לב», סינון.
// קוד פעולה לא מוכר ⇒ מוצג כמו שהוא (לא מוסתר). טהור — נבדק ב-tests/audit-log.check.ts; מפתחות AUDIT_LABEL
// נבדקים מול השרת ב-tests/test_mgr634_audit_screen.py (אין תווית לקוד שלא קיים).

export interface AuditRow { id: number; at: string; actor: string; action: string; detail: string | null }

export type AuditGroup = 'send' | 'customer' | 'plan' | 'sync' | 'access' | 'other';
export const AUDIT_GROUP_HE: Record<AuditGroup, string> = {
  send: 'שליחה ואישורים', customer: 'לקוחות וסימונים', plan: 'הסדרי תשלום',
  sync: 'סנכרון ונתונים', access: 'גישה והגדרות', other: 'אחר',
};
export const AUDIT_GROUPS = Object.keys(AUDIT_GROUP_HE) as AuditGroup[];

/** תוויות לפעולות הנפוצות/הרגישות. השאר — קוד הפעולה עצמו. */
export const AUDIT_LABEL: Record<string, string> = {
  approve: 'תזכורת אושרה', reject: 'תזכורת נדחתה', dispatch_dry_run: 'שליחה (dry-run)',
  draft_approved: 'תשובה ללקוח אושרה', draft_rejected: 'תשובה ללקוח נדחתה', draft_sent_dry_run: 'תשובה נשלחה (dry-run)',
  draft_send_error: 'שליחת תשובה נכשלה', draft_stale: 'תשובה התיישנה', send_failed: 'שליחה נכשלה',
  send_unknown: 'לא ידוע אם נשלח', send_unknown_resolved: 'מצב שליחה הוכרע', send_unknown_not_sent: 'שליחה שנקטעה — הספק סירב, לא יצאה',
  max_reminders_reached: 'הגיע למקסימום תזכורות', conversation: 'הודעה מלקוח',
  customer_hold: 'לקוח סומן (השהיה)', resume_customer: 'חידוש תזכורות ללקוח',
  owner_hold_send_refused: 'עובד/ת נחסם/ה משליחה ללקוח מסומן', owner_hold_resume_refused: 'עובד/ת נחסם/ה מחידוש לקוח מסומן',
  legal_hold: 'עצירה משפטית', legal_hold_lift_refused: 'סירוב להסרת עצירה משפטית',
  opt_out: 'הסרה מרשימת התפוצה', opt_out_request: 'בקשת הסרה', owner_opt_out: 'הסרה ע״י בעל העסק',
  pause_expired: 'השהיה הסתיימה', invoice_marked_paid: 'סומן «שולם מחוץ למערכת»', invoice_mark_paid_undone: 'ביטול סימון «שולם»',
  negligible_balance: 'יתרה זניחה — בלי תזכורת',
  paid_mark_still_open: 'סומנה «שולם» ועדיין פתוחה במקור', paid_mark_card_resolved: 'כרטיס «עדיין פתוחה במקור» ירד',
  landing_held: 'דף תשלום ללקוח מסומן', pay_click: 'לחיצה על קישור תשלום',
  dsr_opened: 'בקשת עיון/מחיקה נפתחה', dsr_closed: 'בקשת עיון/מחיקה נסגרה', customer_data_export: 'ייצוא מידע על לקוח',
  shared_contact_assigned: 'כתובת משותפת שויכה',
  plan_proposed: 'הוצע הסדר', plan_approved: 'הסדר אושר', plan_accepted_by_customer: 'הלקוח קיבל הסדר',
  plan_rejected_by_customer: 'הלקוח דחה הסדר', plan_completed: 'הסדר הושלם', plan_missed: 'תשלום בהסדר הוחמץ',
  plan_refused_owner_hold: 'הצעת הסדר ללקוח מסומן נחסמה', plan_offer_sent_after_decision: 'הצעה יצאה אחרי הכרעה',
  sync: 'סנכרון מהמקור', csv_import: 'ייבוא קובץ', csv_import_blocked: 'ייבוא קובץ נחסם', import: 'ייבוא',
  refresh_failed: 'רענון נכשל', gi_webhook: 'עדכון מחשבונית ירוקה', api_mass_vanish: 'חשבוניות רבות נעלמו מהמקור',
  login: 'כניסה', login_failed: 'כניסה נכשלה', logout: 'יציאה',
  audit_export: 'ייצוא יומן הפעולות', audit_export_refused: 'סירוב לייצוא היומן',
  business_export: 'ייצוא נתוני העסק', business_export_refused: 'סירוב לייצוא נתוני העסק', data_export_refused: 'סירוב לייצוא מידע',
  settings_updated: 'הגדרות עודכנו', settings_sensitive_changed: 'הגדרה רגישה שונתה', settings_sensitive_refused: 'סירוב לשינוי הגדרה רגישה',
  team_role_changed: 'תפקיד בצוות שונה', team_deactivated: 'משתמש/ת הושבת/ה', team_reactivated: 'משתמש/ת הופעל/ה מחדש',
  team_credentials_reset: 'פרטי כניסה של משתמש/ת אופסו',
  retention_purge: 'מחיקה לפי מדיניות שמירה',
  plan: 'תכנון תזכורות', open_list_confirmed: 'רשימת הפתוחות אושרה', owner_message_done: 'כרטיס לבעל העסק טופל',
  urgent_owner_email_sent: 'מייל דחוף נשלח לבעל העסק', settings_changed_email_sent: 'התראה על שינוי הגדרות נשלחה',
};

/** קבוצה לפי תחילית — הסדר חשוב (הראשון שמתאים). */
const GROUP_RULES: [RegExp, AuditGroup][] = [
  [/^(plan|open_list_confirmed)$/, 'send'],   // «plan» = תכנון התזכורות הלילי, לא הסדר תשלום
  [/^(plan_|queued_plan)/, 'plan'],
  [/^(login|logout|audit_export|business_export|data_export|settings_|team_|orbit_|secretbox_|owner_bootstrap|email_auth|short_codes)/, 'access'],
  [/^(sync|csv_|api_|import|refresh_|gi_webhook|source_|doc_|invoices_cancelled|currency_|credit_review|no_due_date|demo_clock)/, 'sync'],
  [/^(customer_|resume_customer|owner_hold|legal_hold|opt_out|optout|owner_opt_out|inherited_optout|pause_|landing_|pay_click|invoice_mark|paid_claim|promise_|dsr|shared_|carrier_|retention_|drafts_purged|owner_cards|owner_message|urgent_owner)/, 'customer'],
  [/^(approve|reject|draft|dispatch|send_|sms_|approved_drafts|stopped_drafts|max_reminders|manual_|morning|conversation|reminder_|held_draft|email_)/, 'send'],
];
export const auditGroup = (action: string): AuditGroup => GROUP_RULES.find(([rx]) => rx.test(action))?.[1] ?? 'other';

export const OVERRIDE_HE: Record<string, string> = { hold: 'עקיפת סימון בעל העסק (ר-6)', pause: 'עקיפת השהיה', amount: 'אישור סכום חריג' };

export function parseDetail(detail: string | null): Record<string, unknown> | null {
  if (!detail) return null;
  try { const v: unknown = JSON.parse(detail); return v && typeof v === 'object' && !Array.isArray(v) ? v as Record<string, unknown> : { ערך: v }; }
  catch { return { ערך: detail }; }
}

const ATTENTION_RX = /(refused|failed|_error|corrupt|blocked|_unknown$|send_unknown|mass_vanish|stuck)/;
export const auditOverrides = (d: Record<string, unknown> | null): string[] =>
  Array.isArray(d?.overrides) ? (d.overrides as unknown[]).map(String) : [];

export interface AuditView {
  id: number; when: string; actor: string; action: string; label: string; group: AuditGroup;
  attention: boolean; overrides: string[]; summary: string;
  /** מנהל 635: לקוחות שהרשומה נוגעת בהם (detail.customer / customer_id / customers[]) — לסינון מכרטיס הלקוח */
  customers: number[];
  /** מנהל 635: הגולמי — לייצוא CSV (at ISO מלא, detail כמו שהשרת שמר) */
  at: string; detail: string | null;
}

const posInt = (v: unknown): number | null => {
  const n = typeof v === 'string' && /^\d+$/.test(v) ? Number(v) : v;
  return typeof n === 'number' && Number.isInteger(n) && n > 0 ? n : null;
};
/** מזהי הלקוחות ב-detail — השרת רושם customer (רוב), customer_id, או customers (רשימה). */
export function auditCustomers(d: Record<string, unknown> | null): number[] {
  if (!d) return [];
  const out = new Set<number>();
  for (const k of ['customer', 'customer_id']) { const n = posInt(d[k]); if (n) out.add(n); }
  if (Array.isArray(d.customers)) for (const x of d.customers) { const n = posInt(x); if (n) out.add(n); }
  return [...out];
}

const ddmmhhmm = (iso: string) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(iso ?? '');
  return m ? `${m[3]}.${m[2]} ${m[4]}:${m[5]}` : (iso ?? '');
};
const short = (v: unknown) => { const s = typeof v === 'string' ? v : JSON.stringify(v); return s.length > 40 ? `${s.slice(0, 39)}…` : s; };
/** עד 4 שדות «מפתח: ערך» (overrides מוצגים בנפרד, בעברית). */
export function detailSummary(d: Record<string, unknown> | null): string {
  if (!d) return '';
  return Object.entries(d).filter(([k]) => k !== 'overrides').slice(0, 4).map(([k, v]) => `${k}: ${short(v)}`).join(' · ');
}

export function auditView(r: AuditRow): AuditView {
  const d = parseDetail(r.detail);
  const overrides = auditOverrides(d);
  return {
    id: r.id, when: ddmmhhmm(r.at), actor: r.actor, action: r.action,
    label: AUDIT_LABEL[r.action] ?? r.action, group: auditGroup(r.action),
    attention: ATTENTION_RX.test(r.action) || overrides.length > 0,
    overrides: overrides.map(o => OVERRIDE_HE[o] ?? o), summary: detailSummary(d),
    customers: auditCustomers(d), at: r.at, detail: r.detail,
  };
}

export interface AuditFilter { group: AuditGroup | 'all'; attentionOnly: boolean; q: string; customer?: number | null }
export function filterAudit(rows: AuditView[], f: AuditFilter): AuditView[] {
  const q = f.q.trim().toLowerCase();
  const cust = f.customer ?? null;
  return rows.filter(v => (cust == null || v.customers.includes(cust))
    && (f.group === 'all' || v.group === f.group) && (!f.attentionOnly || v.attention)
    && (!q || [v.label, v.action, v.actor, v.summary, ...v.overrides].some(s => s.toLowerCase().includes(q))));
}
export const auditCounts = (rows: AuditView[]) => {
  const c = { all: rows.length, attention: 0 } as Record<AuditGroup | 'all' | 'attention', number>;
  for (const g of AUDIT_GROUPS) c[g] = 0;
  for (const v of rows) { c[v.group] += 1; if (v.attention) c.attention += 1; }
  return c;
};

/** מנהל 635: «#/audit?c=12» ⇒ 12. מזהה לא תקין ⇒ null (אין סינון — לא «אפס תוצאות» מטעה). */
export const customerParam = (raw: string | null): number | null => posInt(raw);
/** הקישור מכרטיס הלקוח. רק המזהה — לא השם (היסטוריית הדפדפן/כתובת = מידע אישי גלוי). */
export const auditCustomerHref = (cid: number): string => `#/audit?c=${Math.trunc(cid)}`;

/** מנהל 635: ייצוא CSV של המסונן — בעל העסק בלבד. תא מוגן מנוסחה (=,+,-,@,TAB,CR ⇒ «'» בתחילה) ומצוטט. */
export function csvCell(v: unknown): string {
  let s = v == null ? '' : String(v);
  if (/^[=+\-@\t\r]/.test(s)) s = `'${s}`;
  return /[",\r\n]/.test(s) || s !== s.trim() ? `"${s.replace(/"/g, '""')}"` : s;
}
export const AUDIT_CSV_HEAD = ['מזהה', 'זמן', 'משתמש/ת', 'פעולה', 'קוד', 'קבוצה', 'דורש תשומת לב', 'עקיפות', 'לקוחות', 'פרטים'];
/** BOM בתחילה (אקסל פותח עברית נכון), CRLF בין שורות. הפרטים — ה-detail הגולמי, בלי קיצור. */
export function auditCsv(rows: AuditView[]): string {
  const lines = [AUDIT_CSV_HEAD, ...rows.map(v => [v.id, v.at, v.actor, v.label, v.action, AUDIT_GROUP_HE[v.group],
    v.attention ? 'כן' : '', v.overrides.join(' · '), v.customers.join(' '), v.detail ?? ''])];
  return `\uFEFF${lines.map(l => l.map(csvCell).join(',')).join('\r\n')}\r\n`;
}
/** שם קובץ ASCII (Chromium + בלי שם לקוח בתיקיית ההורדות) — כמו dataExportFileName. */
export function auditCsvFileName(today: string, customer: number | null): string {
  const day = /^\d{4}-\d{2}-\d{2}$/.test(today) ? today : 'export';
  return `gabi-audit-${customer ? `customer-${customer}-` : ''}${day}.csv`;
}
