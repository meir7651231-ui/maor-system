import { confirmFullLabel, NEED_FULL_HINT, statedFromNeed } from '../lib/paidClaim.ts';
import { EmailStateNote } from '../components/EmailStateNote.tsx';
import { DueEstimatedBadge } from '../components/DueEstimatedBadge.tsx';
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useApp } from '../store.tsx';
import { daysOverdue, fmtDate, fmtMoney, fmtTotal } from '../lib/format.ts';
import { STEP_LABEL, nextStep } from '../lib/message.ts';
import { byAmountDesc, cutSentCell, hasOpenDrift, hasPausedCustomer, isOpen, sentChannels } from '../lib/stats.ts';
import type { Invoice, InvoiceStatus } from '../lib/domain.ts';
import { Button, Card, LateBadge, StatusBadge, inputCls, OwnerBadge } from '../components/ui.tsx';
import { DRIFT_LABEL, driftText } from '../api.ts';
import { MessagePreview } from '../components/MessagePreview.tsx';
import { hashParam } from '../router.ts';
import { failPrefix } from '../lib/failure.ts';
import { found } from '../lib/search.ts';
import { api } from '../api.ts';
import { invoicesSourceLine } from '../lib/settings.ts';
import { dataExportDoneText, dataExportFileName, dataExportToast, downloadJson, exportOwnerOnly, privacyRequestsWithheld, reviewBeforeHandover, withheldCountText, type ReviewItem } from '../lib/dataExport.ts';
import { showScrollHint } from '../lib/scrollHint.ts';
import { auditCustomerHref } from '../lib/auditLog.ts';

type Sort = 'late' | 'amount' | 'name';
type Filter = InvoiceStatus | 'all' | 'drift' | 'paused';
const FILTERS: [InvoiceStatus | 'all', string][] = [['all', 'הכול'], ['open', 'פתוחות'], ['reminded', 'נשלחה תזכורת'], ['promised', 'הבטיח'], ['disputed', 'במחלוקת']];

export function Invoices() {
  const { invoices, today, customerOf, markPaid, mode, pendingOf, mergedAnchorOf, showToast, showFail, me, business } = useApp();
  // מנהל 310: ייצוא בקשת עיון — מזהה הלקוח שההורדה שלו בדרך (מונע לחיצה כפולה)
  const [exporting, setExporting] = useState<number | null>(null);
  // מנהל 585 (RRRR): הודעות «לבדוק לפני מסירה» מהייצוא האחרון — נשארות על המסך עד סגירה ידנית
  const [review, setReview] = useState<{ name: string; items: ReviewItem[]; withheld: number } | null>(null);
  const exportData = async (cid: number, name: string) => {
    if (exporting !== null) return;
    setExporting(cid);
    try {
      const data = await api.customerData(cid);
      downloadJson(dataExportFileName(cid, today), data);
      // מנהל 585 (RRRR): `review_before_handover` (582) מוצג לבעל העסק לפני המסירה — לא רק בתוך הקובץ
      const review = reviewBeforeHandover(data);
      // מנהל 715: בקשות פרטיות שלא נמסרו בקובץ (`privacy_requests_withheld`, 714) — גם הן על המסך לפני המסירה
      const withheld = privacyRequestsWithheld(data);
      setReview(review.length || withheld ? { name, items: review, withheld } : null);
      showToast(withheld ? dataExportToast(name, review.length, withheld) : dataExportDoneText(name, review.length));
    }
    catch (e) { showFail(failPrefix('הייצוא לא בוצע', (e as Error).message)); }
    finally { setExporting(null); }
  };
  const live = mode === 'live';
  // מנהל 490: «שולם» בחי — חימוש בלחיצה הראשונה, ביצוע בשנייה (לא לפני 400ms — מגן דאבל-טאפ)
  const [armPaid, setArmPaid] = useState<string | null>(null);
  const [armedAt, setArmedAt] = useState(0);
  const [paying, setPaying] = useState<string | null>(null);
  // גבי עיצוב 26.12 (905 ג, backend 1b765589): השרת ענה 409 needsConfirm — הלקוח/ה נקב/ה יתרה ⇒ ההודעה מתחת לכפתור,
  // והחימוש הבא שואל «לסגור את כל החשבונית למרות היתרה?» ושולח confirm_full:true
  const [needFull, setNeedFull] = useState<{ id: string; msg: string } | null>(null);
  const armOrPay = async (id: string) => {
    if (paying) return;
    if (armPaid !== id) { setArmPaid(id); setArmedAt(Date.now()); return; }
    if (Date.now() - armedAt < 400) return;
    setPaying(id);
    const full = needFull?.id === id;
    // גבי עיצוב 27.12: שליחה ראשונה confirm_full:false; 409 ⇒ הכפתור נשאר חמוש עם «לאשר: #N שולם במלואו? (…)» ⇒ true
    let need: void | string = undefined;
    try { need = await markPaid(id, full); setNeedFull(typeof need === 'string' ? { id, msg: need } : null); }
    finally { setPaying(null); if (typeof need === 'string') { setArmPaid(id); setArmedAt(Date.now()); } else setArmPaid(null); }
  };
  const [q, setQ] = useState('');
  // הפעלה 164: «ועוד N» ממסך הסקירה מגיע עם #/invoices?f=drift ⇒ מסונן לתזכורות שהסכום שלהן השתנה (חי בלבד)
  // הפעלה 174: גם #/invoices?f=paused ⇒ מסונן ללקוחות מושהים
  const [f, setF] = useState<Filter>(() => { const h = live ? hashParam(location.hash, 'f') : null; return h === 'drift' || h === 'paused' ? h : 'all'; });
  const driftCount = live ? invoices.filter(hasOpenDrift).length : 0;
  // הפעלה 174: «מושהים (N)» — חשבוניות פתוחות של לקוחות שהתזכורות אליהם מושהות (חי בלבד; בדמו אין השהיה)
  const isPaused = (i: Invoice) => hasPausedCustomer(i, customerOf);
  const pausedCount = live ? invoices.filter(isPaused).length : 0;
  const chips: [Filter, string][] = [...FILTERS,
    ...(live && (driftCount > 0 || f === 'drift') ? [['drift', `הסכום השתנה (${driftCount})`] as [Filter, string]] : []),
    ...(live && (pausedCount > 0 || f === 'paused') ? [['paused', `מושהים (${pausedCount})`] as [Filter, string]] : [])];
  const [sort, setSort] = useState<Sort>('late');
  const [open, setOpen] = useState<Invoice | null>(null);
  const rows = useMemo(() => {
    const t = q.trim();
    return invoices.filter(isOpen)
      .filter(i => f === 'all' || (f === 'drift' ? hasOpenDrift(i) : f === 'paused' ? isPaused(i) : i.status === f))
      // הפעלה 171: אותם כללים כמו /ui (lib/search.ts) — גם טלפון, ספרות בלי מקפים, בלי ניקוד/רישיות
      .filter(i => { if (!t) return true; const c = customerOf(i.customerId); return found(t, c.name, i.number, c.phone); })
      .sort((a, b) => sort === 'amount' ? byAmountDesc(a, b) : sort === 'name'
        ? customerOf(a.customerId).name.localeCompare(customerOf(b.customerId).name, 'he')
        : daysOverdue(b.dueAt, today) - daysOverdue(a.dueAt, today));
  }, [invoices, q, f, sort, today, customerOf]);
  // מנהל 546 (מבקר 348ℹ️): ב-360px הטבלה רחבה מהמסך — רמז «עוד עמודות» + צל בקצה, עד שגוללים לסוף
  const scroller = useRef<HTMLDivElement>(null);
  const [hint, setHint] = useState(false);
  const checkHint = useCallback(() => {
    const el = scroller.current;
    if (el) setHint(showScrollHint(el.scrollWidth, el.clientWidth, el.scrollLeft));
  }, []);
  useEffect(() => {
    checkHint();
    const el = scroller.current;
    if (!el || typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(checkHint);
    ro.observe(el);
    if (el.firstElementChild) ro.observe(el.firstElementChild);
    return () => ro.disconnect();
  }, [checkHint, rows]);
  
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-3xl font-extrabold">חשבוניות שלא שולמו</h1>
        <p className="text-ink-500 mt-1"><span data-testid="inv-source">{invoicesSourceLine(live, business.sourceSystem, business.dataSource)}</span> · <b className="text-ink-900 num">{rows.length}</b> חשבוניות · <b className="text-ink-900">{fmtTotal(rows)}</b></p>
      </div>
      {/* הפעלה 185: במובייל (<640) החיפוש ברוחב מלא כמו המיון, והצ׳יפים 40px+ גובה (יעד-לחיצה) */}
      <div className="flex flex-wrap gap-3 items-center">
        <input className={`${inputCls} sm:max-w-xs`} type="search" placeholder="חיפוש לפי שם, מס׳ חשבונית או טלפון" value={q} onChange={e => setQ(e.target.value)} aria-label="חיפוש בחשבוניות" data-testid="inv-find" autoComplete="off" />
        <div className="flex flex-wrap gap-1.5">
          {chips.map(([k, l]) => (
            <button key={k} onClick={() => setF(k)} aria-pressed={f === k} {...(k === 'drift' || k === 'paused' ? { 'data-testid': `filter-${k}` } : {})}
              className={`inline-flex min-h-11 items-center rounded-full px-3.5 py-1.5 text-sm font-medium cursor-pointer ${f === k ? 'bg-ink-900 text-white' : 'bg-white border border-ink-200 hover:bg-ink-50'}`}>{l}</button>
          ))}
        </div>
        <select className={`${inputCls} w-auto ms-auto`} value={sort} onChange={e => setSort(e.target.value as Sort)} aria-label="מיון">
          <option value="late">מיון: הכי באיחור</option><option value="amount">מיון: סכום</option><option value="name">מיון: שם לקוח</option>
        </select>
      </div>

      {review && <div role="alert" data-testid="export-review" className="rounded-2xl bg-amber-50 ring-1 ring-inset ring-amber-200 p-4 text-sm text-amber-900">
        <div className="flex items-start gap-3">
          <div className="flex-1">
            <b>לפני שמוסרים את הקובץ של {review.name}:</b>
            {review.items.length > 0 && <>
              {' '}{review.items.length === 1 ? 'הודעה אחת' : `${review.items.length} הודעות`} לבדיקה ידנית.
              {review.items.some(r => !r.ownerNote && !r.pending) && <> הודעות שנשלחו מהכתובת שסומנה מאוחר יותר «מספר שגוי» — ייתכן שנכתבו ע״י אדם אחר.</>}
              {' '}פתחו את הקובץ, בדקו אותן (שדה <span className="num">review_before_handover</span>) ומחקו מה שאינו של הלקוח/ה.
              <ul className="mt-2 list-disc ps-5">{review.items.map(r => <li key={r.messageId}>הודעה <span className="num">#{r.messageId}</span>{r.createdAt && <> · <span className="num">{fmtDate(r.createdAt.slice(0, 10))}</span></>}{r.pending ? <b data-testid="export-review-pending"> · נמסרה לספק ולא התקבל אישור שיצאה — בדקו ביומן של ספק ה-SMS/המייל</b> : r.ownerNote ? <b data-testid="export-review-owner-note"> · הערה פנימית שלך — הוסתרה בקובץ; הוסיפו רק אם אין בה פרטים על אחרים</b> : r.hidden && <b data-testid="export-review-hidden"> · הוסתרה בקובץ — אם הלקוח/ה כתב/ה אותה, הוסיפו אותה</b>}</li>)}</ul>
            </>}
            {review.withheld > 0 && <p data-testid="export-review-withheld" className={review.items.length > 0 ? 'mt-2' : 'mt-1'}>
              <b>{withheldCountText(review.withheld)} בקובץ</b> (עיון / תיקון / מחיקה): {review.withheld === 1 ? 'היא הגיעה' : 'הן הגיעו'} מהכתובת
              שסומנה «מספר שגוי», כנראה מאדם אחר. אם הלקוח/ה שלח/ה {review.withheld === 1 ? 'אותה' : 'אותן'} בעצמו/ה — אמרו זאת כשמוסרים את הקובץ
              (המספר בשדה <span className="num">privacy_requests_withheld</span>; הבקשות עצמן במסך «תשובות לקוחות»).
            </p>}
          </div>
          <button type="button" data-testid="export-review-close" onClick={() => setReview(null)} aria-label="סגירת ההודעה" className="min-h-11 min-w-11 rounded-lg font-bold hover:bg-amber-100 cursor-pointer">✕</button>
        </div>
      </div>}

      <Card className="overflow-hidden relative">
        {hint && <p data-testid="inv-scroll-hint" className="px-3 pt-2 pb-1 text-xs font-medium text-ink-500">גוללים הצידה לעוד עמודות (סטטוס, תזכורות, פעולות) ←</p>}
        {hint && <div aria-hidden="true" data-testid="inv-scroll-edge" className="pointer-events-none absolute bottom-0 left-0 top-0 z-10 w-8 bg-linear-to-r from-ink-900/15 to-transparent" />}
        <div ref={scroller} onScroll={checkHint} className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-ink-50 text-ink-500 text-right">
              <tr>{['לקוח', 'חשבונית', 'סכום', 'מועד תשלום', 'איחור', 'סטטוס', 'תזכורות', ''].map(h => <th key={h} className="px-3 sm:px-4 py-3 font-bold whitespace-nowrap">{h}</th>)}</tr>
            </thead>
            <tbody className="divide-y divide-ink-200">
              {rows.map(i => {
                const c = customerOf(i.customerId), d = daysOverdue(i.dueAt, today);
                const last = i.reminders.at(-1);
                const anchor = live ? mergedAnchorOf(i.id) : undefined;
                return (
                  <Fragment key={i.id}>
                  <tr className="hover:bg-ink-50/60">
                    <td className="px-3 sm:px-4 py-3 min-w-30"><div className="font-bold">{c.name}</div>{i.note && (i.queued
                      ? <div className="text-xs font-medium text-amber-800" data-testid="inv-queued">{i.note}</div>
                      : <div className="text-xs text-ink-500">📝 {i.note}</div>)}
                      {live && c.backendId != null && exportOwnerOnly(me) && <div className="mt-1" data-testid="data-export-owner-only" title="ייצוא מידע (בקשת עיון) — בעל העסק בלבד">
                        <button type="button" disabled className="min-h-11 sm:min-h-9 text-start whitespace-normal sm:whitespace-nowrap rounded-lg px-2 py-1 text-xs font-medium text-ink-700 underline opacity-60 cursor-not-allowed">⬇ ייצוא מידע (בקשת עיון)</button>
                        <OwnerBadge testId="export-owner-badge" /></div>}
                      {live && c.backendId != null && !exportOwnerOnly(me) && <button type="button" data-testid="data-export" disabled={exporting !== null}
                        onClick={() => exportData(c.backendId!, c.name)}
                        title="לבקשת עיון של הלקוח: קובץ עם כל המידע ששמור עליו בגבי (חשבוניות, תזכורות, הודעות, הסדרים)"
                        className="mt-1 min-h-11 sm:min-h-9 text-start whitespace-normal sm:whitespace-nowrap rounded-lg px-2 py-1 text-xs font-medium text-ink-500 underline hover:text-ink-700 cursor-pointer disabled:opacity-50 disabled:cursor-wait">
                        {exporting === c.backendId ? 'מכין קובץ…' : '⬇ ייצוא מידע (בקשת עיון)'}</button>}
                      {live && c.backendId != null && <a href={auditCustomerHref(c.backendId)} data-testid="customer-audit-link"
                        title="מי עשה מה מול הלקוח הזה — אישורים, סימונים, הודעות (קריאה בלבד)"
                        className="mt-1 ms-1 inline-flex min-h-11 sm:min-h-9 items-center rounded-lg px-2 py-1 text-xs font-medium text-ink-500 underline hover:text-ink-700">📜 יומן פעולות</a>}
                      {live && i.status !== 'paid' && <EmailStateNote state={c.emailState} source={i.source} />}</td>
                    <td className="px-3 sm:px-4 py-3"><span className="num">{i.number}</span>{i.source === 'csv' && <span className="ms-1.5 rounded bg-amber-100 text-amber-800 text-[10px] font-bold px-1.5 py-0.5" title="יובאה מקובץ CSV — לא מתעדכנת לבד">CSV</span>}</td>
                    <td className="px-3 sm:px-4 py-3 font-bold whitespace-nowrap">{fmtMoney(i.amount, i.currency)}</td>
                    <td className="px-3 sm:px-4 py-3"><span className="num">{fmtDate(i.dueAt)}</span>{i.dueEstimated && <DueEstimatedBadge />}</td>
                    <td className="px-3 sm:px-4 py-3 whitespace-nowrap"><LateBadge days={d} /></td>
                    <td className="px-3 sm:px-4 py-3"><StatusBadge status={i.status} />
                      {live && i.amountDrift && <span data-testid="amount-drift-chip" className="mt-1.5 flex w-fit rounded-full bg-amber-50 ring-1 ring-inset ring-amber-200 px-2.5 py-0.5 text-xs font-bold text-amber-800 whitespace-nowrap">{DRIFT_LABEL}</span>}</td>
                    <td className="px-3 sm:px-4 py-3 text-xs text-ink-500 whitespace-nowrap">
                      {last && i.lastSent?.unknown ? <span data-testid="sent-cell" className="text-amber-700 font-bold" title={cutSentCell(i.lastSent).title}>{i.reminders.length} · {cutSentCell(i.lastSent).text}</span>
                        : last ? <span data-testid="sent-cell">{i.reminders.length}{last.at && <> · אחרונה {fmtDate(last.at)}</>} {sentChannels(i).map(c => c === 'sms' ? '📱' : '✉️').join('')}</span> : 'טרם נשלחה'}
                    </td>
                    <td className="px-3 sm:px-4 py-3">
                      <div className={`flex gap-1.5 justify-end${live && needFull?.id === i.id ? ' flex-wrap' : ''}`}>
                        {(live ? !!pendingOf(i.id) : (i.status === 'open' || i.status === 'reminded') && d > 0) &&
                          <Button size="sm" onClick={() => setOpen(i)} title={STEP_LABEL[nextStep(i)]}>תזכורת</Button>}
                        {anchor && <button type="button" data-testid="in-merged" onClick={() => setOpen(anchor)}
                          title={`החשבונית הזו נכללת בתזכורת אחת יחד עם חשבונית ${anchor.number}. לחיצה פותחת את התזכורת`}
                          className="rounded-full bg-ink-50 border border-ink-200 px-2.5 py-1 text-xs font-medium text-ink-500 hover:bg-ink-200/60 cursor-pointer whitespace-nowrap">בתזכורת מאוחדת</button>}
                        {/* מנהל 490 (מבקר 307🟡 M): «שולם» גם בחי — «שולם מחוץ למערכת» (העברה/ביט/מזומן) דרך mark-paid: סוגר
                            את החשבונית ומבטל תזכורות ⇒ בחי שתי לחיצות (הראשונה מחמשת, 400ms מגן דאבל-טאפ). במוק — כמו קודם. */}
                        {i.status !== 'paid' && <Button size="sm" variant={live && armPaid === i.id ? 'primary' : 'outline'} data-testid="mark-paid"
                          disabled={paying === i.id}
                          title={live ? 'שולם מחוץ למערכת (העברה בנקאית, ביט, מזומן). סוגר את החשבונית בגבי ומבטל את התזכורות שלה' : undefined}
                          onClick={() => live ? armOrPay(i.id) : markPaid(i.id)}>{paying === i.id ? 'מסמן…' : live && armPaid === i.id ? (needFull?.id === i.id ? confirmFullLabel(i.number, statedFromNeed(needFull.msg)) : 'לאשר: שולם?') : 'שולם'}</Button>}
                        {/* גבי עיצוב 26.12 (905 ג): השרת עצר (409) ⇒ האזהרה צמודה לכפתור, באותו תא — בשורה נפרדת היא נפלה מחוץ
                            למסך במובייל (הטבלה נגללת לרוחב ועמודת הפעולות גלויה) */}
                        {live && needFull?.id === i.id && <p data-testid="paid-needs-confirm" role="alert"
                          className="basis-full w-64 max-w-[70vw] whitespace-normal rounded-lg bg-amber-50 border border-amber-300 px-2.5 py-1.5 text-xs leading-snug text-amber-900">
                          ⚠️ {needFull.msg} <b>{NEED_FULL_HINT}</b></p>}
                      </div>
                    </td>
                  </tr>
                  {/* הפעלה 160: תזכורת מאושרת שהסכום שלה השתנה במקור. ההסבר בשורה משלו, מתחילת הטבלה: גלוי גם
                      במובייל (עמודת הסטטוס שם מחוץ למסך עד גלילה) ובמגע (אין ריחוף ל-title). */}
                  {live && i.amountDrift && <tr data-testid="amount-drift" className="bg-amber-50/60 border-t-0">
                    <td colSpan={8} className="px-3 sm:px-4 pb-3 pt-0 text-xs text-amber-900">
                      <p className="max-w-[min(42rem,calc(100vw-4rem))] leading-snug">⚠️ <b>חשבונית <span className="num">{i.number}</span>:</b> {driftText(i.amountDrift)}</p>
                      {/* הפעלה 163: פותח את הנוסח שאושר, לקריאה בלבד */}
                      {i.amountDrift.reminderId && <button type="button" data-testid="drift-open" onClick={() => setOpen(i)}
                        className="mt-1.5 min-h-11 sm:min-h-9 rounded-lg bg-white ring-1 ring-inset ring-amber-300 px-3 py-1 text-xs font-bold text-amber-900 hover:bg-amber-100 cursor-pointer">הנוסח שאושר</button>}
                    </td>
                  </tr>}
                  </Fragment>
                );
              })}
              {rows.length === 0 && <tr><td colSpan={8} className="text-center py-12 text-ink-500" data-testid="inv-empty">{q.trim()
                ? <>לא נמצאו חשבוניות עבור «{q.trim()}». <button type="button" onClick={() => setQ('')} className="font-bold underline cursor-pointer">ניקוי החיפוש</button></>
                : f === 'paused' ? 'אין כרגע לקוחות מושהים' : 'לא נמצאו חשבוניות'}</td></tr>}
            </tbody>
          </table>
        </div>
      </Card>
      {open && <MessagePreview invoice={open} onClose={() => setOpen(null)} />}
    </div>
  );
}
