// מבקר 270🟡: «✓ אשר ושלח» הציג תמיד «נשלח» — גם כשהתשובה רק נכנסה לתור (שירות עצור / שבת-לילה /
// עצירת שחזור). טהור — נבדק ב-tests/lib.check.ts. הסטטוס והסיבה מגיעים מהשרת (app/inbox.py
// → approve_draft / drafts: queued_reason).

export type QueueReason = 'outside_window' | 'trial_expired' | 'restore_hold' | 'retry';
export interface ApproveResult { status: string; queued_reason?: QueueReason | string }

/** למה תשובה שאושרה עדיין לא יצאה — במילים של בעל העסק */
export const QUEUE_REASON: Record<QueueReason, string> = {
  outside_window: 'תישלח אוטומטית בחלון השליחה הבא (לא בלילה, בשבת או בחג)',
  trial_expired: 'השירות עצור (המנוי לא פעיל) — תישלח אחרי חידוש',
  restore_hold: 'השליחה עצורה עד שתאשרו את השחזור מגיבוי',
  retry: 'לא הצלחנו לאמת את היתרה מול המקור — ננסה שוב אוטומטית',
};
export const queueReasonText = (r?: string) => QUEUE_REASON[(r ?? 'retry') as QueueReason] ?? QUEUE_REASON.retry;

/** אחרי 4 ימים בתור תשובה חוזרת לאישור (inbox.STALE_DRAFT_HOURS) */
export const STALE_NOTE = 'אם תחכה יותר מ-4 ימים, היא תחזור אליכם לאישור מחדש.';

export function approveToast(r: ApproveResult | null | undefined): string {
  const st = r?.status;
  if (st === 'sent_dry_run' || st === 'sent') return '✓ המענה אושר ונשלח (dry-run)';
  if (st === 'approved') return `⏳ המענה אושר, אבל עדיין לא נשלח: ${queueReasonText(r?.queued_reason)}. ${STALE_NOTE}`;
  if (st === 'rejected') return 'המענה לא נשלח — הסיבה מחכה לכם ב«דורש טיפול»';
  if (st === 'pending_approval') return 'המענה לא נשלח: הוא חיכה יותר מדי וחזר לאישור מחדש';
  return '✓ המענה אושר';
}

// מנהל 444 (מבקר 271🟡): «✓ אישור ההצעה» (הסדר תשלומים) אמר תמיד «נשלחה ללקוח» — גם כשהשרת החזיר
// queued (שירות עצור / מחוץ לחלון / עצירת שחזור). השרת מחזיר queued + queued_reason (service._approve_plan_claimed).
export interface PlanApproveResult { queued?: boolean; queued_reason?: QueueReason | string; draft_status?: string }

/** הצעה בתור שלא יצאה תוך 4 ימים, או שמועד התשלום הראשון בה עבר — מבוטלת (inbox._withdraw_if_stale) */
export const PLAN_STALE_NOTE = 'אם לא תצא תוך 4 ימים או לפני מועד התשלום הראשון, ההצעה תבוטל ותצטרכו לאשר הצעה חדשה.';

export function planApproveToast(r: PlanApproveResult | null | undefined): string {
  if (r?.draft_status === 'rejected') return 'ההצעה לא נשלחה ללקוח — הסיבה מחכה לכם ב«דורש טיפול», וההסדר חזר להצעה';
  if (r?.queued) return `⏳ ההסדר אושר, אבל ההצעה עדיין לא נשלחה ללקוח: ${queueReasonText(r.queued_reason).replace('תישלח', 'היא תישלח')}. ${PLAN_STALE_NOTE}`;
  if (r && 'queued' in r) return 'ההצעה אושרה ונשלחה ללקוח (dry-run)';
  return '✓ ההצעה אושרה';
}

/** מבקר 271ℹ️: אישור תזכורת כשלא יצא כלום — «ייצא בחלון הבא» רק כשזו באמת הסיבה (השרת: /dispatch → held) */
export function reminderQueuedText(held?: string | null): string {
  if (held === 'trial_expired') return 'נכנס לתור — השירות עצור (המנוי לא פעיל), התזכורת תצא אחרי חידוש';
  if (held === 'restore_hold') return 'נכנס לתור — השליחה עצורה עד שתאשרו את השחזור מגיבוי';
  return 'נכנס לתור — ייצא בחלון השליחה הבא';
}

// מנהל 448 (מבקר 274ℹ️): תזכורת שאושרה ונשארה בתור (שירות עצור / שבת-לילה / עצירת שחזור) הוצגה בטבלת
// החשבוניות בלי שום סימן, ואחרי 7 ימים חזרה כ«האישור הקודם פג». השרת: /dashboard → last_reminder.queued_reason
// (service.dispatch_hold). זהה ל-HELD ב-app/ui.html.
export const REMINDER_HELD: Record<string, string> = {
  trial_expired: '⏳ התזכורת אושרה, אבל טרם נשלחה: השירות עצור (המנוי לא פעיל) — תישלח אחרי חידוש',
  restore_hold: '⏳ התזכורת אושרה, אבל טרם נשלחה: השליחה עצורה עד שתאשרו את השחזור מגיבוי',
  outside_window: '⏳ התזכורת אושרה ותישלח בחלון השליחה הבא (לא בלילה, בשבת או בחג)',
};
/** אישור תזכורת תקף 7 ימים (policy.APPROVAL_VALID_DAYS) — אחר כך היא חוזרת לאישור */
export const REMINDER_STALE_NOTE = 'אם תחכה יותר מ-7 ימים, היא תחזור אליכם לאישור מחדש.';

// מנהל 449 (STATUS 448 «הבא» עיצוב): במקום «אם תחכה יותר מ-7 ימים» כללי — ספירה לאחור אמיתית מהשרת
// (/dashboard → last_reminder.queued_since + queued_days_left; אותו עוגן כמו dispatch → approval_expired).
/** «2026-11-20» ⇒ «20.11» */
const dm = (iso: string) => { const [, m, d] = iso.split('-'); return `${Number(d)}.${Number(m)}`; };
/** ספירה לאחור משותפת: «בתור מאז 20.11 · עוד 3 ימים <what>»; undefined ⇒ שרת ישן (אז ההערה הכללית) */
function queuedAge(since: string | null | undefined, daysLeft: number | null | undefined, what: string, next: string): string | undefined {
  if (!since || !/^\d{4}-\d{2}-\d{2}$/.test(since) || daysLeft == null || !Number.isFinite(daysLeft) || daysLeft < 0) return undefined;
  const left = daysLeft === 0 ? next
    : daysLeft === 1 ? `עוד יום אחד ${what}`
    : `עוד ${daysLeft} ימים ${what}`;
  return `בתור מאז ${dm(since)} · ${left}.`;
}
/** «בתור מאז 20.11 · עוד 3 ימים עד שתחזור לאישור»; undefined ⇒ שרת ישן (אז ההערה הכללית) */
export const reminderQueuedAge = (since?: string | null, daysLeft?: number | null) =>
  queuedAge(since, daysLeft, 'עד שתחזור אליכם לאישור מחדש', 'תחזור אליכם לאישור מחדש בסבב הבא');

// מנהל 450 (STATUS 449 «הבא» עיצוב): אותה ספירה לאחור לתשובה / הצעת פריסה שבתור. השרת: drafts?status=approved
// ו-/plans (offer_queued) → queued_since + queued_days_left (inbox._queued_age — אותו מועד כמו _withdraw_if_stale).
/** תשובה ⇒ «עד שתחזור לאישור»; הצעת פריסה ⇒ «עד שתבוטל». undefined ⇒ שרת ישן / מחוץ לחלון (קצר) */
export function draftQueuedAge(d: { queued_reason?: string | null; queued_since?: string | null; queued_days_left?: number | null },
  kind: 'reply' | 'plan' = 'reply'): string | undefined {
  if (d.queued_reason === 'outside_window') return undefined;
  return kind === 'plan'
    ? queuedAge(d.queued_since, d.queued_days_left, 'עד שתבוטל ותצטרכו לאשר הצעה חדשה', 'תבוטל בסבב הבא — אם עדיין רלוונטית, אשרו הצעה חדשה')
    : queuedAge(d.queued_since, d.queued_days_left, 'עד שתחזור אליכם לאישור מחדש', 'תחזור אליכם לאישור מחדש בסבב הבא');
}

/** הערה לשורת החשבונית; undefined ⇒ אין המתנה ידועה (שרת ישן / יצאה / לא מאושרת) */
export function reminderHeldNote(lr: { status: string; block_reason: string | null; queued_reason?: string | null;
  queued_since?: string | null; queued_days_left?: number | null } | null | undefined): string | undefined {
  if (!lr || lr.status !== 'approved' || lr.block_reason || !lr.queued_reason) return undefined;
  const t = REMINDER_HELD[lr.queued_reason];
  if (!t) return undefined;
  if (lr.queued_reason === 'outside_window') return t;
  return `${t}. ${reminderQueuedAge(lr.queued_since, lr.queued_days_left) ?? REMINDER_STALE_NOTE}`;
}

// מנהל 650 (המשך WWWWWW · מנהל 648): סיכום הבוקר בשרת סופר `replies_to_approve` + `urgent`, אבל המסך הראשי אמר רק
// «יש לך N תזכורות מוכנות לאישור» — «הסר» / מצוקה / קטין שממתינים לבעל העסק נראו רק כמספר קטן בתפריט.
// אותו קריטריון של השרת (service._open_urgent_count ← inbox._URGENT_OWNER_ALERT): escalate='urgent' או כוונה ברשימה.
// הרשימה כאן חייבת להיות זהה לזו שבשרת — נאכף ב-tests/reply-summary.check.ts (קורא את app/inbox.py).
export const URGENT_OWNER_INTENTS: ReadonlySet<string> = new Set(['dispute', 'distress', 'legal', 'minor', 'opt_out']);
const OPEN = new Set(['pending_approval', 'needs_owner']);

export interface ReplySummary { replies: number; urgent: number; orphans?: number }

/** מנהל 653 (מבקר 422 · CCCCCCC): כרטיסי `messages` דחופים בלי לקוח (טלפון משותף / מספר זר) — אין להם טיוטה.
 *  זהה ל-`service.URGENT_ORPHAN_CARDS` בשרת (הגנת-מקור ב-reply-summary.check.ts). */
export const URGENT_ORPHAN_CARDS: ReadonlySet<string> = new Set(['unknown_sender_urgent', 'shared_contact_urgent']);

/** טהור: כמה תשובות/כרטיסים ממתינים לבעל העסק, וכמה מהם דחופים. רק סטטוסים פתוחים נספרים.
 *  `notices` (אופציונלי) = כרטיסי «דורש טיפול שלך» הפתוחים — כרטיס דחוף בלי לקוח נספר ב-orphans וב-urgent,
 *  אותו קריטריון של `_open_urgent_count` בשרת (סיכום הבוקר + המייל הדחוף). */
export function replySummary(drafts: ReadonlyArray<{ status: string; escalate?: string; intent?: string }>,
  notices: ReadonlyArray<{ intent: string }> = []): ReplySummary {
  let replies = 0, urgent = 0;
  for (const d of drafts) {
    if (!OPEN.has(d.status)) continue;
    replies++;
    if (d.escalate === 'urgent' || URGENT_OWNER_INTENTS.has(d.intent ?? '')) urgent++;
  }
  const orphans = notices.filter(n => URGENT_ORPHAN_CARDS.has(n.intent)).length;
  return { replies, urgent: urgent + orphans, orphans };
}

/** הטקסט לפס במסך הראשי; null כשאין מה להציג. */
export function replySummaryText(s: ReplySummary): string | null {
  const orphans = s.orphans ?? 0;
  const parts: string[] = [];
  if (s.replies) {
    const head = s.replies === 1 ? 'תשובה אחת של לקוח/ה ממתינה לך' : `${s.replies} תשובות של לקוחות ממתינות לך`;
    const u = s.urgent - orphans;   // הדחופות מתוך התשובות עצמן
    parts.push(u > 0 ? `${head} · ${u === 1 ? 'אחת דחופה' : `${u} דחופות`}` : head);
  }
  if (orphans) parts.push(orphans === 1 ? 'פנייה דחופה אחת ממספר שלא שויך ללקוח' : `${orphans} פניות דחופות ממספרים שלא שויכו ללקוח`);
  return parts.length ? parts.join(' · ') : null;
}
