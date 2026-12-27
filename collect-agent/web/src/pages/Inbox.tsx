import { useEffect, useState } from 'react';
import { useApp } from '../store.tsx';
import { api, type Draft } from '../api.ts';
import { Button, Card } from '../components/ui.tsx';
import { DsrRegister } from '../components/DsrRegister.tsx';
import { smsSegments } from '../lib/message.ts';
import { fmtWhenIL } from '../lib/policy.ts';
import { fmtMoney } from '../lib/format.ts';
import { ALREADY_DRAFT, ALREADY_DRAFT_CLOSED, alreadyDone, type Already } from '../lib/failure.ts';
import { isPromiseOverLimit, markFreshWhenReady, promiseDecisionText, promiseUpdateAnchor } from '../lib/promiseRequest.ts';
import { promiseDecisionLocked, holdSendLocked, OWNER_ONLY_TEXT } from '../lib/roles.ts';
import { intentLabelOf, BADGE_CLASS, cardBadges } from '../lib/cardTags.ts';
import { footerHint } from '../lib/footerHint.ts';
import { armLabel, confirmFullLabel, statedFromNeed, FOREIGN_BADGE, FOREIGN_NOTE, isForeignPaid, isOverPaid, isRepaid, isStatedRemainder, paidClaimHead, REMAINDER_CONFIRM, remainderArmLabel, remainderPaidHead } from '../lib/paidClaim.ts';
import { approveToast, draftQueuedAge, queueReasonText, STALE_NOTE, type ApproveResult } from '../lib/draftQueue.ts';

const INTENT: Record<string, string> = {
  how_to_pay: 'שאל/ה איך משלמים', paid_claim: 'טוען/ת ששילם/ה', plan_request: 'מבקש/ת פריסה', opt_out: 'ביקש/ה הסרה',
  dispute: 'מחלוקת', copy_request: 'מבקש/ת העתק חשבונית', thanks: 'תודה', unknown: 'לא ברור',
  promise: 'הבטיח/ה לשלם', cant_pay: 'כתב/ה שאין אפשרות לשלם כרגע', legal: 'הוזכר עניין משפטי',
  distress: 'נראה/ית במצוקה', callback: 'מבקש/ת שתחזרו', wrong_person: 'כתב/ה שזה לא המספר הנכון',
  abusive: 'תגובה פוגענית', minor: 'ייתכן שמדובר בקטין/ה', who_is_this: 'שואל/ת מי פונה',
  plan_accept: 'הסכים/ה להצעת הפריסה', plan_reject: 'דחה/תה את הצעת הפריסה',
};
const ESC: Record<string, [string, string]> = {
  urgent: ['דחוף', 'bg-red-50 text-red-700 ring-red-200'], normal: ['לטיפולך', 'bg-amber-50 text-amber-700 ring-amber-200'], none: ['שגרתי', 'bg-ink-100 text-ink-700 ring-ink-200'],
};

/** קודי מסנן הניסוח (app/compliance.py) ⇒ הסבר לבעל העסק. קוד לא מוכר מוצג כמו שהוא. */
const VIOLATION: Record<string, string> = {
  marketing: 'תוכן שיווקי (מבצע, קופון, "חדש")', discount: 'הבטחת הנחה או מחילה', enforcement: 'איום בהוצאה לפועל',
  lawyer: 'איום בעורך דין', court: 'איום בבית משפט', warning_letter: 'מכתב התראה', seizure: 'איום בעיקול', police: 'משטרה',
  credit: 'איום בדירוג אשראי', third_party: 'פנייה לצד שלישי', shaming: 'ביוש', fees: 'הוצאות גבייה', threat: 'איום',
  judgmental: 'ניסוח שיפוטי', pressure: 'לחץ', debt_word: 'המילה "חוב"', foreign_link: 'קישור לא מאושר',
  no_business_first: 'ההודעה חייבת להתחיל בשם העסק', sms_too_long: 'ה-SMS ארוך מדי (עד 4 מקטעים; אימוג׳י נספר כשני תווים)',
  brand_bank: 'שם של בנק (נראה כמו הודעה מטעם הבנק)', brand_payapp: 'שם של אפליקציית תשלום (ביט/פייבוקס)',
  brand_authority: 'שם של רשות (רשות המסים, משטרה, בית דין)',
};
export const explainViolation = (msg: string) =>
  msg.replace(/\b[a-z_]{4,}\b/g, code => VIOLATION[code] ? `${VIOLATION[code]}` : code);

/** "תשובות לקוחות": כל תשובת חייב ⇒ סיכום לבעל העסק + טיוטת מענה. שום דבר לא נשלח בלי אישור. */
export function Inbox() {
  const { mode, drafts, health } = useApp();
  return (
    <div className="space-y-5 max-w-3xl">
      <div>
        <h1 className="text-3xl font-extrabold">תשובות לקוחות</h1>
        <p className="text-ink-500 mt-1">גבי קורא כל תשובה, מסכם לך ומכין מענה. אתה מאשר, עורך או סוגר — שום דבר לא יוצא בלי אישור.</p>
      </div>
      {mode !== 'live' ? (
        <Card className="p-8 text-center text-ink-500">התיבה זמינה בחיבור לשרת גבי (<span className="num">./demo.sh</span> ⇒ /app/).</Card>
      ) : drafts.length === 0 ? (
        <Card className="p-8 text-center text-ink-500" >אין תשובות שמחכות לך ✨{health?.demo_sim === true && ' — אפשר לנסות את «סימולציה: לקוח עונה» בסקירה.'}</Card>
      ) : (
        <ul className="space-y-4" data-testid="drafts">{drafts.map(d => <DraftCard key={d.id} d={d} />)}</ul>
      )}
      {mode === 'live' && <QueuedDrafts />}
      <DsrRegister />
    </div>
  );
}

/** מבקר 270🟡: תשובות שאושרו ועדיין לא יצאו — לא נעלמות בשקט מהמסך. */
function QueuedDrafts() {
  const { dataSeq } = useApp();
  const [rows, setRows] = useState<Draft[]>([]);
  useEffect(() => {
    let alive = true;
    api.queuedDrafts().then(r => { if (alive) setRows(r); }).catch(() => { /* שקט: תצוגה משנית */ });
    return () => { alive = false; };
  }, [dataSeq]);
  if (rows.length === 0) return null;
  return (
    <Card className="p-4 space-y-2" data-testid="queued-drafts">
      <h2 className="font-bold">⏳ אושרו וממתינות לשליחה ({rows.length})</h2>
      <p className="text-sm text-ink-500">{STALE_NOTE}</p>
      <ul className="space-y-1.5">{rows.map(d => (
        <li key={d.id} className="text-sm" data-testid="queued-draft">
          <span className="font-semibold">{d.customer}</span> · {queueReasonText(d.queued_reason)}
          {draftQueuedAge(d, d.plan_id ? 'plan' : 'reply') && (
            <span className="block text-xs font-medium text-amber-800" data-testid="queued-draft-age">{draftQueuedAge(d, d.plan_id ? 'plan' : 'reply')}</span>)}
        </li>
      ))}</ul>
    </Card>
  );
}

function DraftCard({ d }: { d: Draft }) {
  const { reload, showToast, me } = useApp();
  const promiseLocked = promiseDecisionLocked(me);   // מבקר 201: הכרעת בעל העסק בלבד (השרת: 403)
  const holdLocked = holdSendLocked(me, d.hold_check);   // מנהל 632 (DDDDDD): לקוח מסומן ר-6 ⇒ בעל העסק בלבד
  const [body, setBody] = useState(d.body ?? '');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [confirmAmount, setConfirmAmount] = useState(false);
  const [confirmPause, setConfirmPause] = useState(false);   // מנהל 622: גבייה ללקוח בהשהיה ⇒ אישור מפורש
  const [confirmHold, setConfirmHold] = useState(false);   // מנהל 625 (WWWWW): נוסח ערוך ללקוח מסומן ר-6 ⇒ אישור מפורש
  const [armOut, setArmOut] = useState(false);   // critic סבב 97: הסרה סופית ⇒ שתי לחיצות
  const odd = d.amount_check ?? [];   // critic סבב 48: סכום חריג ⇒ אישור מפורש
  const [esc, cls] = ESC[d.escalate] ?? ESC.none;
  const needsWrite = d.status === 'needs_owner';
  const foreign = isForeignPaid(d);   // מנהל 562: 💱 «שילמתי 300 דולר» על חוב שקלי
  const repaid = isRepaid(d);   // גבי עיצוב 23.12 (מנהל 860): חלק חזר ושולם מחדש
  const over = isOverPaid(d);   // גבי עיצוב 16.12 (מנהל 839 א): «שילמתי 2400» על 1,200 ₪
  const badges = cardBadges(d);   // מנהל 623: ⛔ מסומן / ⚠ בהשהיה — צ׳יפ בראש הכרטיס, לא רק בסיכום
  const seg = smsSegments(body);
  // מבקר 270🟡: ok יכול להיגזר מתשובת השרת (אושר ≠ נשלח — תשובה בתור לא מוצגת כ«נשלח»)
  const run = async (fn: () => Promise<unknown>, okArg: string | ((r: unknown) => string), already?: Already) => {
    setBusy(true); setErr(null);
    // הפעלה 147: 409 «כבר אושר/נסגר» (ניסיון חוזר אחרי תשובה שאבדה) אינו כשל: מרעננים, הכרטיס יורד מהתור
    let was = false;
    let ok = typeof okArg === 'string' ? okArg : '';
    try { const r = await fn(); if (typeof okArg !== 'string') ok = okArg(r); } catch (e) {
      if (!already || !alreadyDone(e, already.want)) { setErr(explainViolation((e as Error).message)); setBusy(false); return; }
      was = true;
    }
    // הפעלה 143: הפעולה בוצעה; כשל ברענון שאחריה לא מוצג כשגיאת הפעולה
    await reload().catch(() => { setBusy(false); }); showToast(was && already ? already.msg : ok);
  };
  // מנהל 360: ההכרעה מנסחת עדכון ללקוח שממתין לאישור בעל העסק ⇒ הטוסט אומר זאת, והמסך קופץ לכרטיס החדש
  const decide = async (approve: boolean) => {
    setBusy(true); setErr(null);
    let r;
    try { r = await api.promiseRequest(d.customer_id, approve); } catch (e) { setErr(explainViolation((e as Error).message)); setBusy(false); return; }
    await reload().catch(() => { setBusy(false); });
    showToast(promiseDecisionText(r));
    const id = promiseUpdateAnchor(r);
    // מנהל 527: לא פריים אחת — מחכים שהכרטיס יופיע (תחת עומס הוא עוד לא ב-DOM אחרי reload)
    if (id) markFreshWhenReady(() => document.querySelector<HTMLElement>(`[data-testid="${id}"]`),
      cb => requestAnimationFrame(cb), (cb, ms) => window.setTimeout(cb, ms));
  };
  return (
    <li data-testid={`draft-${d.id}`} data-intent={d.intent} data-escalate={d.escalate}>
      <Card className="p-5">
        <div className="flex flex-wrap items-center gap-2">
          <span data-testid="draft-esc" className={`rounded-full px-2.5 py-0.5 text-xs font-bold ring-1 ring-inset ${cls}`}>{esc}</span>
          <b className="text-lg">{d.customer}</b>
          <span className="text-sm text-ink-500">· {intentLabelOf(d.intent, d.tags, INTENT)} · {d.channel === 'sms' ? '📱 SMS' : '✉️ מייל'}</span>
          {foreign && <span data-testid="draft-foreign" className="rounded-full px-2.5 py-0.5 text-xs font-bold ring-1 ring-inset bg-amber-50 text-amber-800 ring-amber-300">{FOREIGN_BADGE}</span>}
          {badges.map(b => <span key={b.tag} data-testid={`draft-tag-${b.tag}`} title={b.title} className={`rounded-full px-2.5 py-0.5 text-xs font-bold ring-1 ring-inset ${BADGE_CLASS[b.tone]}`}>{b.label}</span>)}
          <span className="ms-auto text-xs text-ink-500">{fmtWhenIL(d.created_at)}</span>
        </div>
        <p className="mt-3 font-medium">{d.owner_summary}</p>
        {d.customer_pause && !d.pause_check && <p className="mt-2 rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-sm text-amber-900" data-testid="draft-customer-pause" role="note">⏸ <b>הלקוח בהשהיה ({d.customer_pause}).</b> שימו לב לנוסח לפני האישור.</p>}
        {d.owner_actions.length > 0 && (
          <ul className="mt-2 space-y-1 text-sm text-ink-700" data-testid="draft-actions" aria-label="מה לעשות">{d.owner_actions.map(a => <li key={a}>☐ {a}</li>)}</ul>
        )}
        {foreign && <p className="mt-2 rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-sm text-amber-900" data-testid="draft-foreign-note" role="note">{FOREIGN_NOTE}</p>}
        {d.intent === 'paid_claim' && <PaidClaimActions customerId={d.customer_id} foreign={foreign} over={over} repaid={repaid} remainder={isStatedRemainder(d) ? (d.stated_remainder_text ?? '') : null} />}
        {isPromiseOverLimit(d) && (
          <div className="mt-3 flex flex-wrap gap-2" data-testid="promise-request" role="group" aria-label="בדוק ואשר — המועד שהלקוח ביקש">
            <Button size="sm" disabled={busy || promiseLocked} data-testid="promise-approve"
              onClick={() => decide(true)}>✓ לאשר את המועד המבוקש</Button>
            <Button size="sm" variant="ghost" disabled={busy || promiseLocked} data-testid="promise-refuse"
              onClick={() => decide(false)}>✗ לסרב (14 יום בלבד)</Button>
            {promiseLocked && <span className="self-center text-xs font-bold text-ink-500" data-testid="promise-owner-only">{OWNER_ONLY_TEXT} — בעל העסק מכריע על המועד</span>}
          </div>
        )}
        <label className="block mt-4">
          <span className="text-sm font-bold">{needsWrite ? 'אין טיוטה — כתבו מענה (או סגרו את הכרטיס)' : 'טיוטת המענה של גבי (אפשר לערוך)'}</span>
          <textarea value={body} onChange={e => setBody(e.target.value)} rows={3} aria-label={`מענה ל${d.customer}`}
            className="mt-1 w-full rounded-xl border border-ink-200 p-3 text-sm focus:border-brand focus:ring-2 focus:ring-brand/30 outline-none" />
        </label>
        {/* גבי עיצוב 24.12 (מנהל 698 → מעצב): 🌐 — שורת ההסרה העברית תוחלף באנגלית; לא לתרגם אותה */}
        {footerHint(d.tags, body) && <div className="text-xs text-sky-900 bg-sky-50 rounded-lg px-3 py-2 mt-1" data-testid="draft-footer-hint"><span aria-hidden>🌐</span> {footerHint(d.tags, body)}</div>}
        {d.channel === 'sms' && <div className="text-xs text-ink-500"><span className="num">{seg.chars}</span> תווים · <span className="num">{seg.segments}</span> מקטעי SMS · נוסח שנערך עובר את מסנן הניסוח (בלי שיווק/איומים)</div>}
        {odd.length > 0 && (
          <label className="mt-3 flex items-start gap-2 text-sm rounded-xl bg-red-50 text-red-900 px-3 py-2" data-testid="draft-confirm-amount">
            <input type="checkbox" className="h-5 w-5 mt-0.5 accent-[#10B981]" checked={confirmAmount} onChange={e => setConfirmAmount(e.target.checked)} />
            <span><b>הסכום נכון — בדקתי.</b> {odd.map(o => `חשבונית ${o.number || '(ללא מספר)'}: ${fmtMoney(o.amount_agorot / 100, o.currency)} (בדרך כלל ${fmtMoney(o.usual_agorot / 100, o.currency)})`).join(' · ')}. אולי הנקודה העשרונית במקום הלא נכון?</span>
          </label>
        )}
        {d.pause_check && (
          <label className="mt-3 flex items-start gap-2 text-sm rounded-xl bg-amber-50 text-amber-900 px-3 py-2" data-testid="draft-confirm-pause">
            <input type="checkbox" className="h-5 w-5 mt-0.5 accent-[#10B981]" checked={confirmPause} onChange={e => setConfirmPause(e.target.checked)} />
            <span><b>⚠ הלקוח בהשהיה ({d.pause_check}).</b> הטיוטה כוללת גבייה (קישור תשלום, סכום או הצעה). בדקתי שמתאים לשלוח — או ערכו לתשובה בלי גבייה.</span>
          </label>
        )}
        {d.hold_check && (
          <label className="mt-3 flex items-start gap-2 text-sm rounded-xl bg-red-50 text-red-900 px-3 py-2" data-testid="draft-confirm-hold">
            <input type="checkbox" className="h-5 w-5 mt-0.5 accent-[#10B981]" checked={confirmHold} disabled={holdLocked} onChange={e => setConfirmHold(e.target.checked)} />
            <span><b>⛔ הלקוח מסומן ({d.hold_check}).</b> כל תשובה ללקוח נשלחת רק בלי גבייה. בדקתי: אין בה סכום, יתרה, קישור תשלום או הצעה.
              {holdLocked && <> <b data-testid="draft-hold-owner-only">{OWNER_ONLY_TEXT} — ממתין לבעל העסק</b></>}</span>
          </label>
        )}
        {err && <p className="mt-2 text-sm text-critical-ink font-bold" role="alert">לא נשלח: {err}</p>}
        <div className="mt-4 flex flex-wrap gap-2 justify-end">
          {/* הכרעת Grok 16.12 (משפט 15.12 §1–§2): כרטיס «אל תפנו אליי» מנותב להסרה (route=owner_opt_out) ⇒ הכפתור המומלץ */}
          <Button variant={d.route === 'owner_opt_out' ? 'primary' : 'ghost'} data-testid="draft-optout" data-route={d.route ?? ''} disabled={busy} title="הלקוח ביקש להפסיק לקבל הודעות? ההסרה סופית, כמו קישור ההסרה"
            onClick={() => armOut ? run(() => api.optOut(d.customer_id), `${d.customer} הוסר/ה — לא יישלחו אליו/ה עוד תזכורות`) : setArmOut(true)}>
            {armOut ? '⚠ לחצו שוב להסרה סופית' : d.route === 'owner_opt_out' ? '⛔ הסרה (מומלץ — ביקש/ה שלא יפנו)' : '⛔ הלקוח ביקש הסרה'}</Button>
          <Button variant="ghost" disabled={busy} onClick={() => run(() => api.rejectDraft(d.id), 'הכרטיס נסגר בלי מענה', { want: 'rejected', msg: ALREADY_DRAFT_CLOSED })}>✗ סגירה בלי מענה</Button>
          <Button disabled={busy || !body.trim() || (odd.length > 0 && !confirmAmount) || (!!d.pause_check && body === d.body && !confirmPause) || (!!d.hold_check && !confirmHold) || holdLocked} onClick={() => run(() => api.approveDraft(d.id, body === d.body ? undefined : body, confirmAmount, confirmPause, confirmHold), r => approveToast(r as ApproveResult), { want: 'approved', msg: ALREADY_DRAFT })}>✓ אשר ושלח</Button>
        </div>
      </Card>
    </li>
  );
}

/** מנהל 491 (הבא של 490): «טוען/ת ששילם/ה» — בעל העסק בדק ומצא שהכסף נכנס ⇒ «שולם» ישירות מהכרטיס, לכל חשבונית
 *  פתוחה של הלקוח/ה (אותו mark-paid של מסך החשבוניות: סוגר, מבטל תזכורות, audit). חימוש בלחיצה הראשונה, ביצוע
 *  בשנייה (400ms מגן דאבל-טאפ). אין עוד פתוחות ⇒ האזור יורד; טיוטת המענה ללקוח נשארת לאישור/סגירה כרגיל. */
function PaidClaimActions({ customerId, foreign = false, over = false, repaid = false, remainder = null }: { customerId: number; foreign?: boolean; over?: boolean; repaid?: boolean; remainder?: string | null }) {
  const { invoices, markPaid, customerOf } = useApp();
  const [arm, setArm] = useState<string | null>(null);
  const [armedAt, setArmedAt] = useState(0);
  const [paying, setPaying] = useState<string | null>(null);
  const [checked, setChecked] = useState(false);   // גבי עיצוב 25.12: יתרה מוצהרת ⇒ אישור מפורש לפני «שולם»
  // גבי עיצוב 26.12 (905 ג, backend 1b765589): השרת החזיר 409 needsConfirm (יתרה מוצהרת שהכרטיס לא ידע) ⇒ אותה אזהרה
  const [srvMsg, setSrvMsg] = useState<string | null>(null);
  const [needFor, setNeedFor] = useState<string | null>(null);   // החשבונית שהשרת עצר (409) — הלחיצה הבאה עליה = true
  const rem = remainder !== null || srvMsg !== null;
  // בחי מזהה הלקוח בממשק הוא פר-חשבונית (c<iid>) ⇒ ההתאמה לפי backendId (customers.id בשרת)
  const open = invoices.filter(i => i.status !== 'paid' && customerOf(i.customerId)?.backendId === customerId);
  if (!open.length) return null;
  const click = async (id: string) => {
    if (paying || (rem && !checked)) return;
    if (arm !== id) { setArm(id); setArmedAt(Date.now()); return; }
    if (Date.now() - armedAt < 400) return;
    setPaying(id);
    // גבי עיצוב 27.12 (הנחיית ראש-הצוות): שליחה ראשונה תמיד confirm_full:false (גם אחרי «בדקתי»); 409 ⇒ הכפתור נשאר
    // חמוש עם «לאשר: #N שולם במלואו? (לדבריו/ה נשארו X ₪)» ⇒ הלחיצה הבאה שולחת true (השרת רושם confirmed_full)
    const full = needFor === id;
    let need: void | string = undefined;
    try { need = await markPaid(id, full); if (typeof need === 'string') { setSrvMsg(need); setNeedFor(id); } }
    finally { setPaying(null); if (typeof need === 'string') { setArm(id); setArmedAt(Date.now()); } else setArm(null); }
  };
  return (
    <div className={`mt-3 rounded-xl border p-3 ${rem ? 'bg-amber-50 border-amber-300' : 'bg-emerald-50 border-emerald-200'}`} data-testid="paid-claim-actions"
      data-over={over ? '1' : undefined} data-repaid={repaid ? '1' : undefined} data-remainder={rem ? '1' : undefined}>
      <p className="text-sm font-bold text-ink-900" data-testid="paid-claim-head">{srvMsg && remainder === null ? `⚠️ ${srvMsg}` : rem ? remainderPaidHead(remainder) : paidClaimHead(foreign, over, repaid)}</p>
      {rem && <label className="mt-2 flex items-start gap-2 text-sm text-ink-900 min-h-11 cursor-pointer" data-testid="paid-claim-confirm">
        <input type="checkbox" className="accent-[#10B981] h-5 w-5 mt-0.5 shrink-0" checked={checked}
          onChange={e => { setChecked(e.target.checked); if (!e.target.checked) setArm(null); }} />
        <span>{REMAINDER_CONFIRM}</span>
      </label>}
      <div className="mt-2 flex flex-wrap gap-2" role="group" aria-label="סימון כשולם">
        {open.map(i => (
          <Button key={i.id} size="sm" variant={arm === i.id ? 'primary' : 'outline'} data-testid="claim-mark-paid"
            disabled={paying === i.id || (rem && !checked)} onClick={() => void click(i.id)}>
            {paying === i.id ? 'מסמן…' : arm === i.id ? (needFor === i.id ? confirmFullLabel(i.number, statedFromNeed(srvMsg) ?? remainder) : rem ? remainderArmLabel(i.number) : armLabel(i.number, foreign, over, repaid)) : <>✓ שולם · <span className="num">#{i.number}</span> · <span className="num">{fmtMoney(i.amount, i.currency)}</span></>}
          </Button>
        ))}
      </div>
    </div>
  );
}
