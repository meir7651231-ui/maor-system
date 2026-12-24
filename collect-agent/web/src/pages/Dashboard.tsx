import { useEffect, useMemo, useState } from 'react';
import { found } from '../lib/search.ts';
import { useApp } from '../store.tsx';
import { agingBuckets, capDrift, kpis, mockOtherCurrency } from '../lib/stats.ts';
import { AGING_LABEL, daysOverdue, fmtIls, fmtMoney, plusOther, ratioHalfUp, type Aging } from '../lib/format.ts';
import { STEP_LABEL, nextStep } from '../lib/message.ts';
import { demoCollectedByMonth } from '../data/demo.ts';
import { Button, Card, LateBadge, ShowMore, inputCls } from '../components/ui.tsx';
import { PAGE_SIZE, pageOf } from '../lib/paging.ts';
import { MessagePreview } from '../components/MessagePreview.tsx';
import { OpenListCard } from '../components/OpenListCard.tsx';
import { FirstPreviewCard } from '../components/FirstPreviewCard.tsx';
import { firstPreviewMode } from '../lib/firstPreview.ts';
import type { Invoice } from '../lib/domain.ts';
import { HolidayBanner } from '../components/HolidayBanner.tsx';
import { CsvFreshBanner } from '../components/CsvFreshBanner.tsx';
import { lapsedChip } from '../lib/promiseLapsed.ts';
import { wrongAccountChip } from '../lib/wrongAccount.ts';
import { sharedResumeNote } from '../lib/sharedResume.ts';
import { CoverageBox } from '../components/CoverageBox.tsx';
import type { ContactCoverage } from '../lib/contactCoverage.ts';
import { SmsOutageBanner } from '../components/SmsOutageBanner.tsx';
import { DueEstimatedBadge } from '../components/DueEstimatedBadge.tsx';
import { nextLine, paidPct, planBadgeFor, heldActions, HELD_RESUME_LABEL, HELD_AUDIT_LABEL, plansVisible, PLAN_OFFER_CORRUPT, type PlanTone } from '../lib/plans.ts';
import { RestoreHoldBanner } from '../components/RestoreHoldBanner.tsx';
import { api, BLOCK_LABEL, blockKind, DRIFT_LABEL, REAPPROVE_LABEL } from '../api.ts';
import { ALREADY_PLAN, alreadyDone, doneRefusal, failPrefix, type Already } from '../lib/failure.ts';
import { mockAmountCheck } from '../lib/policy.ts';
import { areaPath, cumulative, otherInSeries, toBars, type Bar } from '../lib/series.ts';
import { BOUNCE_REVIEW, requeuedToast, SOFT_NO_CONTACT_STAFF_HINT } from '../lib/notices.ts';
import { auditCustomerHref } from '../lib/auditLog.ts';
import { OWNER_ONLY_TAG, isStaff, noticeDoneLocked, resumeOwnerOnly } from '../lib/roles.ts';
import { planApproveToast, replySummary, replySummaryText, type PlanApproveResult } from '../lib/draftQueue.ts';

const AGING_COLOR: Record<Aging, string> = { notDue: 'bg-ink-400', d0_30: 'bg-due', d31_60: 'bg-late', d61_90: 'bg-red-500', d90p: 'bg-red-700' };

export function Dashboard() {
  const { invoices, today, customerOf, business, queue, mode, totals, pendingOf, series, health, drafts, notices, dataSeq } = useApp();
  // מבקר 306 K: הסימולציה רק כשהשרת מצהיר הדגמה (אין כניסת עובד/נתונים אמיתיים) — אחרת POST /inbound ⇒ 403
  const demoSim = health?.demo_sim === true;
  const live = mode === 'live';
  const k = kpis(invoices, today);
  const aging = agingBuckets(invoices, today);
  const agingTotal = Object.values(aging).reduce((a, b) => a + b, 0) || 1;
  const t = live ? totals : null;
  // מוק: נגבה לפי חודש מנתוני הדמו; חי: גבייה שבועית מהשרת (closed_at)
  const bars: Bar[] = live && series ? toBars(series) : demoCollectedByMonth.map(m => ({ label: m.month, value: m.amount, count: 0 }));
  const collected = t?.collected_agorot != null ? t.collected_agorot / 100 : demoCollectedByMonth.reduce((a, m) => a + m.amount, 0);
  // מוק: באגורות שלמות ובאותו עיגול כמו השרת (ratio_half_up) — 24.90 ₪ בשקלים צפים היה נותן 12.4999…
  const collectedAg = Math.round(collected * 100);
  const recovery = t?.recovery_rate_pct ?? ratioHalfUp(collectedAg, collectedAg + Math.round(k.openTotal * 100), 100);
  // מוק: אותו סיכום שהשרת מחזיר ב-totals.other_currency, מחושב מנתוני הדמו (הפעלה 140)
  const oc = live ? t?.other_currency : mockOtherCurrency(invoices, today);
  const sub = (base: string, field: 'open_agorot' | 'overdue_agorot' | 'at_risk_agorot' | 'collected_agorot') => [base, plusOther(oc, field)].filter(Boolean).join(' · ');
  const [open, setOpen] = useState<Invoice | null>(null);
  // גבי עיצוב 21.12 (H10 · R4, Grok): כיסוי פרטי הקשר «לפני המעבר על הרשימה» — במסך הבית, ליד תור האישורים. נטען
  // בכניסה ובכל רענון (dataSeq — גם אחרי ייבוא קובץ); מוצג רק כשיש חשבוניות בלי פרטי קשר (Z>0). כשל ⇒ לא מוצג.
  const [cov, setCov] = useState<ContactCoverage | null>(null);
  useEffect(() => {
    if (!live) { setCov(null); return; }
    let on = true;
    api.contactCoverage().then(c => { if (on) setCov(c); }).catch(() => { if (on) setCov(null); });
    return () => { on = false; };
  }, [live, dataSeq]);
  const drift = capDrift(live ? invoices : []);
  // הפעלה 171: חיפוש בתור האישורים — שם, טלפון, וכל מספרי החשבוניות של תזכורת מאוחדת (לא רק העוגן), כמו ב-/ui
  const [qq, setQq] = useState('');
  const [qShown, setQShown] = useState(PAGE_SIZE);   // מבקר 319: 2,007 כרטיסים ⇒ דף ראשון; החיפוש על כל התור
  const byId = useMemo(() => new Map(invoices.map(i => [i.id, i])), [invoices]);
  const shownQueue = !qq.trim() ? queue : queue.filter(i => {
    const c = customerOf(i.customerId), ids = (live && pendingOf(i.id)?.ids) || [i.id];
    return found(qq, c.name, ids.map(id => byId.get(id)?.number ?? (id === i.id ? i.number : '')), c.phone);
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-ink-500 text-sm">בוקר טוב, {business.ownerName} 👋</p>
          <h1 className="text-3xl font-extrabold">יש לך <span className="text-brand-700 num">{queue.length}</span> תזכורות מוכנות לאישור</h1>
        </div>
        <a href="#/invoices"><Button variant="outline">לכל החשבוניות ←</Button></a>
      </div>

      {live && (totals?.csv_unverified ?? 0) > 0 && (
        <div role="status" data-testid="csv-unverified" className="rounded-2xl border border-amber-300 bg-amber-50 text-amber-900 p-4 flex flex-wrap items-center gap-3">
          <span aria-hidden className="text-xl">⚠️</span>
          <span className="flex-1 min-w-0"><b className="num">{totals!.csv_unverified}</b> {totals!.csv_unverified === 1 ? 'חשבונית מקובץ CSV לא הופיעה' : 'חשבוניות מקובץ CSV לא הופיעו'} בייבוא האחרון — ייתכן שכבר שולמו.
            תזכורות עליהן לא יישלחו עד שתאשרו שוב שהסכום עדיין פתוח, או תייבאו קובץ מעודכן.</span>
          <a href="#/settings" className="font-bold underline whitespace-nowrap">ייבוא קובץ מעודכן ←</a>
        </div>
      )}
      {live && <CoverageBox c={cov} testid="home-contacts" warnOnly className=""
        action={<a href="#/settings" className="mt-2 inline-flex items-center min-h-11 font-bold underline text-amber-900">למקור החשבוניות בהגדרות ←</a>} />}
      {/* מנהל 650: תשובות של לקוחות שממתינות לבעל העסק (אותו קריטריון של סיכום הבוקר: replies_to_approve / urgent) */}
      {live && (() => {
        // מנהל 653 (CCCCCCC): גם כרטיס דחוף בלי לקוח (טלפון משותף/מספר זר) — הוא ב«דורש טיפול שלך», לא בתשובות
        const rs = replySummary(drafts, notices);
        const text = replySummaryText(rs);
        const toCards = !rs.replies && (rs.orphans ?? 0) > 0;
        return text ? (
          <a href={toCards ? '#/' : '#/inbox'} role="status" data-testid="replies-waiting" data-urgent={rs.urgent}
            onClick={toCards ? (e => { e.preventDefault(); document.querySelector('[data-testid="needs-you"]')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); }) : undefined}
            className={`rounded-2xl border p-4 flex flex-wrap items-center gap-3 min-h-11 no-underline ${rs.urgent ? 'border-red-300 bg-red-50 text-red-900' : 'border-amber-300 bg-amber-50 text-amber-900'}`}>
            <span aria-hidden className="text-xl">{rs.urgent ? '🚨' : '💬'}</span>
            <span className="flex-1 min-w-0 font-bold">{text}</span>
            <span className="font-bold underline whitespace-nowrap">{toCards ? 'לכרטיס ←' : 'לתשובות ←'}</span>
          </a>
        ) : null;
      })()}
      {live && <SmsOutageBanner />}
      {live && <RestoreHoldBanner />}
      {live && <HolidayBanner where="dashboard" />}
      {live && <CsvFreshBanner />}
      {live && <OpenListCard count={totals?.open_unreviewed ?? 0} />}
      {/* R6 (Grok 21.12): עד שיוצאת התזכורת הראשונה — «ככה ייראו התזכורות · אף תזכורת לא נשלחת עד שתאשר/י אותה» (⚖️ משפט 22.12) */}
      {(() => { const fm = firstPreviewMode({ live, remindersSent: totals?.reminders_sent, queueLen: queue.length, openUnreviewed: totals?.open_unreviewed });
        const q0 = fm === 'preview' ? queue[0] : undefined;
        return <FirstPreviewCard mode={fm} reminderId={q0 ? pendingOf(q0.id)?.reminderId : undefined}
          name={q0 ? customerOf(q0.customerId).name : undefined} onOpen={() => q0 && setOpen(q0)} />; })()}
      <section aria-label="מדדי גבייה" className="grid grid-cols-2 lg:grid-cols-4 gap-3 md:gap-4" data-testid="kpis">
        <Kpi hero label="נגבה" value={fmtIls(collected)} sub={sub(live ? `${totals?.closed_invoices ?? 0} חשבוניות שולמו` : 'יוני–נובמבר', 'collected_agorot')} tone="good" />
        <Kpi hero label="שיעור החזר" value={`${recovery}%`} sub={oc?.length ? 'מסך החשבוניות הפתוחות ב-₪' : 'מסך החשבוניות הפתוחות'} tone="good" meter={recovery} />
        <Kpi label="פתוח לגבייה" value={fmtIls(k.openTotal)} sub={sub(`${k.openCount} חשבוניות`, 'open_agorot')} />
        <Kpi label="באיחור" value={fmtIls(k.overdueTotal)} sub={sub(`${k.overdueCount} חשבוניות`, 'overdue_agorot')} tone="late" />
        <Kpi label="ממוצע ימי איחור" value={String(t?.avg_days_overdue ?? k.avgDaysLate)} sub="ימים" />
        <Kpi label="בסיכון (60+ יום)" value={fmtIls((t?.at_risk_agorot ?? 0) / 100 || agingTotalRisk(aging))} sub={sub('דורש תשומת לב', 'at_risk_agorot')} tone="late" />
        <Kpi label="תזכורות שיצאו" value={String(t?.reminders_sent ?? invoices.reduce((a, i) => a + i.reminders.length, 0))}
          sub={live && totals ? `${totals.sent_sms} SMS · ${totals.sent_email} מיילים · dry-run` : 'SMS ומייל'} />
        <Kpi label="שיעור מענה" value={`${t?.reply_rate_pct ?? 0}%`} sub={live ? `${t?.customers_messaged ?? 0} לקוחות קיבלו הודעה` : 'לקוחות שהשיבו'} />
      </section>

      <CollectionChart bars={bars} live={live} cum={cumulative(bars)} other={live ? (series ? plusOther(otherInSeries(series), 'collected_agorot') : '') : plusOther(oc, 'collected_agorot')} />

      {/* הפעלה 185: grid-cols-1 = minmax(0,1fr) — בלי זה העמודה המובלעת ב-320px מתרחבת לשם הארוך (truncate) ויוצרת גלילה רוחבית */}
      <div className="grid grid-cols-1 lg:grid-cols-[1.5fr_1fr] gap-6 items-start">
        <Card className="p-5">
          <h2 className="text-lg font-extrabold mb-1">תור האישורים של היום</h2>
          <p className="text-sm text-ink-500 mb-4">גבי הכין את ההודעות. תסתכל/י, תאשר/י — והוא שולח בשעות המותרות.</p>
          {/* הפעלה 163: תזכורות שכבר אושרו והסכום שלהן השתנה במקור. הן לא בתור (לא ממתינות), אבל לא יישלחו
              כמו שאושרו; כאן רואים אותן ופותחים את הנוסח שאושר, לקריאה בלבד */}
          {live && drift.total > 0 && (
            <div data-testid="drift-list" className="mb-4 rounded-xl bg-amber-50 ring-1 ring-inset ring-amber-200 p-3">
              <p className="text-sm font-bold text-amber-900">⚠️ {DRIFT_LABEL} (<span className="num">{drift.total}</span>)</p>
              <ul className="mt-2 space-y-1.5">
                {drift.shown.map(i => (
                  <li key={i.id} className="flex flex-wrap items-center gap-2 text-sm text-amber-900">
                    <span className="font-bold">{customerOf(i.customerId).name}</span>
                    <span>חשבונית <span className="num">{i.number}</span>:{i.amountDrift!.was && <> <span className="num">{i.amountDrift!.was}</span> ⇐</>} <b className="num">{i.amountDrift!.now}</b></span>
                    {i.amountDrift!.reminderId && <button type="button" data-testid="drift-open" onClick={() => setOpen(i)}
                      className="ms-auto min-h-11 sm:min-h-9 rounded-lg bg-white ring-1 ring-inset ring-amber-300 px-3 py-1 text-xs font-bold hover:bg-amber-100 cursor-pointer">הנוסח שאושר</button>}
                  </li>
                ))}
              </ul>
              {/* הפעלה 164: תקרה ⇒ השאר בטבלת החשבוניות, מסוננת לפער */}
              {drift.more > 0 && <a href="#/invoices?f=drift" data-testid="drift-more"
                className="mt-2 inline-flex min-h-11 sm:min-h-9 items-center text-sm font-bold text-amber-900 underline">ועוד <span className="num mx-1">{drift.more}</span> בטבלת החשבוניות ←</a>}
            </div>
          )}
          {queue.length > 0 && <input type="search" value={qq} onChange={e => { setQq(e.target.value); setQShown(PAGE_SIZE); }} data-testid="queue-find" autoComplete="off"
            placeholder="חיפוש לפי שם, מס׳ חשבונית או טלפון" aria-label="חיפוש בתור האישורים"
            className={`${inputCls} mb-3`} />}
          {queue.length === 0 ? <p className="text-ink-500 py-8 text-center">אין מה לאשר — הכול מטופל ✨</p> : shownQueue.length === 0 ? (
            <p className="text-ink-500 py-8 text-center" data-testid="queue-empty">אין בתור תזכורת שמתאימה ל«{qq.trim()}». <button type="button" onClick={() => setQq('')} className="font-bold underline cursor-pointer">ניקוי החיפוש</button></p>
          ) : (
            <ul className="divide-y divide-ink-200">
              {pageOf(shownQueue, qShown).visible.map(i => (
                <li key={i.id} className="flex items-center gap-3 py-3">
                  <div className="h-10 w-10 shrink-0 rounded-full bg-brand-50 text-brand-700 grid place-items-center font-bold">{customerOf(i.customerId).name.slice(0, 1)}</div>
                  <div className="min-w-0 flex-1">
                    <div className="font-bold break-words">{customerOf(i.customerId).name}</div>
                    <div className="text-sm text-ink-500">{live && pendingOf(i.id)?.count
                      ? <span data-testid="queue-merged"><span className="num">{pendingOf(i.id)!.count}</span> חשבוניות · <b className="text-ink-900">{pendingOf(i.id)!.totalText}</b></span>
                      : <b className="text-ink-900">{fmtMoney(i.amount, i.currency)}</b>} · <LateBadge days={daysOverdue(i.dueAt, today)} />{i.dueEstimated && <DueEstimatedBadge />} · {STEP_LABEL[nextStep(i)]}
                      {live && blockKind(pendingOf(i.id)?.block) === 'hard' && <span className="text-critical-ink font-bold"> · ⛔ {BLOCK_LABEL[pendingOf(i.id)!.block!] ?? pendingOf(i.id)!.block}</span>}
                      {live && blockKind(pendingOf(i.id)?.block) === 'reapprove' && <span className="text-amber-700 font-bold"> · ⏳ {REAPPROVE_LABEL[pendingOf(i.id)!.block!]}</span>}
                      {live && lapsedChip(pendingOf(i.id)?.promiseLapsed, pendingOf(i.id)?.promiseSaid, pendingOf(i.id)?.promiseAmount) && <span className="block text-critical-ink font-bold" data-testid="queue-promise-lapsed">{lapsedChip(pendingOf(i.id)?.promiseLapsed, pendingOf(i.id)?.promiseSaid, pendingOf(i.id)?.promiseAmount)}</span>}
                      {live && wrongAccountChip(pendingOf(i.id)?.wrongAccount) && <span className="block text-amber-900 font-bold" data-testid="queue-wrong-account">{wrongAccountChip(pendingOf(i.id)?.wrongAccount)}</span>}
                      {!live && mockAmountCheck(i, invoices).length > 0 && <span className="text-amber-700 font-bold" data-testid="mock-amount-check"> · ⏳ {REAPPROVE_LABEL.amount_check}</span>}</div>
                  </div>
                  <Button size="sm" onClick={() => setOpen(i)}>תצוגה ואישור</Button>
                </li>
              ))}
            </ul>
          )}
          {shownQueue.length > 0 && (() => { const pg = pageOf(shownQueue, qShown); return <ShowMore hidden={pg.hidden} next={pg.next} onMore={() => setQShown(n => n + PAGE_SIZE)} testId="queue-more" />; })()}
        </Card>

        <div className="space-y-6">
          <Card className="p-5">
            <h2 className="text-lg font-extrabold mb-3">כמה זמן החשבוניות פתוחות</h2>
            <div className="flex h-4 rounded-full overflow-hidden bg-ink-100" role="img" aria-label="התפלגות לפי זמן פתיחה">
              {(Object.keys(aging) as Aging[]).map(a => aging[a] > 0 && <div key={a} className={AGING_COLOR[a]} style={{ width: `${(aging[a] / agingTotal) * 100}%` }} />)}
            </div>
            <ul className="mt-3 space-y-1.5 text-sm">
              {(Object.keys(aging) as Aging[]).map(a => (
                <li key={a} className="flex items-center gap-2"><span className={`h-2.5 w-2.5 rounded-full ${AGING_COLOR[a]}`} />{AGING_LABEL[a]}<b className="ms-auto">{fmtIls(aging[a])}</b></li>
              ))}
            </ul>
          </Card>
          {live && <><NeedsYou /><PlansCard /><Outbox />{demoSim && <ReplySim />}</>}
        </div>
      </div>
      {open && <MessagePreview invoice={open} onClose={() => setOpen(null)} />}
    </div>
  );
}

const agingTotalRisk = (a: Record<Aging, number>) => a.d61_90 + a.d90p;

function Kpi({ label, value, sub, tone, hero, meter }: { label: string; value: string; sub: string; tone?: 'late' | 'good'; hero?: boolean; meter?: number }) {
  if (hero) return (
    <div className="rounded-2xl bg-ink-900 text-white p-4 md:p-5 shadow-card">
      <div className="text-sm text-ink-400">{label}</div>
      <div className="text-2xl md:text-4xl font-extrabold font-display mt-1 text-brand num">{value}</div>
      <div className="text-xs text-ink-400 mt-1">{sub}</div>
      {meter != null && <div className="mt-3 h-1.5 rounded-full bg-white/10 overflow-hidden" role="meter" aria-valuenow={meter} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
        <div className="h-full bg-brand rounded-full" style={{ width: `${Math.min(100, meter)}%` }} /></div>}
    </div>
  );
  return (
    <Card className="p-4">
      <div className="text-sm text-ink-500">{label}</div>
      <div className={`text-xl md:text-3xl font-extrabold font-display mt-1 num ${tone === 'late' ? 'text-late-ink' : tone === 'good' ? 'text-brand-700' : ''}`}>{value}</div>
      <div className="text-xs text-ink-500 mt-0.5">{sub}</div>
    </Card>
  );
}

/** גרף גבייה: עמודות לכל תקופה + שטח מצטבר. SVG טהור, בלי ספרייה. RTL — הכי חדש משמאל. */
function CollectionChart({ bars, cum, live, other }: { bars: Bar[]; cum: number[]; live: boolean; other: string }) {
  const W = 600, H = 160;
  const max = Math.max(...bars.map(b => b.value), 1);
  const total = cum.at(-1) ?? 0;
  const bw = W / Math.max(bars.length, 1);
  return (
    <Card className="p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-lg font-extrabold">גרף גבייה <span className="text-sm font-medium text-ink-500">{live ? '· לפי שבוע, 8 שבועות' : '· לפי חודש (דמו)'}</span></h2>
        <div className="text-sm text-ink-500">סה״כ <b className="text-brand-700 num">{fmtIls(total)}</b>{other && <span data-testid="chart-other"> · {other}, לא בגרף</span>}</div>
      </div>
      <svg viewBox={`0 0 ${W} ${H + 24}`} className="w-full h-auto mt-3" role="img" aria-label={`גבייה מצטברת ${fmtIls(total)}`} data-testid="collection-chart">
        <defs><linearGradient id="g" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#10B981" stopOpacity=".28" /><stop offset="1" stopColor="#10B981" stopOpacity="0" /></linearGradient></defs>
        <path d={areaPath(cum, W, H, bw / 2)} fill="url(#g)" />
        {bars.map((b, i) => {
          const h = (b.value / max) * (H - 8);
          const x = W - (i + 1) * bw + bw * 0.22;
          return (
            <g key={b.label}>
              <rect x={x} y={H - h} width={bw * 0.56} height={Math.max(h, b.value ? 2 : 0)} rx="6" fill={i === bars.length - 1 ? '#10B981' : '#0F172A'} opacity={i === bars.length - 1 ? 1 : 0.85}>
                <title>{`${b.label}: ${fmtIls(b.value)}`}</title>
              </rect>
              <text x={x + bw * 0.28} y={H + 18} textAnchor="middle" fontSize="12" fill="#5F6F85">{b.label}</text>
            </g>
          );
        })}
        <line x1="0" x2={W} y1={H} y2={H} stroke="#E2E8F0" />
      </svg>
    </Card>
  );
}

const PLAN_TONE: Record<PlanTone, string> = {
  good: 'bg-brand-50 text-brand-700 ring-brand/40', warn: 'bg-amber-50 text-amber-900 ring-amber-300', done: 'bg-ink-50 text-ink-700 ring-ink-200',
};
/** מנהל 334: הסדרים שאושרו — כמה שולם, מה הבא, ותג מצב (פעיל / תשלום לא התקבל / הושלם). קריאה בלבד. */
function PlansCard() {
  const { plans, customers, today } = useApp();
  const shown = plansVisible(plans);
  if (!shown.length) return null;
  const nameOf = (bid: number) => customers.find(c => c.backendId === bid)?.name ?? `לקוח ${bid}`;
  return (
    <Card className="p-5">
      <h2 className="text-lg font-extrabold mb-1">הסדרי תשלומים</h2>
      <p className="text-xs text-ink-500 mb-3">הסדרים שאישרתם — כמה כבר שולם ומה התשלום הבא.</p>
      <ul className="space-y-2.5" data-testid="plans">
        {shown.map(p => {
          const b = planBadgeFor(p)!; const pr = p.progress;
          // מנהל 608 (מבקר 394 · HHHHH): הסדר פגום (progress=null) לא נעלם — שורה מסומנת במקום פס התקדמות
          if (!pr) return (
            <li key={p.id} className="rounded-lg bg-amber-50 p-3 text-sm" data-testid="plan" data-status={p.status} data-corrupt="1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-bold">{nameOf(p.customer_id)}</span>
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ring-1 ${PLAN_TONE[b.tone]}`} data-testid="plan-badge">{b.label}</span>
              </div>
              <div className="text-xs text-amber-900 mt-1">{b.hint}</div>
            </li>
          );
          const pct = paidPct(pr);
          return (
            <li key={p.id} className="rounded-lg bg-ink-50 p-3 text-sm" data-testid="plan" data-status={p.status} data-queued={p.offer_queued ? '1' : undefined} data-held={p.status === 'missed' ? p.reminders_held : undefined}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-bold">{nameOf(p.customer_id)}</span>
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ring-1 ${PLAN_TONE[b.tone]}`} data-testid="plan-badge">{b.label}</span>
              </div>
              <div className="mt-2 h-2 rounded-full bg-ink-200 overflow-hidden" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}
                aria-label={`שולם ${pct}% מההסדר`}>
                <div className="h-full bg-brand" style={{ width: `${pct}%` }} />
              </div>
              <div className="text-xs text-ink-700 mt-1"><span className="num">{fmtMoney(pr.paid_agorot / 100, p.currency)}</span> מתוך <span className="num">{fmtMoney(pr.total_agorot / 100, p.currency)}</span> · <span className="num">{pr.done}/{pr.count}</span> תשלומים</div>
              <div className={`text-xs mt-0.5 ${p.status === 'missed' ? 'text-amber-900 font-bold' : 'text-ink-500'}`} data-testid="plan-next">{nextLine(pr, today, n => fmtMoney(n, p.currency))}</div>
              <div className="text-xs text-ink-500 mt-0.5" data-testid="plan-hint">{b.hint}</div>
              {(() => {
                // גבי עיצוב 23.12 (מנהל 686 → מעצב): הדרך מהרמז לפעולה — אותן גלולות כמו בכרטיסי «דורש טיפול»
                const ha = heldActions(p); if (!ha) return null;
                const bid = p.customer_id, pz = ha.resume && customers.some(c => c.paused && c.backendId === bid);
                const linkCls = 'inline-flex items-center gap-1 min-h-11 rounded-full border border-amber-300 bg-white px-3 text-xs font-bold text-ink-900 hover:bg-amber-100';
                return <div className="mt-2 flex flex-wrap gap-2" data-testid="plan-held-actions">
                  {pz && <a href={`#paused-${bid}`} data-testid="plan-act-resume" className={linkCls}
                    onClick={e => { e.preventDefault(); const t = document.getElementById(`paused-${bid}`); t?.scrollIntoView({ block: 'center' }); t?.focus({ preventScroll: true }); }}>
                    <span aria-hidden>⏸️</span> {HELD_RESUME_LABEL} ↓</a>}
                  <a href={auditCustomerHref(bid)} data-testid="plan-act-audit" className={linkCls}><span aria-hidden>📜</span> {HELD_AUDIT_LABEL} ←</a>
                </div>;
              })()}
            </li>
          );
        })}
      </ul>
    </Card>
  );
}

/** יומן היוצאים של השרת — כל מה ש*היה* נשלח (DryRunSender). הוכחה חיה שהזרימה עובדת. */
function Outbox() {
  const { outbox } = useApp();
  const last = [...outbox].reverse().slice(0, 6);
  // גבי עיצוב 8.12 (Grok, 390px): line-clamp-2 חתך את ההודעה בלי דרך לקרוא את ההמשך ⇒ «הצגת ההודעה המלאה»
  const [open, setOpen] = useState<Set<string>>(() => new Set());
  return (
    <Card className="p-5" >
      <h2 className="text-lg font-extrabold mb-1">יומן יוצאים <span className="text-xs font-bold bg-ink-100 rounded-full px-2 py-0.5 align-middle">dry-run</span></h2>
      <p className="text-xs text-ink-500 mb-3">מה שגבי <b>היה</b> שולח. שום הודעה לא יצאה באמת.</p>
      {last.length === 0 ? <p className="text-sm text-ink-500">עוד לא נשלח דבר.</p> : (
        <ul className="space-y-2" data-testid="outbox">
          {last.map(m => (
            <li key={m.id} className="rounded-lg bg-ink-50 p-2.5 text-xs">
              <div className="flex justify-between font-bold mb-1"><span>{m.channel === 'sms' ? '📱 SMS' : '✉️ מייל'}</span><span className="num text-ink-500">{m.to}</span></div>
              <div className={`text-ink-700 whitespace-pre-line break-words ${open.has(m.id) ? '' : 'line-clamp-2'}`} data-testid="outbox-body">{m.body}</div>
              {m.body.length > 90 && <button type="button" data-testid="outbox-more" aria-expanded={open.has(m.id)}
                onClick={() => setOpen(s => { const n = new Set(s); if (n.has(m.id)) n.delete(m.id); else n.add(m.id); return n; })}
                className="mt-1 inline-flex min-h-11 sm:min-h-9 items-center text-xs font-bold text-ink-700 underline cursor-pointer">
                {open.has(m.id) ? 'הצגה מקוצרת' : 'הצגת ההודעה המלאה'}</button>}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

const INTENT_LABEL: Record<string, string> = {
  paid_claim: 'טוען ששילם ⇒ התזכורות הושהו, עבר אליך לבדיקה', opt_out: 'ביקש הסרה ⇒ לא נפנה אליו יותר',
  how_to_pay: 'שאל איך משלמים ⇒ נשלח קישור תשלום', plan_request: 'ביקש פריסה ⇒ נוצרה הצעה לאישורך',
  dispute: 'מחלוקת ⇒ עצירה והעברה אליך', copy_request: 'ביקש העתק חשבונית ⇒ מענה אוטומטי', thanks: 'תודה ⇒ אין צורך בפעולה', unknown: 'לא ברור ⇒ עבר אליך', unknown_sender: 'שולח לא מוכר ⇒ עבר אליך',
};
/** סימולציה של תשובת לקוח (POST /inbound) — כדי להראות בדמו מה גבי עושה עם תשובות. */
function ReplySim() {
  const { customers, reload, showFail } = useApp();
  const withPhone = customers.filter(c => c.phone);
  const [cid, setCid] = useState(withPhone[0]?.id ?? '');
  const [text, setText] = useState('איך אפשר לשלם?');
  const [res, setRes] = useState<string | null>(null);
  const c = customers.find(x => x.id === cid);
  return (
    <Card className="p-5">
      <h2 className="text-lg font-extrabold mb-1">סימולציה: לקוח עונה</h2>
      <p className="text-xs text-ink-500 mb-3">נכנס לשרת כמו SMS נכנס (dry-run).</p>
      <div className="space-y-2">
        <select className="w-full h-11 rounded-lg border border-ink-200 px-2 bg-white" value={cid} onChange={e => setCid(e.target.value)} aria-label="לקוח">
          {withPhone.map(x => <option key={x.id} value={x.id}>{x.name}</option>)}
        </select>
        <div className="flex flex-wrap gap-1.5">
          {['איך אפשר לשלם?', 'שילמתי כבר', 'אפשר ב-3 תשלומים?', 'הסר'].map(t => (
            <button key={t} onClick={() => setText(t)} className={`inline-flex items-center min-h-11 sm:min-h-9 min-w-11 justify-center rounded-full px-3 py-1 text-xs border cursor-pointer ${text === t ? 'bg-ink-900 text-white border-ink-900' : 'border-ink-200'}`}>{t}</button>
          ))}
        </div>
        <input className="w-full h-11 rounded-lg border border-ink-200 px-3" value={text} onChange={e => setText(e.target.value)} aria-label="תוכן התשובה" />
        <Button size="sm" className="w-full" disabled={!c?.phone || !text.trim()} onClick={async () => {
          try {
            const r = await api.inbound('sms', c!.phone!, text);
            setRes(`${r.owner_summary ?? INTENT_LABEL[r.intent] ?? r.intent}${r.auto_reply ? ` · מענה אוטומטי: "${r.auto_reply}"` : ''}${r.draft_id ? ' · טיוטת מענה ממתינה לאישורך ב«תשובות לקוחות»' : ''}`);
            await reload().catch(() => { /* הפעולה בוצעה; כשל ברענון ⇒ הפס «הנתונים לא עודכנו» */ });
          } catch (e) { showFail(failPrefix('לא נשלח', (e as Error).message)); }
        }}>שלח תשובה (סימולציה)</Button>
        {res && <p className="text-sm rounded-lg bg-brand-50 text-brand-700 p-2.5" data-testid="reply-result">{res}</p>}
      </div>
    </Card>
  );
}

// סיבת השהיה = כוונת מנוע השיחה (app/conversation.py Intent), אפשר עם ':until=YYYY-MM-DD'. לעולם לא מציגים קוד גולמי.
const PAUSE_LABEL: Record<string, string> = {
  paid_claim: 'כתב/ה ששילם/ה. בדקו בחשבון ואז חדשו', promise: 'הבטיח/ה לשלם', plan_request: 'ביקש/ה פריסה. ממתין להצעה שלכם',
  plan_accept: 'הסכים/ה להצעת הפריסה', plan_reject: 'דחה/תה את הצעת הפריסה', cant_pay: 'כתב/ה שאין אפשרות לשלם כרגע',
  dispute: 'יש מחלוקת על החשבונית', legal: 'הוזכר עניין משפטי', distress: 'נראה שהלקוח/ה במצוקה. כדאי לפנות אישית',
  callback: 'ביקש/ה שתחזרו אליו/ה', wrong_person: 'כתב/ה שזה לא המספר הנכון', abusive: 'תגובה פוגענית. כדאי לטפל אישית',
  credit_review: 'יש זיכוי שלא שויך לחשבונית. בדקו במערכת החשבוניות ואז חדשו',
  // מנהל 376: חשבונית בהסדר שפרטי הקשר שלה השתנו בקובץ CSV
  csv_contact_changed: 'פרטי הקשר השתנו בקובץ (חשבונית בהסדר). עדכנו טלפון/מייל ואז חדשו',
  // מבקר 244: מטבע חשבונית השתנה במקור (USD ⇒ ILS)
  currency_changed: 'המטבע של חשבונית השתנה במקור. בדקו שהסכום והמטבע נכונים ואז חדשו',
  // critic סבב 52: השהיות שבעל העסק סימן בעצמו קיבלו «מושהה עד שתבדקו»
  // critic סבב 155: המנוע קובע אותן גם מהודעת הלקוח («אני בן 14») ⇒ לא «סימנתם», ואזהרה בחידוש (PROTECTIVE)
  minor: 'קטין/ה (לפי הודעת הלקוח או סימון שלכם). פנו להורה, לא ללקוח',
  deceased: 'נפטר/ה (לפי הודעה או סימון שלכם). אין לשלוח תזכורות',
  insolvency: 'הליך חדלות פירעון (לפי הודעה או סימון שלכם). בדקו עם עו״ד לפני חידוש',
  // critic סבב 155: סיבות בלי תווית הוצגו «מושהה עד שתבדקו»
  shared_contact_urgent: 'הודעה דחופה מכתובת של כמה לקוחות. שייכו בכרטיס «כתובת משותפת»',
  shared_contact_paid_claim: 'כתבו ששילמו מכתובת של כמה לקוחות. שייכו בכרטיס «כתובת משותפת»',
  shared_contact_promise: 'הבטיחו לשלם מכתובת של כמה לקוחות. שייכו בכרטיס «כתובת משותפת»',
  shared_contact_plan_request: 'ביקשו הסדר תשלומים מכתובת של כמה לקוחות. שייכו בכרטיס «כתובת משותפת»',
  sensitive: 'כתב/ה על מצב רגיש (מחלה, אשפוז, אבל). כדאי לפנות אישית',
  // גבי מנוע סבב 10: סיבות שהמנוע מזהה מתשובת הלקוח
  soft_no_contact: 'ביקש/ה שלא יפנו אליו/ה. רק בעל העסק מחליט: הסרה או חידוש',   // מנהל 815 (משפט 15.12 §2)
  channel_pref: 'ביקש/ה ערוץ אחר (מייל/SMS). עדכנו ערוץ ואז חדשו', foreign_language: 'כתב/ה בשפה זרה. כדאי לענות אישית',
  long_message: 'כתב/ה הודעה ארוכה שלא נקראה במלואה. קראו את כולה ואז חדשו',   // מנהל 824
  standing_order_claim: 'כתב/ה שיש הוראת קבע קיימת. בדקו מה נגבה ואז חדשו',   // מנהל 864
};
/** critic סבב 155: סיבות שבהן חידוש עלול לשלוח תזכורת תשלום לקטין, לנפטר או למי שבהליך — אזהרה לפני החידוש. */
const PROTECTIVE = new Set(['minor', 'deceased', 'insolvency', 'distress', 'sensitive', 'legal']);
export function resumeWarning(reason: string): string | null {
  return PROTECTIVE.has(reason.split(':until=')[0]) ? 'שימו לב: חידוש ישלח שוב תזכורות תשלום לאותו נייד/מייל. חדשו רק אחרי שבדקתם.' : null;
}
export function pauseLabel(reason: string): string {
  const [base, until] = reason.split(':until=');
  const txt = PAUSE_LABEL[base] ?? 'מושהה עד שתבדקו';
  return until ? `${txt} · עד ${until.split('-').reverse().join('.')}` : txt;
}
/** "דורש טיפול": לקוחות מושהים (חידוש בלחיצה כפולה) + הצעות פריסה שממתינות לאישורך. */
function NeedsYou() {
  const { customers, invoices, plans, notices, reload, showToast, showFail, me } = useApp();
  const [armed, setArmed] = useState<string | null>(null);
  const [planConfirm, setPlanConfirm] = useState<Record<number, boolean>>({});   // critic סבב 49: סכום חריג
  const seen = new Set<number>();
  const paused = customers.filter(c => c.paused && c.backendId != null && !seen.has(c.backendId) && seen.add(c.backendId));
  const proposed = plans.filter(p => p.status === 'proposed');
  const nameOfCustomer = (bid: number) => customers.find(c => c.backendId === bid)?.name ?? `לקוח ${bid}`;
  const numOf = (iid: number) => invoices.find(i => i.id === String(iid))?.number ?? String(iid);
  const act = async (key: string, fn: () => Promise<unknown>, done: string | ((res: unknown) => string),
    already?: Already) => {
    if (armed !== key) { setArmed(key); window.setTimeout(() => setArmed(a => a === key ? null : a), 4000); return; }
    setArmed(null);
    // הפעלה 143: כשל ברענון אחרי פעולה שהצליחה אינו «לא בוצע» (הפס «הנתונים לא עודכנו» מטפל בו)
    // הפעלה 147: 409 «כבר אושרה» (ניסיון חוזר אחרי תשובה שאבדה) אינו כשל: מרעננים ומציגים «כבר אושרה קודם»
    let was = false;
    let res: unknown;
    try { res = await fn(); } catch (e) {
      if (!already || !alreadyDone(e, already.want)) { showFail(failPrefix('לא בוצע', (e as Error).message)); return; }
      was = true;
    }
    // מנהל 755: «טופל» שסורב (200 + done:false) אינו «סומן כטופל» — מציגים את הסיבה מהשרת; הכרטיס נשאר במסך
    const refused = doneRefusal(res);
    if (refused) { showFail(failPrefix('לא בוצע', refused)); return; }
    await reload().catch(() => { /* stale / 401 מטופלים ב-store */ }); showToast(was && already ? already.msg : typeof done === 'function' ? done(res) : done);
  };
  if (!paused.length && !proposed.length && !notices.length) return null;
  return (
    <Card className="p-5 border-amber-200" >
      <h2 className="text-lg font-extrabold mb-1">דורש טיפול שלך</h2>
      <p className="text-xs text-ink-500 mb-3">גבי עצר כאן ומחכה להחלטה שלך. אישור = לחיצה כפולה.</p>
      <ul className="space-y-2.5" data-testid="needs-you">
        {notices.map(n => (
          <li key={`n${n.id}`} className={`rounded-lg border-s-4 p-3 text-sm ${n.tone === 'warn' ? 'bg-amber-50 border-amber-400' : 'bg-ink-50 border-ink-300'}`} data-testid="notice" data-intent={n.intent}>
            <div className="font-bold leading-snug"><span aria-hidden>{n.icon}</span> {n.title}</div>
            {/* גבי עיצוב 7.12: 12px בקו 16 היה קיר טקסט ב-390px (6–7 שורות צפופות) ⇒ 13px ומרווח שורות */}
            <div className="text-ink-700 text-[13px] leading-relaxed mt-1 whitespace-pre-line">{n.body}</div>
            {/* מנהל 416 (QA e2e): כרטיס הכרעה על לקוח מסוים (הסרה בירושה / מייל שחזר) לא אמר על מי מדובר — שני כרטיסים
                נראו זהים, והכפתור «בטל את ההסרה» היה הימור. השם (+טלפון/מייל) מהרשימה; לא נמצא ⇒ בלי שורה. */}
            {n.customerId != null && (() => {
              const c = customers.find(x => x.backendId === n.customerId);
              const reach = c?.phone || c?.email;
              return c ? <div className="text-ink-900 text-xs font-bold mt-1" data-testid="notice-customer">
                לקוח/ה: {c.name}{reach ? <> · <bdi dir="ltr">{reach}</bdi></> : null}</div> : null;
            })()}
            {/* גבי עיצוב 7.12 (ACT_CARDS): הגוף אומר «חדשו תזכורות» / «בדקו ביומן» — כאן הדרך לשם, לא רק «✓ טופל» */}
            {n.actCustomerId != null && (() => {
              const bid = n.actCustomerId, pz = paused.find(c => c.backendId === bid);
              // גלולות קומפקטיות בשורה אחת (390px): יעד 40px, ניגודיות ink-900 על לבן
              const linkCls = 'inline-flex items-center gap-1 min-h-11 rounded-full border border-amber-300 bg-white px-3 text-xs font-bold text-ink-900 hover:bg-amber-100';
              return <div className="mt-2 flex flex-wrap gap-2" data-testid="notice-actions">
                {pz && <a href={`#paused-${bid}`} data-testid="notice-act-resume" className={linkCls}
                  onClick={e => { e.preventDefault(); const t = document.getElementById(`paused-${bid}`); t?.scrollIntoView({ block: 'center' }); t?.focus({ preventScroll: true }); }}>
                  <span aria-hidden>⏸️</span> לחידוש התזכורות ↓</a>}
                {<a href={auditCustomerHref(bid)} data-testid="notice-act-audit" className={linkCls}><span aria-hidden>📜</span> יומן הלקוח/ה ←</a>}
              </div>;
            })()}
            {/* critic סבב 172ב: «✓ טופל» סוגר רק את ההתראה; הבקשה עצמה נסגרת במרשם עם תיעוד */}
            {n.intent === 'dsr' && <a href="#/inbox?dsr=1" data-testid="notice-dsr-link"
              className="mt-1 inline-flex items-center min-h-11 text-xs font-bold text-ink-700 underline">למרשם הבקשות — סגירה עם תיעוד ←</a>}
            {/* הכרעת Grok 17.12 (משפט 15.12 §1–§2): הלקוח/ה ביקש/ה שלא יפנו ⇒ הסרה = הפעולה המומלצת, כפתור ראשי */}
            {n.optOutCustomerId != null && (
              <Button size="sm" variant={armed === `oo${n.id}` ? 'dark' : 'primary'} className="mt-2 me-2" data-testid="notice-optout"
                onClick={() => act(`oo${n.id}`, () => api.optOut(n.optOutCustomerId!), 'הלקוח/ה הוסר/ה — לא יישלחו אליו/ה עוד תזכורות')}>
                {armed === `oo${n.id}` ? '⚠ לחצו שוב להסרה סופית' : '⛔ הסרה (מומלץ — ביקש/ה שלא יפנו)'}</Button>
            )}
            {/* critic סבב 177א: הכרטיס לא נסגר ב«טופל» — יורד רק בחידוש המתועד בבאנר שלמעלה */}
            {n.intent === 'restore_hold' ? (
              <a href="#/dashboard" data-testid="notice-restore-link" onClick={e => { e.preventDefault(); document.getElementById('restore-hold')?.scrollIntoView({ block: 'center' }); }}
                className="mt-1 inline-flex items-center min-h-11 text-xs font-bold text-ink-700 underline">לחידוש השליחה עם תיעוד — בבאנר האדום למעלה ↑</a>
            ) : n.intent === BOUNCE_REVIEW && n.customerId != null ? (
              // critic סבב 192: «טופל» השאיר את ההשהיה בשקט — כאן רק הכרעה (השרת מסרב ל«טופל» כל עוד ההשהיה פעילה)
              <div className="flex flex-wrap gap-2 mt-2">
                <Button size="sm" variant={armed === `bk${n.id}` ? 'dark' : 'outline'} data-testid="notice-bounce-keep"
                  onClick={() => act(`bk${n.id}`, () => api.emailBounce(n.customerId!, false), 'הכתובת סומנה תקינה — המיילים חוזרים')}>
                  {armed === `bk${n.id}` ? 'לחצו שוב לאישור' : 'הכתובת תקינה — החזר מיילים'}</Button>
                <Button size="sm" variant={armed === `bb${n.id}` ? 'dark' : 'outline'} data-testid="notice-bounce-block"
                  onClick={() => act(`bb${n.id}`, () => api.emailBounce(n.customerId!, true), 'הכתובת נחסמה למייל — SMS ממשיך')}>
                  {armed === `bb${n.id}` ? 'לחצו שוב לאישור' : 'המייל באמת חזר — חסום'}</Button>
              </div>
            ) : n.intent === 'api_mass_vanish' && !isStaff(me) ? (
              // מנהל 416 (מבקר 249🟠): הסנכרון לא סגר את החשבוניות שנעלמו — בעל העסק מכריע אם באמת שולמו
              <div className="flex flex-wrap gap-2 mt-2">
                <Button size="sm" variant={armed === `mv${n.id}` ? 'dark' : 'outline'} data-testid="notice-mass-close"
                  onClick={() => act(`mv${n.id}`, () => api.acceptMassClose(n.id),
                    r => `${(r as { closed?: number } | null)?.closed ?? 0} חשבוניות סומנו כשולמו`)}>
                  {armed === `mv${n.id}` ? 'לחצו שוב לאישור' : 'כולן באמת שולמו — סמן כשולמו'}</Button>
                <Button size="sm" variant={armed === `n${n.id}` ? 'dark' : 'outline'} data-testid="notice-done"
                  onClick={() => act(`n${n.id}`, () => api.ownerDone(n.id), 'החשבוניות נשארות פתוחות — סומן כטופל')}>
                  {armed === `n${n.id}` ? 'לחצו שוב לאישור' : 'השאר פתוחות — אבדוק את החיבור'}</Button>
              </div>
            ) : n.intent === 'send_error' && n.draftId != null ? (
              // מנהל 660 (מבקר 422 · EEEEEEE): תשובה שנכשלה בשליחה — שליחה חוזרת בלי להקליד מחדש (השרת בודק שוב הכול)
              <div className="flex flex-wrap gap-2 mt-2">
                {/* מנהל 666 (המשך OOOOOOO): השרת כבר יודע שהשליחה החוזרת תידחה ⇒ הסבר במקום כפתור שייכשל */}
                {n.resendBlocked ? <p className="basis-full text-xs font-bold text-ink-700" data-testid="notice-resend-blocked">{n.resendBlocked}</p> :
                <Button size="sm" variant={armed === `rs${n.id}` ? 'dark' : 'outline'} data-testid="notice-resend"
                  onClick={() => act(`rs${n.id}`, () => api.approveDraft(n.draftId!),
                    r => { const st = (r as { status?: string } | null)?.status;
                      return st === 'approved' ? 'התשובה בתור — תצא בחלון השליחה הבא'
                        : st === 'sent_dry_run' || st === 'sent' ? 'התשובה נשלחה שוב' : 'התשובה עדיין לא נשלחה — ראו את הכרטיס'; })}>
                  {armed === `rs${n.id}` ? 'לחצו שוב לאישור' : '🔁 שלח שוב'}</Button>}
                <Button size="sm" variant={armed === `n${n.id}` ? 'dark' : 'outline'} data-testid="notice-done"
                  onClick={() => act(`n${n.id}`, () => api.ownerDone(n.id), 'סומן כטופל — התשובה לא תישלח')}>
                  {armed === `n${n.id}` ? 'לחצו שוב לאישור' : n.resendBlocked ? 'הבנתי — טופל' : 'לא צריך — טופל'}</Button>
              </div>
            ) : n.intent === 'wrong_number_new_contact' && n.customerId != null && !isStaff(me) ? (
              // מנהל 658 (מבקר 426 · KKKKKKK): «מספר שגוי» נרשם מזר — המקור נתן פרטים חדשים; בעל העסק מחדש או משאיר עצור
              <div className="flex flex-wrap gap-2 mt-2">
                <Button size="sm" variant={armed === `wn${n.id}` ? 'dark' : 'outline'} data-testid="notice-wrong-number-lift"
                  onClick={() => act(`wn${n.id}`, () => api.liftWrongNumber(n.customerId!), 'התזכורות חודשו לפרטים החדשים — הבאות לאישורכם')}>
                  {armed === `wn${n.id}` ? 'לחצו שוב לאישור' : 'הפרטים החדשים נכונים — חדש תזכורות'}</Button>
                <Button size="sm" variant={armed === `n${n.id}` ? 'dark' : 'outline'} data-testid="notice-done"
                  onClick={() => act(`n${n.id}`, () => api.ownerDone(n.id), 'התזכורות נשארות עצורות — סומן כטופל')}>
                  {armed === `n${n.id}` ? 'לחצו שוב לאישור' : 'השאר עצור/ה'}</Button>
              </div>
            ) : n.intent === 'inherited_optout' && n.customerId != null && !isStaff(me) ? (
              // מנהל 405 (מבקר 240א) · מנהל 655 (הכרעת 5.12 — ההסרה לא עוברת, רק השהיית-בדיקה): שחרור «אדם אחר», או השארה עצורה
              <div className="flex flex-wrap gap-2 mt-2">
                <Button size="sm" variant={armed === `il${n.id}` ? 'dark' : 'outline'} data-testid="notice-inherited-lift"
                  onClick={() => act(`il${n.id}`, () => api.liftInheritedOptout(n.customerId!), 'אושר: זה אדם אחר — התזכורות הבאות לאישורכם')}>
                  {armed === `il${n.id}` ? 'לחצו שוב לאישור' : 'זה אדם אחר — שחרר את התזכורות'}</Button>
                <Button size="sm" variant={armed === `n${n.id}` ? 'dark' : 'outline'} data-testid="notice-done"
                  onClick={() => act(`n${n.id}`, () => api.ownerDone(n.id), 'התזכורות נשארות עצורות — סומן כטופל')}>
                  {armed === `n${n.id}` ? 'לחצו שוב לאישור' : 'השאר עצור/ה'}</Button>
              </div>
            ) : n.creditCustomerId != null && paused.some(c => c.backendId === n.creditCustomerId && c.paused === 'credit_review') ? (
              // מנהל 756: הגוף אומר «בדקו ואז חדשו» — החידוש כאן, בלי לחפש את שורת הלקוח; «טופל» לבדו מסורב כל עוד מושהה (754)
              <div className="flex flex-wrap gap-2 mt-2">
                <Button size="sm" variant={armed === `cr${n.id}` ? 'dark' : 'outline'} data-testid="notice-credit-resume"
                  onClick={() => act(`cr${n.id}`, () => api.resumeCreditReview(n.id), 'התזכורות חודשו — הכרטיס נסגר')}>
                  {armed === `cr${n.id}` ? 'לחצו שוב לאישור' : 'בדקתי — חדש תזכורות'}</Button>
                <Button size="sm" variant={armed === `n${n.id}` ? 'dark' : 'outline'} data-testid="notice-done"
                  onClick={() => act(`n${n.id}`, () => api.ownerDone(n.id), 'סומן כטופל')}>
                  {armed === `n${n.id}` ? 'לחצו שוב לאישור' : '✓ טופל'}</Button>
              </div>
            ) : n.linked?.length && n.ownerAssignOnly && isStaff(me) ? (
              // גבי עיצוב 22.12 (שארית 861): «אל תפנו אליי» מכתובת משותפת — השיוך משחרר השהיות ⇒ בעל העסק בלבד (השרת: 403)
              <div className="mt-2 flex flex-wrap items-center gap-2" data-testid="notice-assign-locked">
                {n.linked.map(c => <Button key={c.id} size="sm" variant="outline" disabled title="רק בעל העסק משייך את הבקשה הזו">{`שייך ל${c.name}`}</Button>)}
                <Button size="sm" variant="outline" disabled title="רק בעל העסק משייך את הבקשה הזו">אף אחד מהם</Button>
                <span data-testid="owner-only-badge" className="whitespace-nowrap rounded-full bg-ink-100 px-2 py-0.5 text-xs font-bold text-ink-700">{OWNER_ONLY_TAG}</span>
                <span data-testid="notice-staff-hint" className="w-full text-xs text-ink-700">{SOFT_NO_CONTACT_STAFF_HINT}</span>
              </div>
            ) : n.linked?.length ? (
              // critic סבב 149: החלטה 5 — בעל העסק בוחר למי הפנייה שייכת (רק אז המנוע מטפל בה); «אף אחד» משחרר את ההשהיה
              <div className="flex flex-wrap gap-2 mt-2">
                {n.linked.map(c => (
                  <Button key={c.id} size="sm" variant={armed === `a${n.id}-${c.id}` ? 'dark' : 'primary'} data-testid="notice-assign"
                    onClick={() => act(`a${n.id}-${c.id}`, () => api.assignShared(n.id, c.id),
                      r => requeuedToast(`הפנייה שויכה ל${c.name}`, r))}>
                    {armed === `a${n.id}-${c.id}` ? 'לחצו שוב לאישור' : `שייך ל${c.name}${c.flag ? ` · ${c.flag.split(' — ')[0]}` : ''}`}</Button>
                ))}
                <Button size="sm" variant={armed === `a${n.id}-none` ? 'dark' : 'outline'} data-testid="notice-assign-none"
                  onClick={() => act(`a${n.id}-none`, () => api.assignShared(n.id, null),
                    r => requeuedToast('סומן: אף אחד מהם — התזכורות חודשו', r))}>
                  {armed === `a${n.id}-none` ? 'לחצו שוב לאישור' : 'אף אחד מהם'}</Button>
              </div>
            ) : noticeDoneLocked(me, n.intent) ? (
              // מבקר 195א: התראת-הביטחון מיועדת לבעל העסק — עובד/ת רואה אותה, לא סוגר/ת (השרת: 403)
              <div className="mt-2 flex flex-wrap items-center gap-2" data-testid="notice-done-locked">
                <Button size="sm" variant="outline" disabled title="רק בעל העסק סוגר את ההתראה הזו">✓ טופל</Button>
                <span data-testid="owner-only-badge" className="whitespace-nowrap rounded-full bg-ink-100 px-2 py-0.5 text-xs font-bold text-ink-700">{OWNER_ONLY_TAG}</span>
                {/* מנהל 422 (מבקר 253🟡): הגוף אומר «סמנו כאן» — לעובד/ת אין כפתור; אומרים מי מכריע */}
                {n.intent === 'api_mass_vanish' && <span data-testid="notice-staff-hint" className="w-full text-xs text-ink-700">
                  בעל העסק מכריע אם החשבוניות באמת שולמו. עד אז הן נשארות פתוחות.</span>}
                {/* מנהל 423 (מבקר 254🟡): הסרה שעברה מפרטי קשר קודמים — ההכרעה של בעל העסק */}
                {n.intent === 'inherited_optout' && <span data-testid="notice-staff-hint" className="w-full text-xs text-ink-700">
                  בעל העסק מכריע אם זה אדם אחר. עד אז לא נשלחות ללקוח תזכורות.</span>}
                {n.intent === 'wrong_number_new_contact' && <span data-testid="notice-staff-hint" className="w-full text-xs text-ink-700">
                  בעל העסק מכריע אם לחדש תזכורות לפרטים החדשים. עד אז לא נשלחות ללקוח תזכורות.</span>}
              </div>
            ) : (
            <Button size="sm" variant={armed === `n${n.id}` ? 'dark' : 'outline'} className="mt-2" data-testid="notice-done"
              onClick={() => act(`n${n.id}`, () => api.ownerDone(n.id), 'סומן כטופל')}>
              {armed === `n${n.id}` ? 'לחצו שוב לאישור' : '✓ טופל'}</Button>
            )}
          </li>
        ))}
        {paused.map(c => (
          <li key={`c${c.backendId}`} id={`paused-${c.backendId}`} tabIndex={-1} data-testid="paused-row"
            className="rounded-lg bg-amber-50 p-3 text-sm scroll-mt-24 outline-none focus-visible:ring-2 focus-visible:ring-ink-900 focus:ring-2 focus:ring-amber-500">
            <div className="font-bold"><span aria-hidden>⏸️</span> {c.name}</div>
            <div className="text-ink-700 text-xs mt-0.5">{pauseLabel(c.paused!)}</div>
            {/* גבי עיצוב: לעובד/ת שלא יכול/ה לחדש — בלי «חדשו רק אחרי שבדקתם» (סותר את הנעילה) */}
            {resumeWarning(c.paused!) && !resumeOwnerOnly(me, c.paused) && <div className="text-amber-800 text-xs mt-0.5 font-bold" data-testid="resume-warning">{resumeWarning(c.paused!)}</div>}
            {/* גבי עיצוב 24.12 (משפט 23.12 §3): חידוש על כתובת משותפת משחרר גם את מי שעל אותו מספר — אומרים את זה לפני */}
            {sharedResumeNote(c, customers) && <div className="text-amber-900 text-xs mt-0.5 font-bold" data-testid="resume-shared-note"><span aria-hidden>👥</span> {sharedResumeNote(c, customers)}</div>}
            {resumeOwnerOnly(me, c.paused) ? (
              // מבקר 195: השהיה שבעל העסק סימן — עובד/ת לא מחדש/ת (השרת: 403, critic 191א) ⇒ כפתור נעול + תג
              <div className="mt-2 flex flex-wrap items-center gap-2" data-testid="resume-locked">
                <Button size="sm" variant="outline" disabled aria-disabled="true" title="רק בעל העסק יכול לחדש את התזכורות ללקוח הזה">↻ חידוש תזכורות</Button>
                <span data-testid="owner-only-badge" className="whitespace-nowrap rounded-full bg-ink-100 px-2 py-0.5 text-xs font-bold text-ink-700">{OWNER_ONLY_TAG}</span>
              </div>
            ) : (
            <Button size="sm" variant={armed === `r${c.backendId}` ? 'dark' : 'outline'} className="mt-2"
              onClick={() => act(`r${c.backendId}`, () => api.resume(c.backendId!), `התזכורות ל${c.name} חודשו`)}>
              {armed === `r${c.backendId}` ? 'לחצו שוב לאישור' : '↻ חידוש תזכורות'}
            </Button>
            )}
          </li>
        ))}
        {proposed.map(p => {
          // מנהל 608 (מבקר 394 · HHHHH): הצעה פגומה הוצגה «0 תשלומים · ₪0» עם אישור פעיל — עכשיו הודעה וכפתור כבוי
          if (p.corrupt) return (
            <li key={`p${p.id}`} className="rounded-lg bg-amber-50 p-3 text-sm" data-testid="plan-offer" data-pid={p.id} data-corrupt="1">
              <div className="font-bold">💳 הצעת פריסה · {nameOfCustomer(p.customer_id)} · חשבונית <span className="num">{numOf(p.invoice_id)}</span></div>
              <div className="text-xs text-amber-900 mt-0.5" data-testid="plan-offer-corrupt">⚠ {PLAN_OFFER_CORRUPT}</div>
              <Button size="sm" variant="primary" className="mt-2" disabled={!!p.corrupt}>✓ אישור ההצעה</Button>
            </li>
          );
          const total = p.installments.reduce((s, x) => s + x.amount_agorot, 0) / 100;
          return (
            <li key={`p${p.id}`} className="rounded-lg bg-brand-50 p-3 text-sm" data-testid="plan-offer" data-pid={p.id}>
              <div className="font-bold">💳 הצעת פריסה · {nameOfCustomer(p.customer_id)} · חשבונית <span className="num">{numOf(p.invoice_id)}</span></div>
              <div className="text-xs text-ink-700 mt-0.5">{p.installments.length} תשלומים ללא ריבית · סה״כ {fmtMoney(total, p.currency)}</div>
              <ol className="text-xs text-ink-500 mt-1 space-y-0.5">
                {p.installments.map(x => <li key={x.n}><span className="num">{x.n}. {x.due.split('-').reverse().join('.')}</span> — {fmtMoney(x.amount_agorot / 100, p.currency)}</li>)}
              </ol>
              {(p.amount_check?.length ?? 0) > 0 && (
                <label className="mt-2 flex items-start gap-2 text-xs rounded-lg bg-red-50 text-red-900 px-2 py-1.5" data-testid="plan-confirm-amount">
                  <input type="checkbox" className="h-5 w-5 mt-0.5 accent-[#10B981]" checked={!!planConfirm[p.id]}
                    onChange={e => setPlanConfirm(s => ({ ...s, [p.id]: e.target.checked }))} />
                  <span><b>הסכום נכון — בדקתי.</b> {p.amount_check!.map(o => `חשבונית ${o.number || '(ללא מספר)'}: ${fmtMoney(o.amount_agorot / 100, o.currency)} (בדרך כלל ${fmtMoney(o.usual_agorot / 100, o.currency)})`).join(' · ')}. אולי הנקודה העשרונית במקום הלא נכון?</span>
                </label>
              )}
              {p.owner_hold && (
                <div className="mt-2 text-xs rounded-lg bg-red-50 text-red-900 px-2 py-1.5" data-testid="plan-owner-hold">
                  ⛔ הלקוח מסומן ({p.owner_hold}) — לא שולחים הצעת הסדר. «חידוש» בכרטיס הלקוח רק אם הסימון שגוי.
                </div>
              )}
              <Button size="sm" variant={armed === `p${p.id}` ? 'dark' : 'primary'} className="mt-2"
                disabled={!!p.owner_hold || ((p.amount_check?.length ?? 0) > 0 && !planConfirm[p.id])}
                onClick={() => act(`p${p.id}`, () => api.approvePlan(p.id, planConfirm[p.id] ?? false), res => planApproveToast(res as PlanApproveResult), { want: 'approved', msg: ALREADY_PLAN })}>
                {armed === `p${p.id}` ? 'לחצו שוב לאישור' : '✓ אישור ההצעה'}
              </Button>
            </li>
          );
        })}
      </ul>
      {/* הפעלה 174: מכאן לטבלת החשבוניות מסוננת למושהים (סכום, איחור, הערה) */}
      {paused.length > 0 && <a href="#/invoices?f=paused" data-testid="paused-table"
        className="mt-3 inline-flex items-center min-h-11 text-sm font-bold text-ink-700 underline">החשבוניות של הלקוחות המושהים בטבלה ←</a>}
    </Card>
  );
}
