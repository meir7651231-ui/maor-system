/**
 * חייגן-מונחה (assisted dialer) — קמפיין-שיחות downstream על הטלפונים הקיימים:
 * המערכת מציגה תומך-אחר-תומך, לוחצים 📞 (הטלפון מחייג דרך tel:), מסמנים תוצאה
 * (תרם / לא-ענה / סירב / חזרה / טופל / דלג) — והמערכת מתקדמת, מחזירה-לתור את
 * מי-שלא-ענה, וקובעת "לדבר שוב" ל-callback. מנוע: lib/dialer; נהג: telephony/driver
 * (כרגע ידני; קופסת-GSM עתידית = החלפת-נהג). כל התוויות דרך termOf.
 *
 * שדרוג 20.8 ("תתקן הכל"): 💰 תרם/ה פותח את מודאל-התרומה (קבלה רציפה!) ·
 * מקלדת 1–6 · שם-לחיץ ⇒ כרטיס-מלא · הקשר הו"ק/הערות · וואטסאפ-מתובנת ·
 * חזרה+תזכורת-בלוח · ⬇ סיכום-CSV · ↩ ביטול-אחרון.
 *
 * סבב ב׳ (20.8): 🕯 שמות-לטיפול תוך-שיחה (ayinAddName) + קידום-שלב (ayinAdvance) ·
 * ✎ עריכת-פרטים (SupporterForm בהחלפה) · 💳 קישור-תשלום + שליחה-בוואטסאפ (wa.paylink).
 */
import { useEffect, useState } from 'react';
import { useApp } from '../../store/useApp';
import { featureOn, termOf, integrationOn, integrationSetting } from '../../lib/config';
import { callStats, campaignCsvRows, currentId, progress } from '../../lib/dialer';
import { contactWindow } from '../supporters/quietHours';
import { renderTemplate } from '../../lib/templates';
import { activeDriver } from '../../lib/telephony/driver';
import { downloadCsv, type Cell } from '../../lib/csvx';
import { orgPayLabels, orgPayWho, orgSolaPayUrl, payLink, supporterPayPerson } from '../../lib/payLink';
import type { DialOutcome } from '../../types/domain';
import { Modal, Btn, Empty } from '../ui';
import { WaBtn } from '../WaBtn';
import { CallBtn } from '../CallBtn';
import { HebDateInput } from '../HebDateInput';
import { supIls, supLast, supCount, fmtDate, hokRecordedThisMonth, isoToday } from '../supporters/lib';
import { ayinAdvanceLabel, ayinAllRows, featLabel, itemLabel, stageLabel, unitLabel } from '../../lib/ayin';
import { DonationModal } from '../supporters/DonationModal';
import { SupporterForm } from '../supporters/SupporterForm';

export function DialerModal({ onClose }: { onClose: () => void }) {
  const config = useApp((s) => s.config);
  const dialer = useApp((s) => s.db.ui.dialer);
  const supporters = useApp((s) => s.db.supporters);
  const outcome = useApp((s) => s.dialerOutcome);
  const undo = useApp((s) => s.dialerUndo);
  const stop = useApp((s) => s.dialerStop);
  const openSupporterCard = useApp((s) => s.openSupporterCard);
  const toast = useApp((s) => s.toast);
  // סבב ב׳: מעקב-טיפול תוך-שיחה — הוספת-שם וקידום-שלב (אותן פעולות כמו בכרטיס)
  const ayinAddName = useApp((s) => s.ayinAddName);
  const ayinAdvance = useApp((s) => s.ayinAdvance);
  // סבב ג׳ (בקשת-בעלים): מונה עריך + הערת-טקסט חופשית פר-שם — אותו חיווט כמו AyinCard
  const ayinSetNameEyes = useApp((s) => s.ayinSetNameEyes);
  const ayinSetNameNote = useApp((s) => s.ayinSetNameNote);

  const [note, setNote] = useState('');
  const [cbOpen, setCbOpen] = useState(false);
  const [cbDate, setCbDate] = useState('');
  const [cbRemind, setCbRemind] = useState(false);
  const [armEnd, setArmEnd] = useState(false); // מגן דו-שלבי לסיום (בלי confirm ילידי)
  // 💰 תרם/ה ⇒ מודאל-התרומה; שומרים כמה תרומות היו — סגירה עם תרומה-חדשה = נרשם
  const [donFor, setDonFor] = useState<{ id: string; had: number } | null>(null);
  // ✎ עריכת-פרטים תוך-שיחה — SupporterForm מחליף את החייגן (כמו מודאל-התרומה)
  const [editOpen, setEditOpen] = useState(false);
  // 🕯 פאנל שמות-לטיפול — מתקפל; קלט שם+כמות+הערה (כמו בכרטיס)
  const [namesOpen, setNamesOpen] = useState(false);
  const [nameVal, setNameVal] = useState('');
  const [eyesVal, setEyesVal] = useState('');
  const [nameNoteVal, setNameNoteVal] = useState('');

  const supWord = termOf(config, 'entity.supporter', 'תומך/ת');
  const waOn = integrationOn(config, 'whatsapp');
  const drv = activeDriver();

  const prog = dialer ? progress(dialer) : null;
  const id = dialer ? currentId(dialer) : null;
  const sp = id ? supporters.find((s) => s.id === id) : null;
  // 🔑 (24.12.2026): טיוטת שם/כמות/הערה שייכת לאדם שעל הקו — מתאפסת כשהתור מתקדם, אחרת הייתה נרשמת על הבא
  const [draftFor, setDraftFor] = useState<string | null>(id);
  if (draftFor !== id) {
    setDraftFor(id);
    setNameVal('');
    setEyesVal('');
    setNameNoteVal('');
    setNote('');
  }
  // אזהרת "שעה לא-נוחה" לפי קידומת-הטלפון (תורם בחו״ל = אזור-זמן אחר).
  const _now = new Date();
  const win = sp?.phone ? contactWindow(sp.phone, _now.getHours(), -_now.getTimezoneOffset() / 60) : null;

  const act = (o: DialOutcome, cbIso?: string, alsoReminder?: boolean) => {
    outcome(o, note, cbIso, alsoReminder);
    setNote('');
    setCbOpen(false);
    setCbDate('');
    setCbRemind(false);
  };

  /** 💰 תרם/ה — קודם רושמים את התרומה עצמה (קבלה רציפה), ורק אז מסווגים. */
  const startDonation = () => {
    if (!sp) return;
    setDonFor({ id: sp.id, had: sp.donations.length });
  };
  const closeDonation = () => {
    const cur = donFor;
    setDonFor(null);
    if (!cur) return;
    // התרומה נשמרה בפועל (המונה עלה) ⇒ מסווגים "תרם/ה" ומתקדמים; ביטול ⇒ נשארים
    const fresh = useApp.getState().db.supporters.find((s) => s.id === cur.id);
    if (fresh && fresh.donations.length > cur.had) act('donated');
  };

  // ⌨️ קיצורי-מקלדת 1–6 (20.8) — קמפיין של עשרות שיחות בלי עכבר; לא בזמן הקלדה
  useEffect(() => {
    if (!sp || cbOpen || donFor || editOpen) return;
    const onKey = (e: globalThis.KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && ['INPUT', 'TEXTAREA', 'SELECT'].includes(t.tagName)) return;
      const k = e.key;
      if (k === '1') startDonation();
      else if (k === '2') act('noanswer');
      else if (k === '3') act('refused');
      else if (k === '4') setCbOpen(true);
      else if (k === '5') act('done');
      else if (k === '6') act('skip');
      else return;
      e.preventDefault();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sp?.id, cbOpen, !!donFor, editOpen, note]);

  if (!dialer || !prog) {
    return (
      <Modal title="📞 חייגן" onClose={onClose}>
        <Empty>אין קמפיין פעיל — התחילו חייגן מרשימת ה{termOf(config, 'nav.supporters', 'תורמים')}.</Empty>
      </Modal>
    );
  }

  // 💰 בזמן רישום-התרומה — מודאל-התרומה מחליף את החייגן (לא מקנן: שני מודאלים
  // מקוננים היו נאבקים על Escape/מלכודת-Tab); בסגירה חוזרים לחייגן ומסווגים.
  if (donFor) {
    const spDon = supporters.find((s) => s.id === donFor.id);
    if (spDon) return <DonationModal supporter={spDon} onClose={closeDonation} />;
  }
  // ✎ עריכת-פרטים תוך-שיחה — אותה החלפה; בסגירה חוזרים לחייגן (הפרטים כבר מעודכנים)
  if (editOpen && sp) {
    return <SupporterForm supporter={sp} onClose={() => setEditOpen(false)} />;
  }

  const pct = prog.total ? Math.round((prog.finalized / prog.total) * 100) : 0;
  const orgName = config.orgName || 'העמותה';
  const exportCsv = () => {
    const nameOf = (sid: string) => supporters.find((s) => s.id === sid)?.name ?? sid;
    downloadCsv('dialer-' + isoToday() + '.csv', campaignCsvRows(dialer, nameOf) as Cell[][]);
  };

  // סבב ב׳: מעקב-טיפול + קישור-תשלום — מגודרים בדיוק כמו במסכי-התורמים
  const ayinOn = featureOn(config, 'supporters.ayin');
  // גידור-דגלים (FLAGMAX) — חסר-דגל = פעיל; false מסתיר.
  // 🐛 כפתורי-ה-CSV הוצגו גם כש-core.export כבוי (downloadCsv no-op שקט) — עכשיו מוסתרים.
  const exportOn = featureOn(config, 'supporters.dialer.export') && featureOn(config, 'core.export');
  const namesExportOn = featureOn(config, 'supporters.dialer.namesexport');
  const editOn = featureOn(config, 'supporters.dialer.edit');
  const resetOn = featureOn(config, 'supporters.dialer.reset');

  // ⬇ ייצוא-שמות ממוקד-קמפיין (בקשת-בעלים 20.8): רק השמות-לטיפול של משתתפי
  // הקמפיין הזה (תור+יומן) — אותו פורמט בדיוק כדוח-המנהל המלא (ayinAllRows).
  const campaignParticipants = () => {
    const ids = new Set<string>([...dialer.queue, ...dialer.log.map((e) => e.id)]);
    return supporters.filter((s) => ids.has(s.id) && (s.ayin?.names.length ?? 0) > 0);
  };
  const campaignNamesCount = ayinOn
    ? campaignParticipants().reduce((a, s) => a + (s.ayin?.names.length ?? 0), 0)
    : 0;
  const exportNamesCsv = () => {
    downloadCsv('dialer-names-' + isoToday() + '.csv', ayinAllRows(config, campaignParticipants()));
  };
  const donateHref = sp && integrationOn(config, 'payments')
    ? payLink(integrationSetting(config, 'payments', 'payUrl'), 0, orgPayWho(config.slug, supporterPayPerson(sp)))
    : null;
  // 💳 סולה (23.8) — עמוד-התשלום השני לצד נדרים; אותו מגן-כפילות (onClickCapture)
  const solaDonateHref = sp && integrationOn(config, 'payments')
    ? payLink(orgSolaPayUrl(integrationSetting(config, 'payments', 'solaPayUrl'), config.slug), 0, orgPayWho(config.slug, supporterPayPerson(sp)))
    : null;
  // 3.11.2026: במאור — הכפתורים אומרים את המטבע (נדרים ₪ · סולה $)
  const payLbl = orgPayLabels(config.slug);
  const addCareName = () => {
    if (!sp || !nameVal.trim()) return;
    const nm = nameVal.trim();
    const raw = eyesVal.trim();
    const n = Math.max(0, Math.round(Number(raw)));
    ayinAddName(sp.id, nm, raw !== '' && Number.isFinite(n) ? n : '');
    // הערת-טקסט חופשית לשם החדש (בקשת-בעלים) — נכתבת אחרי ההוספה; כשההוספה
    // נדחתה (שם כפול/ריק — ה-store כבר הציג טוסט) השם לא נמצא ולא נכתב כלום.
    const noteTxt = nameNoteVal.trim();
    if (noteTxt) {
      const fresh = useApp.getState().db.supporters.find((s) => s.id === sp.id);
      const added = fresh?.ayin?.names.find((x) => x.name === nm);
      if (added && !added.note) ayinSetNameNote(sp.id, added.id, noteTxt);
    }
    setNameVal('');
    setEyesVal('');
    setNameNoteVal('');
  };

  return (
    <Modal title={'📞 חייגן ' + termOf(config, 'nav.supporters', 'תורמים')} onClose={onClose}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12, minWidth: 'min(400px, 82vw)' }}>
        {/* התקדמות */}
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12.5, color: 'var(--ink-faint)', marginBottom: 4 }}>
            <span>{prog.finalized} / {prog.total} טופלו</span>
            <span>נותרו {prog.remaining}</span>
          </div>
          <div style={{ height: 7, borderRadius: 99, background: 'var(--line)', overflow: 'hidden' }}>
            <div style={{ width: pct + '%', height: '100%', background: 'var(--accent)', transition: 'width .2s' }} />
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', fontSize: 11.5, marginTop: 6, color: 'var(--ink-soft)' }}>
            <span title="תרמו">💰 {prog.counts.donated}</span>
            <span title="לא ענו (אנשים)">📵 {prog.counts.noanswer}</span>
            <span title="סירבו">🚫 {prog.counts.refused}</span>
            <span title="לחזרה">🔁 {prog.counts.callback}</span>
          </div>
        </div>

        {!sp ? (
          /* סיום הקמפיין */
          <div style={{ textAlign: 'center', padding: '18px 8px' }}>
            <div style={{ fontSize: 34 }} aria-hidden>🎉</div>
            <div style={{ fontSize: 16, fontWeight: 800, marginTop: 6 }}>הקמפיין הושלם</div>
            <div style={{ fontSize: 13, color: 'var(--ink-soft)', marginTop: 4 }}>
              {prog.total} {supWord} · 💰 {prog.counts.donated} תרמו · 🔁 {prog.counts.callback} לחזרה
            </div>
            <div style={{ marginTop: 14, display: 'flex', gap: 8, justifyContent: 'center', flexWrap: 'wrap' }}>
              {exportOn && dialer.log.length > 0 && (
                <Btn onClick={exportCsv} title="הורדת יומן-השיחות המלא כ-CSV — לפני שהקמפיין נמחק">
                  ⬇ סיכום CSV
                </Btn>
              )}
              {namesExportOn && campaignNamesCount > 0 && (
                <Btn onClick={exportNamesCsv} title={'רק ה' + itemLabel(config) + ' של משתתפי הקמפיין הזה — אותו פורמט כדוח-המנהל'}>
                  ⬇ 🕯 {itemLabel(config)} ({campaignNamesCount})
                </Btn>
              )}
              <Btn kind="primary" onClick={() => { stop(); onClose(); }}>סגירה</Btn>
            </div>
          </div>
        ) : (
          <>
            {/* כרטיס המתקשר הנוכחי */}
            <div style={{ border: '1px solid var(--accent)', borderRadius: 12, padding: 14, background: 'var(--accent-soft, var(--panel))', display: 'flex', flexDirection: 'column', gap: 8 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  {/* שם-לחיץ (20.8) — פתיחת הכרטיס-המלא; הקמפיין נשמר וממשיכים אחר-כך */}
                  <button
                    type="button"
                    onClick={() => { openSupporterCard(sp.id); onClose(); }}
                    title={'לכרטיס המלא של ' + sp.name + ' (הקמפיין נשמר — "המשך חייגן" מחזיר)'}
                    style={{ fontSize: 19, fontWeight: 800, lineHeight: 1.15, padding: 0, textAlign: 'start', cursor: 'pointer', textDecoration: 'underline', textDecorationColor: 'var(--line)', textUnderlineOffset: 3 }}
                  >
                    {sp.name}
                  </button>
                  <div style={{ fontSize: 12.5, color: 'var(--ink-faint)', marginTop: 2 }}>
                    {[sp.cat, sp.forWho].filter(Boolean).join(' · ')}
                    {sp.phone && <span dir="ltr"> · {sp.phone}</span>}
                  </div>
                </div>
                {drv.callHref(sp.phone) && <CallBtn phone={sp.phone} title={'חיוג אל ' + sp.name} />}
                {waOn && sp.phone && (
                  <WaBtn
                    phone={sp.phone}
                    text={renderTemplate(config, 'wa.dialer', { name: sp.name, org: orgName })}
                    title={'וואטסאפ ל' + sp.name + ' (נוסח מוכן — נפתח לעריכה לפני שליחה)'}
                  />
                )}
              </div>

              {/* אזהרת שעה-לא-נוחה (לפי קידומת) — מעודדת "דילוג" */}
              {win?.quiet && (
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', background: 'var(--warn-bg, #fdf0e1)', border: '1px solid var(--warn, #b45309)', borderRadius: 9, padding: '7px 10px', fontSize: 12.5, color: 'var(--warn, #b45309)', fontWeight: 700 }}>
                  🌙 שעה לא-נוחה להתקשרות{win.region ? ' · ' + win.region : ''} (‏{String(win.localHour).padStart(2, '0')}:00 שם) — מומלץ לדלג
                  <button type="button" onClick={() => act('skip')} title="דילוג — התורם חוזר לסוף-התור"
                    style={{ marginInlineStart: 'auto', padding: '4px 11px', borderRadius: 8, border: '1px solid var(--warn, #b45309)', background: 'var(--panel, #fff)', color: 'var(--warn, #b45309)', fontWeight: 800, cursor: 'pointer', fontSize: 12.5 }}>
                    ⏭ דלג עכשיו
                  </button>
                </div>
              )}
              {/* הקשר-תרומות מהיר */}
              <div style={{ fontSize: 12.5, color: 'var(--ink-soft)', borderTop: '1px solid var(--line-soft, var(--line))', paddingTop: 8, display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                <span>סה"כ: <b style={{ direction: 'ltr', display: 'inline-block' }}>₪{Math.round(supIls(sp)).toLocaleString('en-US')}</b></span>
                <span>{supCount(sp)} {termOf(config, 'entity.donations', 'תרומות')}</span>
                {supLast(sp) && <span>אחרונה: {fmtDate(supLast(sp))}</span>}
                {sp.ayin && <span>· {stageLabel(config, sp.ayin.stage)}</span>}
              </div>
              {/* 📞 מונה-שיחות עמיד (23.8, "שיראה כמה התקשרו אליו") — כל הקמפיינים,
                  שורד את מחיקת-הקמפיין; דלג לא נספר (לא חויג בפועל) */}
              {(() => {
                const cst = callStats(sp.calls);
                return (
                  <div style={{ fontSize: 12, color: cst.total ? 'var(--ink-soft)' : 'var(--ink-faint)' }}
                    title={cst.total ? 'שיחות שנרשמו מהחייגן בכל הקמפיינים' + (cst.noanswer ? ' — מתוכן ' + cst.noanswer + ' ללא-מענה' : '') : 'טרם נרשמה שיחה מהחייגן לתורם זה'}>
                    {cst.total === 0 && <>📞 שיחה ראשונה — טרם התקשרו</>}
                    {cst.total === 1 && <>📞 התקשרו פעם אחת · {fmtDate(cst.last)}</>}
                    {cst.total > 1 && <>📞 התקשרו {cst.total} פעמים · אחרונה {fmtDate(cst.last)}{cst.noanswer > 0 && <> · 📵 {cst.noanswer} ללא-מענה</>}</>}
                  </div>
                );
              })()}
              {/* הקשר הו"ק (20.8) — בדיוק מה שטלפנית צריכה לפני שהיא מדברת */}
              {sp.hok?.active && (
                <div style={{ fontSize: 12 }}>
                  🔁 הו"ק {sp.hok.cur === '$' ? '$' : '₪'}{sp.hok.amount}/חודש —{' '}
                  {hokRecordedThisMonth(sp, isoToday())
                    ? <span style={{ color: 'var(--green)' }}>נרשמה החודש ✓</span>
                    : <b style={{ color: 'var(--accent-deep, #a05008)' }}>טרם נרשמה החודש</b>}
                </div>
              )}
              {sp.ayin?.nextTalk && (
                <div style={{ fontSize: 12, color: 'var(--accent-deep, #a05008)' }}>🔁 לדבר שוב: {fmtDate(sp.ayin.nextTalk)}</div>
              )}
              {/* 📝 על מה לדבר (20.8) — תזכורת-האג'נדה של קשר-הבא, בדיוק לפני החיוג */}
              {(sp.nextNote || '').trim() && (
                <div style={{ fontSize: 12, color: 'var(--accent-deep, #a05008)' }}>📝 לדבר על: {sp.nextNote}</div>
              )}
              {/* הערות-הכרטיס (20.8) — כולל רישומי-שיחות קודמים */}
              {(sp.notes || '').trim() && (
                <div style={{ fontSize: 12, color: 'var(--ink-soft)', whiteSpace: 'pre-line', maxHeight: 72, overflowY: 'auto', borderTop: '1px dashed var(--line-soft, var(--line))', paddingTop: 6 }}>
                  {sp.notes.length > 300 ? '…' + sp.notes.slice(-300) : sp.notes}
                </div>
              )}

              {/* סבב ב׳ (20.8): פעולות תוך-שיחה — שמות-לטיפול · עריכה · קישור-תשלום */}
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center', borderTop: '1px solid var(--line-soft, var(--line))', paddingTop: 8 }}>
                {ayinOn && (
                  <Btn sm onClick={() => setNamesOpen((v) => !v)} title={featLabel(config) + ' — רישום ' + itemLabel(config) + ' וקידום-שלב תוך-שיחה'}>
                    🕯 {itemLabel(config)} ({sp.ayin?.names.length ?? 0}) {namesOpen ? '▴' : '▾'}
                  </Btn>
                )}
                {editOn && (
                  <Btn sm onClick={() => setEditOpen(true)} title={'עריכת פרטי ' + sp.name + ' — טלפון/כתובת/יעד-קשר בלי לעזוב את הקמפיין'}>
                    ✎ עריכת פרטים
                  </Btn>
                )}
                {/* 💳 מסלול-הסליקה: התורם משלם בעצמו אונליין — התשלום נקלט אוטומטית
                    מהסליקה (תשלומים-נכנסים, דדופ-txn). מגן-כפילות (20.8): שימוש בקישור
                    ממלא הערת-שיחה ומזהיר לא לרשום גם "תרם/ה" ידנית — אחרת ירשם פעמיים. */}
                {(donateHref || solaDonateHref) && (
                  <span
                    style={{ display: 'inline-flex', gap: 6, alignItems: 'center' }}
                    onClickCapture={() => {
                      if (!note.trim()) setNote('נשלח קישור-תשלום');
                      toast('💳 הקישור נשלח — לא לרשום "תרם/ה" ידנית; התשלום ייקלט מהסליקה אוטומטית');
                    }}
                  >
                    {donateHref && (
                      <a
                        href={donateHref}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="chip"
                        title="התורם משלם בעצמו בעמוד-הסליקה — התשלום ייקלט אוטומטית (לא לרשום גם ידנית)"
                      >
                        {payLbl?.ned ?? '💳 עמוד-תרומה'}
                      </a>
                    )}
                    {solaDonateHref && (
                      <a
                        href={solaDonateHref}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="chip"
                        title="עמוד-התשלום בסולה — התשלום ייקלט אוטומטית (לא לרשום גם ידנית)"
                      >
                        {payLbl?.sola ?? '💳 סולה'}
                      </a>
                    )}
                    {donateHref && waOn && sp.phone && (
                      <WaBtn
                        phone={sp.phone}
                        text={renderTemplate(config, 'wa.paylink', { name: sp.name, org: orgName, link: donateHref })}
                        title={'שליחת קישור-התשלום בוואטסאפ ל' + sp.name + ' — התשלום ייקלט מהסליקה אוטומטית'}
                      />
                    )}
                    {!donateHref && solaDonateHref && waOn && sp.phone && (
                      <WaBtn
                        phone={sp.phone}
                        text={renderTemplate(config, 'wa.paylink', { name: sp.name, org: orgName, link: solaDonateHref })}
                        title={'שליחת קישור-סולה בוואטסאפ ל' + sp.name}
                      />
                    )}
                  </span>
                )}
              </div>

              {/* הסבר שני-המסלולים — מוצג רק כשיש קישור-תשלום (אחרת אין מה לבלבל) */}
              {donateHref && (
                <div style={{ fontSize: 11, color: 'var(--ink-faint)', lineHeight: 1.5 }}>
                  💰 <b>תרם/ה</b> = הכסף התקבל אצלכם עכשיו (מזומן/העברה/אשראי) — רישום + קבלה מיד ·{' '}
                  💳 <b>עמוד-תרומה</b> = התורם משלם אונליין בעצמו — נקלט מהסליקה אוטומטית, בלי רישום ידני
                </div>
              )}

              {/* 🕯 פאנל שמות-לטיפול — רישום תוך-שיחה + קידום-שלב; שורה קיימת = מונה
                  עריך + הערת-טקסט חופשית (בקשת-בעלים 19.8) — אותו חיווט כמו AyinCard */}
              {ayinOn && namesOpen && (
                <div style={{ border: '1px dashed var(--line)', borderRadius: 10, padding: 10, display: 'flex', flexDirection: 'column', gap: 6 }}>
                  {(sp.ayin?.names ?? []).map((n) => (
                    <div key={n.id} style={{ display: 'flex', gap: 6, fontSize: 12.5, alignItems: 'center' }}>
                      <span style={{ fontWeight: 600, minWidth: 0, flexShrink: 0 }}>{n.name}</span>
                      <input
                        value={n.eyes === '' ? '' : String(n.eyes)}
                        onChange={(e) => {
                          const v = e.target.value.replace(/\D/g, '');
                          ayinSetNameEyes(sp.id, n.id, v === '' ? '' : +v);
                        }}
                        placeholder={unitLabel(config)}
                        dir="ltr"
                        style={{ width: 56, padding: '3px 6px', fontSize: 12 }}
                        title={unitLabel(config)}
                      />
                      <input
                        value={n.note || ''}
                        onChange={(e) => ayinSetNameNote(sp.id, n.id, e.target.value)}
                        placeholder="הערה"
                        style={{ flex: 1, minWidth: 60, padding: '3px 6px', fontSize: 12 }}
                        title="הערת-טקסט חופשית — נשמרת על השם בכרטיס"
                      />
                      {n.done && <span style={{ color: 'var(--green)', flexShrink: 0 }}>✓</span>}
                    </div>
                  ))}
                  {(sp.ayin?.names.length ?? 0) === 0 && (
                    <div style={{ fontSize: 12, color: 'var(--ink-faint)' }}>אין {itemLabel(config)} עדיין — הוסיפו תוך-כדי השיחה:</div>
                  )}
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                    <input
                      value={nameVal}
                      onChange={(e) => setNameVal(e.target.value)}
                      onKeyDown={(e) => { if (e.key === 'Enter') addCareName(); }}
                      placeholder={itemLabel(config) + '…'}
                      style={{ fontSize: 13, padding: '6px 9px', flex: 2, minWidth: 110 }}
                    />
                    <input
                      value={eyesVal}
                      onChange={(e) => setEyesVal(e.target.value)}
                      onKeyDown={(e) => { if (e.key === 'Enter') addCareName(); }}
                      placeholder={unitLabel(config)}
                      inputMode="numeric"
                      style={{ fontSize: 13, padding: '6px 9px', width: 64 }}
                    />
                    <input
                      value={nameNoteVal}
                      onChange={(e) => setNameNoteVal(e.target.value)}
                      onKeyDown={(e) => { if (e.key === 'Enter') addCareName(); }}
                      placeholder="הערה חופשית…"
                      style={{ fontSize: 13, padding: '6px 9px', flex: 1, minWidth: 90 }}
                      title="הערת-טקסט חופשית שתישמר על השם (כמו בכרטיס)"
                    />
                    <Btn sm kind="primary" disabled={!nameVal.trim()} onClick={addCareName}>➕</Btn>
                  </div>
                  {/* קידום-שלב — הכפתור-החכם של מעקב-הטיפול (אותה מכונת-מצבים כמו בכרטיס) */}
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center', fontSize: 12.5 }}>
                    <span style={{ color: 'var(--ink-faint)' }}>שלב: {stageLabel(config, sp.ayin?.stage ?? 'new')}</span>
                    {sp.ayin && ayinAdvanceLabel(config, sp.ayin) && (
                      <Btn sm onClick={() => ayinAdvance(sp.id)} title="קידום לשלב הבא במעקב-הטיפול">
                        {ayinAdvanceLabel(config, sp.ayin)}
                      </Btn>
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* הערת-שיחה — נשמרת גם בכרטיס-התומך (רישום-עמיד) */}
            <input
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="הערה מהשיחה (נשמרת גם בכרטיס)…"
              style={{ fontSize: 13, padding: '7px 10px' }}
            />

            {/* קביעת חזרה — בורר-תאריך + תזכורת-בלוח */}
            {cbOpen ? (
              <div style={{ border: '1px dashed var(--line)', borderRadius: 10, padding: 10, display: 'flex', flexDirection: 'column', gap: 8 }}>
                <div style={{ fontSize: 12.5, fontWeight: 700 }}>מתי לחזור?</div>
                <HebDateInput value={cbDate} onChange={setCbDate} />
                <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12.5, cursor: 'pointer' }}>
                  <input type="checkbox" checked={cbRemind} onChange={(e) => setCbRemind(e.target.checked)} />
                  גם תזכורת בלוח-השנה
                </label>
                <div style={{ display: 'flex', gap: 6 }}>
                  <Btn sm kind="primary" disabled={!cbDate} onClick={() => act('callback', cbDate, cbRemind)}>🔁 קבע חזרה</Btn>
                  <Btn sm onClick={() => setCbOpen(false)}>ביטול</Btn>
                </div>
              </div>
            ) : (
              /* כפתורי-סיווג — מקלדת 1–6 */
              <>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 6 }}>
                  <Btn kind="primary" onClick={startDonation} title="כסף שהתקבל אצלכם עכשיו (מזומן/העברה/אשראי) — רישום + קבלה ואז התקדמות. שילם דרך הקישור? לא לרשום — ייקלט מהסליקה. מקש 1">💰 תרם/ה</Btn>
                  <Btn onClick={() => act('noanswer')} title="חוזר לסוף-התור — מקש 2">📵 לא ענה</Btn>
                  <Btn onClick={() => act('refused')} title="מקש 3">🚫 סירב</Btn>
                  <Btn onClick={() => setCbOpen(true)} title="קביעת מועד-חזרה — מקש 4">🔁 חזרה</Btn>
                  <Btn onClick={() => act('done')} title="מקש 5">✓ טופל</Btn>
                  <Btn onClick={() => act('skip')} title="חוזר לסוף-התור — מקש 6">⏭ דלג</Btn>
                </div>
                <div style={{ fontSize: 11, color: 'var(--ink-faint)', textAlign: 'center' }}>
                  ⌨️ מקשים 1–6 מסווגים בלי עכבר
                </div>
              </>
            )}
          </>
        )}

        {/* סרגל-תחתון */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6, flexWrap: 'wrap', borderTop: '1px solid var(--line)', paddingTop: 10 }}>
          <span style={{ display: 'flex', gap: 6 }}>
            <Btn sm onClick={onClose}>מזעור</Btn>
            {dialer.log.length > 0 && (
              <>
                {resetOn && (
                  <Btn sm onClick={undo} title="ביטול הסיווג האחרון — המתקשר חוזר לחזית-התור">↩ ביטול אחרון</Btn>
                )}
                {exportOn && (
                  <Btn sm onClick={exportCsv} title="הורדת יומן-השיחות עד-כה כ-CSV">⬇ CSV</Btn>
                )}
              </>
            )}
            {namesExportOn && campaignNamesCount > 0 && (
              <Btn sm onClick={exportNamesCsv} title={'ייצוא רק ה' + itemLabel(config) + ' של משתתפי הקמפיין (' + campaignNamesCount + ')'}>
                ⬇ 🕯
              </Btn>
            )}
          </span>
          {resetOn &&
            (armEnd ? (
              <span style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                <span style={{ fontSize: 12, color: 'var(--ink-faint)' }}>למחוק?</span>
                <Btn sm onClick={() => { stop(); onClose(); }}>כן, סיום</Btn>
                <Btn sm onClick={() => setArmEnd(false)}>ביטול</Btn>
              </span>
            ) : (
              <Btn sm onClick={() => setArmEnd(true)}>🗑 סיום קמפיין</Btn>
            ))}
        </div>
      </div>

    </Modal>
  );
}
