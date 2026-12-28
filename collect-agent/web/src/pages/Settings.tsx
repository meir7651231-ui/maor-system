import { useEffect, useMemo, useRef, useState } from 'react';
import { useApp } from '../store.tsx';
import { hashParam } from '../router.ts';
import { api, type AmountCheck } from '../api.ts';
import { fmtMoney } from '../lib/format.ts';
import { dueGuessedNotice, noDueNotice } from '../lib/csvNoDue.ts';
import { numberAliasNotice } from '../lib/csvNumberAlias.ts';
import { RULES } from '../lib/domain.ts';
import { corruptSettingsText, senderState, senderGoliveBlocked, SENDER_GOLIVE_BLOCK, SENDER_STATE_TEXT, diffPatch, needsPromoAck, PROMO_ACK_FIELD, explainImportError, fieldLocked, settingsOwnerOnly, explainSettingsError, draftFor, formDiff, mergeServerForm, restoreDraft, settingsDraft, SOURCE_EXPLAIN, SOURCE_SYSTEMS, isFileOnlySource, FILE_ONLY_HEAD, CSV_CONFIRM_LINE, CONFIRM_OPEN_LINE, sourceLabel, sourceSwitchNotice, toForm, validate, saveBlockers, type DesignSettings, type PayProvider, type SettingsForm } from '../lib/settings.ts';
import { Button, Card, Field, inputCls, OwnerBadge } from '../components/ui.tsx';
import { businessExportFileName, downloadJson, exportOwnerOnly } from '../lib/dataExport.ts';
import { HolidayBanner } from '../components/HolidayBanner.tsx';
import { TeamCard } from '../components/TeamCard.tsx';
import { failPrefix } from '../lib/failure.ts';
import { type ContactCoverage } from '../lib/contactCoverage.ts';
import { CoverageBox } from '../components/CoverageBox.tsx';

/** מבקר 194: תווית ליד כותרת סעיף שנעול לעובד/ת */

const PAY: [PayProvider, string][] = [['greeninvoice', 'חשבונית ירוקה (morning)'], ['meshulam', 'משולם'], ['bit', 'ביט']];

/**
 * הגדרות עסק. חי: GET/PUT /settings (השרת שומר; dry-run — שום הודעה לא יוצאת). מוק: מסומן במפורש ולא נשמר.
 * כללי המוצר (3 תזכורות, 08–20, אישור לכל הודעה), הסולם והמחיר — קבועים, מוצגים לקריאה בלבד.
 */
export function Settings() {
  const { mode, business, setBusiness, showToast, reload, dataSeq, me, sendWindow, today, showFail } = useApp();
  // מנהל 429 (מבקר 259🟡): ייצוא כל נתוני העסק — TERMS §9 «30 יום לייצוא אחרי הסיום»
  const [exportingAll, setExportingAll] = useState(false);
  const exportAll = async () => {
    if (exportingAll) return;
    setExportingAll(true);
    try { downloadJson(businessExportFileName(today), await api.businessExport()); showToast('הקובץ ירד — כל נתוני העסק ויומן הביקורת המלא'); }
    catch (e) { showFail(`הייצוא לא בוצע: ${(e as Error).message}`); }
    finally { setExportingAll(false); }
  };
  // «לפרטים ועדכון» מבאנר לוח החגים בבית ⇒ #/settings?s=holidays ⇒ גוללים לסעיף (אחרי גלילת-הראוטר לראש)
  useEffect(() => {
    // b050cc8: באנר «העלו קובץ CSV עדכני» ⇒ #/settings?s=csv ⇒ גוללים לייבוא ה-CSV
    const target = { holidays: 'holidays', csv: 'csv-import' }[hashParam(location.hash, 's') ?? ''];
    if (!target) return;
    const t = setTimeout(() => document.getElementById(target)?.scrollIntoView({ block: 'center' }), 50);
    return () => clearTimeout(t);
  }, [sendWindow]);
  const live = mode === 'live';
  const mockForm: SettingsForm = useMemo(() => ({
    business_name: business.name, owner_name: business.ownerName, vat_id: business.vatId, reply_email: business.email,
    sender: business.smsSender, pay_provider: business.payProvider, pay_url: business.payPageUrl,
    source_system: business.sourceSystem ?? (business.dataSource === 'csv' ? 'csv' : 'greeninvoice'),
  }), [business]);
  const [server, setServer] = useState<DesignSettings | null>(null);
  const [orig, setOrig] = useState<SettingsForm>(mockForm);
  const [f, setF] = useState<SettingsForm>(mockForm);
  const [loadErr, setLoadErr] = useState<string | null>(null);
  const [saveErr, setSaveErr] = useState<string | null>(null);
  const [restored, setRestored] = useState(false);
  const [busy, setBusy] = useState(false);
  const [csvErr, setCsvErr] = useState<string | null>(null);
  // גבי עיצוב 20.12 (H10 · R4): כיסוי פרטי הקשר — נטען בחי, ומתרענן אחרי סנכרון/ייבוא (dataSeq). כשל ⇒ פשוט לא מוצג.
  const [cov, setCov] = useState<ContactCoverage | null>(null);
  const [csv, setCsv] = useState<{ imported: number; credits?: number; closed?: number; date_order?: string; no_due?: string[]; due_guessed?: string; number_aliases?: { file: string; existing: string }[]; contacts?: ContactCoverage | null; amount_check?: AmountCheck[]; rejected: { row: number; reason: string }[] } | null>(null);

  // הפעלה 143: בחי הטופס נטען מהשרת פעם אחת בכניסה למסך. קודם האפקט היה תלוי גם ב-mockForm, שמתחלף בכל
  // רענון ברקע (שם העסק מהשרת) ⇒ GET /settings נוסף שדרס את מה שהמשתמש כבר הקליד, ו«שמירה» נשארה כבויה.
  useEffect(() => { if (!live) { setOrig(mockForm); setF(mockForm); } }, [live, mockForm]);
  // הפעלה 144: אחרי ייבוא CSV או שינוי בשרת ממקום אחר הטופס לא התרענן עד כניסה מחדש למסך. עכשיו הוא נטען
  // שוב אחרי כל רענון מוצלח (dataSeq), במיזוג: שדה שהמשתמש ערך לא נדרס (mergeServerForm). reqSeq: תשובה
  // שיצאה לפני שמירה (או לפני בקשה חדשה יותר) לא נכתבת לטופס.
  const cur = useRef({ orig, f }); cur.current = { orig, f };
  const reqSeq = useRef(0);
  const actor = useRef<string | null>(null); actor.current = me?.actor ?? null;
  const loaded = useRef(false);
  useEffect(() => {
    if (!live) return;
    let on = true;
    const my = ++reqSeq.current;
    api.settings().then(s => {
      if (!on || my !== reqSeq.current) return;
      const m = mergeServerForm(cur.current.orig, cur.current.f, toForm(s));
      // הפעלה 145: כניסה מחדש אחרי סשן שפג באמצע עריכה ⇒ מחזירים את מה שהוקלד (עדיין לא שמור)
      // הפעלה 146: רק למי שהקליד אותה. נכנס משתמש אחר ⇒ הטיוטה נמחקת ולא מוצגת
      const mine = loaded.current ? null : draftFor(settingsDraft, actor.current);
      if (mine) { m.f = restoreDraft(m.f, mine); setRestored(true); }
      if (!loaded.current && !mine) settingsDraft.value = null;
      settingsDraft.keep = false;
      loaded.current = true; setServer(s); setOrig(m.orig); setF(m.f); setLoadErr(null);
      if (!Object.keys(diffPatch(m.orig, m.f)).length) setSaveErr(null);   // מה שהוקלד כבר בשרת ⇒ הודעת «לא ידוע אם נרשם» מיותרת
    }).catch(e => { if (on && !loaded.current) setLoadErr((e as Error).message); });   // כשל ברענון רקע ⇒ הפס בשלד
    return () => { on = false; };
  }, [live, dataSeq]);
  useEffect(() => {
    if (!live) { setCov(null); return; }
    let on = true;
    api.contactCoverage().then(c => { if (on) setCov(c); }).catch(() => { if (on) setCov(null); });
    return () => { on = false; };
  }, [live, dataSeq]);

  // הפעלה 145: השדות שנערכו נשמרים בזיכרון הלשונית בלבד, כדי לשרוד סשן שפג. מעבר מסך רגיל מוחק אותם.
  useEffect(() => { if (live && loaded.current) { settingsDraft.value = formDiff(orig, f); settingsDraft.owner = actor.current; } }, [live, orig, f, me]);
  useEffect(() => () => { if (!settingsDraft.keep) settingsDraft.value = null; }, []);

  // מבקר 194: עובד/ת רואה את שדות בעל העסק נעולים ומסומנים — לא מגלה את זה רק ב-403 בשמירה
  const ownerOnly = settingsOwnerOnly(me);
  const lk = (k: keyof SettingsForm) => fieldLocked(me, k);
  const errs = validate(f);
  // מנהל 565: אישור חד-פעמי לשם שסומן כפרסומי — שמירה אפשרית גם כשרק האישור סומן
  const [promoAck, setPromoAck] = useState(false);
  const askAck = live && needsPromoAck(server, saveErr);
  const formPatch = diffPatch(orig, f);
  const patch: Record<string, unknown> = askAck && promoAck ? { ...formPatch, [PROMO_ACK_FIELD]: true } : formPatch;
  const dirty = Object.keys(patch).length > 0;
  const blockers = saveBlockers({ busy, dirty, ownerOnly, errs });
  const set = <K extends keyof SettingsForm>(k: K, v: SettingsForm[K]) => { setF({ ...f, [k]: v }); setSaveErr(null); };
  const cadence = server?.cadence_days ?? business.cadenceDays;

  async function save() {
    setBusy(true); setSaveErr(null); setRestored(false);
    try {
      if (live) {
        reqSeq.current++;   // טעינה שכבר באוויר משקפת את המצב שלפני השמירה
        const sent = f;      // מנהל 577: מה שנשלח — עריכה שהוקלדה בזמן שהשמירה באוויר לא נדרסת בתשובה
        const s = await api.saveSettings(patch);
        reqSeq.current++;
        setPromoAck(false);
        const m = mergeServerForm(sent, cur.current.f, toForm(s));
        setServer(s); setOrig(m.orig); setF(m.f);
        await reload().catch(() => { /* נשמר; כשל ברענון ⇒ הפס «הנתונים לא עודכנו» */ }); // שם העסק בהודעות מתעדכן
        showToast('✓ נשמר בשרת');
      } else {
        setBusiness({ ...business, name: f.business_name, ownerName: f.owner_name, vatId: f.vat_id, email: f.reply_email, smsSender: f.sender, payProvider: f.pay_provider, payPageUrl: f.pay_url, sourceSystem: f.source_system, dataSource: f.source_system === 'csv' ? 'csv' : 'api' });
        setOrig(f);
        showToast('נשמר בלשונית הזו בלבד — לא בשרת (מוק)');
      }
    } catch (e) { setSaveErr(failPrefix('לא נשמר', explainSettingsError((e as Error).message))); }
    setBusy(false);
  }

  async function importCsv(file: File) {
    setCsv(null); setCsvErr(null);
    try { const r = await api.importCsv(file); setCsv(r); await reload().catch(() => { /* יובא; כשל ברענון ⇒ הפס */ }); showToast(`יובאו ${r.imported} חשבוניות`); }
    catch (e) { const m = explainImportError((e as { status?: number }).status, (e as Error).message); setCsvErr(m); showToast(m); }
  }

  const err = (k: keyof SettingsForm) => errs[k] ? `⚠️ ${errs[k]}` : undefined;
  return (
    <div className="space-y-6 max-w-3xl">
      <h1 className="text-3xl font-extrabold">הגדרות עסק</h1>
      {live ? (
        <div role="note" data-testid="settings-live" data-loaded={server ? '1' : '0'} className="rounded-2xl border border-brand/40 bg-brand-50 p-4 text-brand-700">
          <b>✓ מחובר לשרת.</b> שינויים נשמרים בשרת ומשפיעים על התזכורות הבאות (מצב בדיקה — שום הודעה לא יוצאת באמת).
        </div>
      ) : (
        <div role="note" data-testid="settings-mock" className="rounded-2xl border-2 border-dashed border-amber-400 bg-amber-50 p-4 text-amber-900">
          <b>🧪 מוק — ההגדרות לא נשמרות בשרת.</b> אין חיבור לשרת גבי. אפשר לנסות את המסך, אבל שינוי כאן לא משפיע על שום דבר ונמחק ברענון.
        </div>
      )}
      {ownerOnly && (
        <div role="note" data-testid="settings-owner-only" className="rounded-2xl border border-ink-200 bg-ink-50 p-4 text-sm">
          🔒 <b>בעל העסק בלבד:</b> פרטי העסק, מקור החשבוניות, שם השולח ב-SMS וקישור התשלום נעולים לעריכה בחשבון עובד.
          אם צריך לשנות אחד מהם — פנו לבעל העסק. ייבוא קובץ CSV וימי חג פתוחים גם לכם.
        </div>
      )}
      {live && <HolidayBanner where="settings" />}
      {loadErr && <p role="alert" className="text-critical-ink font-bold">לא הצלחנו לטעון את ההגדרות: {loadErr}</p>}
      {/* מנהל 609 (מבקר 395 · JJJJJ): corrupt_settings (606) — הגדרה שמורה פגומה אופסה; היה: לא הוצג באף מסך */}
      {live && corruptSettingsText(server?.corrupt_settings) && <div role="alert" data-testid="settings-corrupt"
        className="rounded-2xl bg-amber-50 ring-1 ring-inset ring-amber-200 text-amber-900 p-4 text-sm">
        <b>⚠️ {corruptSettingsText(server?.corrupt_settings)}</b> אם זה חוזר, פנו לתמיכה.</div>}

      <Card className="p-5 space-y-4">
        <h2 className="text-lg font-extrabold">פרטי העסק{ownerOnly && <OwnerBadge />}</h2>
        <div className="grid sm:grid-cols-2 gap-4">
          <Field label="שם העסק (פותח כל הודעה)" hint={err('business_name')}><input className={inputCls} disabled={lk('business_name')} value={f.business_name} onChange={e => set('business_name', e.target.value)} aria-invalid={!!errs.business_name} /></Field>
          <Field label="שם לחתימה" hint={err('owner_name')}><input className={inputCls} disabled={lk('owner_name')} value={f.owner_name} onChange={e => set('owner_name', e.target.value)} /></Field>
          <Field label="ע.מ. / ח.פ." hint={err('vat_id')}><input className={`${inputCls} num text-right`} inputMode="numeric" disabled={lk('vat_id')} value={f.vat_id} onChange={e => set('vat_id', e.target.value)} /></Field>
          <Field label="מייל לתשובות לקוחות" hint={err('reply_email')}><input className={`${inputCls} num text-right`} type="email" disabled={lk('reply_email')} value={f.reply_email} onChange={e => set('reply_email', e.target.value)} /></Field>
        </div>
        {askAck && !lk('business_name') && (
          <div role="alert" data-testid="promo-ack" className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm space-y-2">
            <p><b>שם העסק נראה כמו פרסומת.</b> {server?.business_name_promo?.explain?.replace(/\s*\(business_name_promo_ack\)/, '') ?? 'אם זה באמת השם של העסק — אשרו פעם אחת.'} עד האישור התזכורות ממתינות (לא נשלחות).</p>
            <label className="flex items-center gap-2 font-bold"><input type="checkbox" checked={promoAck} onChange={e => setPromoAck(e.target.checked)} data-testid="promo-ack-check" /> זה השם האמיתי של העסק — אני מאשר/ת אותו (נרשם)</label>
          </div>
        )}
      </Card>

      <Card className="p-5 space-y-4">
        <h2 className="text-lg font-extrabold">מאיפה מגיעות החשבוניות{ownerOnly && <OwnerBadge />}</h2>
        <p className="text-sm text-ink-500">גבי <b>רק קורא</b> חשבוניות פתוחות ממערכת החשבוניות שלכם. הוא לא יוצר, לא משנה ולא מבטל מסמכים.</p>
        <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="מערכת החשבוניות" data-testid="source-systems">
          {SOURCE_SYSTEMS.map(o => (
            <button key={o.key} role="radio" aria-checked={f.source_system === o.key} disabled={lk('source_system')} onClick={() => set('source_system', o.key)}
              data-testid={`source-${o.key}`} title={o.note}
              className={`min-h-11 rounded-full px-4 py-2 text-sm font-bold border cursor-pointer disabled:cursor-not-allowed disabled:opacity-60 ${f.source_system === o.key ? 'bg-ink-900 text-white border-ink-900' : 'bg-white border-ink-200'}`}>
              {o.label}
            </button>
          ))}
        </div>
        <div className="rounded-xl bg-ink-50 p-3 text-sm" data-testid="source-status">
          {f.source_system === 'csv' ? (
            <>📄 <b>קובץ CSV</b>: מייבאים קובץ חשבוניות פתוחות (למטה). {CSV_CONFIRM_LINE}</>
          ) : isFileOnlySource(f.source_system) ? (
            // גבי עיצוב 21.12: EZcount = ייבוא קובץ בלבד ⇒ מסלול CSV נקי, בלי סטטוס חיבור ובלי הבטחת מפתח עתידית
            <div data-testid="source-file-only">
              📄 <b>{sourceLabel(f.source_system)}</b>: {FILE_ONLY_HEAD}.
              {SOURCE_EXPLAIN[f.source_system] && <div className="mt-1" data-testid={`source-explain-${f.source_system}`}>{SOURCE_EXPLAIN[f.source_system]}</div>}
              <div className="mt-1">{CONFIRM_OPEN_LINE}</div>
            </div>
          ) : (
            <>
              🔌 <b>{sourceLabel(f.source_system)}</b>{f.source_system === 'greeninvoice' && ' (מומלץ)'}:{' '}
              {!live ? 'מוק'
                : f.source_system !== orig.source_system ? 'יתעדכן אחרי שמירה'
                : server?.source.api_connected ? <span className="text-brand-700 font-bold">מחובר (סביבת בדיקה)</span> : 'לא מחובר'}
              <div className="text-xs text-ink-500 mt-1">חיבור מפתח מהמסך <b>עדיין לא זמין</b>. בשלב הבטא המפתח לא נקלט כאן ולא נשמר (כל עסק יחבר מפתח משלו בגרסה הבאה).</div>
              {SOURCE_EXPLAIN[f.source_system] && (
                <div className="text-xs text-amber-900 mt-1" data-testid={`source-explain-${f.source_system}`}>{SOURCE_EXPLAIN[f.source_system]}</div>
              )}
            </>
          )}
        </div>
        {(() => {
          const note = live ? sourceSwitchNotice(orig.source_system, f.source_system, server?.source.switch_preview) : null;
          return note && <p role="status" className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" data-testid="source-switch-notice">⚠️ {note}</p>;
        })()}
        {!csv && <CoverageBox c={cov} testid="source-contacts" />}
        <div id="csv-import" />
        <Field label="📄 חלופה: ייבוא קובץ CSV של חשבוניות פתוחות" hint="עמודות: מספר חשבונית, שם לקוח, טלפון, מייל, סכום/יתרה, תאריך לתשלום. שורה לא תקינה מדווחת ולא מפילה את הקובץ.">
          {/* קלט קובץ נייטיב מציג טקסט באנגלית ⇒ מוסתר, ותווית-כפתור בעברית במקומו */}
          <span className={`inline-flex items-center gap-2 rounded-xl border px-4 h-11 font-bold ${live ? 'border-ink-200 bg-white cursor-pointer hover:bg-ink-50 focus-within:ring-2 focus-within:ring-brand' : 'border-ink-200 bg-ink-100 text-ink-400'}`}>
            📄 בחירת קובץ CSV…
            <input type="file" accept=".csv,text/csv" className="sr-only" disabled={!live} aria-label="קובץ CSV"
              onChange={e => { const file = e.target.files?.[0]; if (file) void importCsv(file); e.target.value = ''; }} />
          </span>
        </Field>
        {!live && <p className="text-xs text-ink-500">ייבוא CSV זמין בחיבור לשרת.</p>}
        {/* גבי עיצוב 15.12 (784): ההודעה מצטטת עד 8 שמות עמודה של עד 30 תווים בלי רווחים — בלי break-words היא גלשה ב-360px */}
        {csvErr && <p role="alert" className="mt-2 text-sm text-critical-ink break-words" data-testid="csv-error">⚠️ {csvErr}</p>}
        {csv && (
          <div className="rounded-xl bg-white border border-ink-200 p-3 text-sm" data-testid="csv-result">
            ✓ יובאו <b className="num">{csv.imported}</b> חשבוניות{csv.rejected.length ? ` · ${csv.rejected.length} שורות נדחו:` : ''}
            <CoverageBox c={csv.contacts} testid="csv-contacts" />
            {(csv.closed ?? 0) > 0 && <p className="mt-1 text-xs text-ink-700" data-testid="csv-closed">✓ <span className="num">{csv.closed}</span> חשבוניות סומנו בקובץ כשולמו / יתרה 0 — נסגרו, ותזכורות עליהן בוטלו.</p>}
            {csv.rejected.length > 0 && <ul className="mt-1 text-xs text-critical-ink">{csv.rejected.map(r => <li key={r.row}>שורה <span className="num">{r.row}</span>: {r.reason}</li>)}</ul>}
            {csv.date_order === 'mdy' && <p className="mt-1 text-xs text-amber-700" data-testid="csv-date-order">📅 התאריכים בקובץ זוהו בפורמט אמריקאי (חודש/יום) ונקראו כך. אם זו טעות — ייצאו מחדש בפורמט YYYY-MM-DD.</p>}
            {csv.date_order === 'mixed' && <p className="mt-1 text-xs text-amber-700" data-testid="csv-date-order">📅 בקובץ יש גם יום/חודש וגם חודש/יום — שורות עם תאריך דו-משמעי נדחו.</p>}
            {(() => { const dg = dueGuessedNotice(csv.due_guessed); return dg && (
              // 3a8f8b1a: «תאריך תשלום» פורש כמועד — פרשנות, לא ודאות ⇒ בעל העסק מאמת לפני אישור תזכורות
              <div role="status" className="mt-1 rounded-lg bg-amber-50 border border-amber-200 p-2 text-xs text-amber-900" data-testid="csv-due-guessed">📅 <b>{dg.headline}</b>
                <p className="mt-0.5 text-ink-700">{dg.hint}</p>
              </div>); })()}
            {(() => { const na = numberAliasNotice(csv.number_aliases); return na && (
              // מנהל 744 (743): אפס מוביל שנמחק ב-Excel ⇒ השורה עדכנה חשבונית קיימת. מידע, לא תקלה — אבל בעל העסק צריך לראות את הקישור
              <div role="status" className="mt-1 rounded-lg bg-amber-50 border border-amber-200 p-2 text-xs text-amber-900" data-testid="csv-number-aliases">🔗 <b>{na.headline}</b>
                <ul className="mt-1 text-ink-700">{na.shown.map(p => <li key={p.file}>בקובץ <span className="num" dir="ltr">{p.file}</span> ← אצל גבי <span className="num" dir="ltr">{p.existing}</span></li>)}</ul>
                {na.more > 0 && <p className="text-ink-700">ועוד <span className="num">{na.more}</span></p>}
                <p className="mt-0.5 text-ink-700">{na.hint}</p>
              </div>); })()}
            {(() => { const nd = noDueNotice(csv.no_due, csv.imported); return nd && (
              <div role="alert" className="mt-1 text-xs text-critical-ink" data-testid="csv-no-due">📅 <b>{nd.headline}</b>:{' '}
                <span className="num" dir="ltr">{nd.shown.join(', ')}</span>{nd.more > 0 && <> ועוד <span className="num">{nd.more}</span></>}
                <p className="mt-0.5 text-ink-700">{nd.hint}</p>
              </div>); })()}
            {(csv.amount_check?.length ?? 0) > 0 && <div role="alert" className="mt-1 text-xs text-critical-ink" data-testid="csv-amount-check">⚠️ סכום חריג מאוד מהרגיל ללקוח — אולי הנקודה העשרונית במקום הלא נכון? גבי לא תשלח תזכורת עליו עד שתאשרו במפורש:
              <ul className="mt-1">{csv.amount_check!.map(o => <li key={o.number}>חשבונית <span className="num">{o.number || '(ללא מספר)'}</span>: <span className="num">{fmtMoney(o.amount_agorot / 100, o.currency)}</span> (בדרך כלל <span className="num">{fmtMoney(o.usual_agorot / 100, o.currency)}</span>)</li>)}</ul></div>}
            {!!csv.credits && <p className="mt-1 text-xs text-amber-700" data-testid="csv-credits">⏸️ <span className="num">{csv.credits}</span> שורות ביתרה שלילית (זיכוי) — הלקוחות שלהן הושהו לבדיקתך, בלי תזכורת עד שתאשר/י</p>}
          </div>
        )}
      </Card>

      <Card className="p-5 space-y-4">
        <h2 className="text-lg font-extrabold">ערוצי שליחה{ownerOnly && <OwnerBadge />}</h2>
        <div className="rounded-xl bg-ink-50 p-3 text-sm">
          {/* גבי עיצוב 8.12 (הכרעת ראש צוות): בלי שמות ספקי SMS מול בעל העסק */}
          📱 <b>SMS:</b> דרך ספק ה-SMS של גבי, עם ספק גיבוי (קבוע; כרגע מצב בדיקה בלבד).<br />
          ✉️ <b>מייל:</b> נוסח מלא עם קישור לתשלום וקישור הסרה.
        </div>
        <Field label="שם השולח ב-SMS" hint={err('sender') ?? 'עד 11 אותיות לועזיות/ספרות, בלי רווחים. נרשם אצל הספק לפני שליחה ראשונה.'}>
          <input className={`${inputCls} num text-right ${errs.sender ? 'border-critical' : ''}`} disabled={lk('sender')} value={f.sender} maxLength={11} onChange={e => set('sender', e.target.value)} aria-invalid={!!errs.sender} />
        </Field>
        {(() => {
          // גבי עיצוב 25.12 (Grok · R5): תגית מצב אימות שם השולח — רק כשהשרת מחזיר sender_verified
          const st = live ? senderState(server?.sms.sender_verified, f.sender, orig.sender, server?.sms.sender_status) : null;
          if (!st) return null;
          const t = SENDER_STATE_TEXT[st];
          const cls = t.tone === 'ok' ? 'bg-brand-50 text-brand-800 ring-brand-100'
            : t.tone === 'warn' ? 'bg-amber-50 text-amber-900 ring-amber-200'
            : t.tone === 'bad' ? 'bg-red-50 text-red-900 ring-red-200' : 'bg-sky-50 text-sky-900 ring-sky-100';
          return (
            <div className={`rounded-xl ring-1 ring-inset p-3 text-sm ${cls}`} data-testid="sender-status" data-state={st} role="status">
              <b data-testid="sender-status-label">{t.label}</b>
              <div className="mt-0.5">{t.note}</div>
              {senderGoliveBlocked(st) && <div className="mt-1.5 font-bold" data-testid="sender-golive-block">{SENDER_GOLIVE_BLOCK}</div>}
            </div>
          );
        })()}
      </Card>

      <Card className="p-5 space-y-4">
        <h2 className="text-lg font-extrabold">קישור לתשלום{ownerOnly && <OwnerBadge />}</h2>
        <p className="text-sm text-ink-500">גבי לא מחזיק כסף. כל תזכורת מובילה לעמוד התשלום של העסק שלכם, והכסף עובר ישירות אליכם.</p>
        <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="עמוד תשלום">
          {PAY.map(([k, t]) => (
            <button key={k} role="radio" aria-checked={f.pay_provider === k} disabled={lk('pay_provider')} onClick={() => set('pay_provider', k)}
              className={`min-h-11 rounded-full px-4 py-2 text-sm font-bold border cursor-pointer disabled:cursor-not-allowed disabled:opacity-60 ${f.pay_provider === k ? 'bg-ink-900 text-white border-ink-900' : 'bg-white border-ink-200'}`}>{t}</button>
          ))}
        </div>
        <Field label="כתובת עמוד התשלום" hint={err('pay_url') ?? 'https בלבד, ובדומיין של הספק שנבחר (נבדק בשרת).'}>
          <input className={`${inputCls} num text-left ${errs.pay_url ? 'border-critical' : ''}`} disabled={lk('pay_url')} value={f.pay_url} onChange={e => set('pay_url', e.target.value)} aria-label="כתובת עמוד התשלום" aria-invalid={!!errs.pay_url} />
        </Field>
      </Card>

      <Card className="p-5 space-y-3">
        <h2 className="text-lg font-extrabold">מתי ואיך שולחים</h2>
        <ul className="space-y-1.5 text-sm" data-testid="settings-rules">
          {RULES.map(r => <li key={r} className="flex gap-2"><span className="text-brand-700">🔒</span>{r}</li>)}
        </ul>
        <p className="text-sm">סולם התזכורות (ימים אחרי מועד התשלום): {cadence.map((d, i) => <span key={i}>{i > 0 && ' · '}<b className="num">+{d}</b></span>)}</p>
        <p className="text-xs text-ink-500">כללים קבועים של המוצר — לא ניתנים לשינוי.</p>
      </Card>

      <Card className="p-5 space-y-3" data-testid="business-export">
        <h2 className="text-lg font-extrabold">ייצוא כל הנתונים{exportOwnerOnly(me) && <OwnerBadge />}</h2>
        <p className="text-sm text-ink-500">קובץ אחד עם הלקוחות, החשבוניות, התזכורות, ההודעות ויומן הביקורת המלא. סיסמאות ומפתחות גישה לא נכללים. הייצוא נרשם ביומן.</p>
        {exportOwnerOnly(me) ? <p className="text-sm" data-testid="business-export-owner-only">רק בעל העסק מייצא את כל הנתונים.</p>
          : <Button variant="ghost" disabled={!live || exportingAll} onClick={exportAll} data-testid="business-export-btn">{exportingAll ? 'מכינים את הקובץ…' : '⬇ ייצוא כל הנתונים'}</Button>}
        {!live && <p className="text-xs text-ink-500">זמין בחיבור לשרת בלבד.</p>}
      </Card>

      <TeamCard />

      <div data-sticky-bar data-testid="settings-bar" className="flex flex-wrap items-center gap-3 sticky bottom-4 bg-paper/90 backdrop-blur rounded-xl p-2">
        <Button disabled={blockers.length > 0} onClick={save} data-testid="settings-save" data-block={blockers.join(' ') || undefined}>
          {live ? 'שמירה בשרת' : 'שמירה בלשונית בלבד (מוק)'}
        </Button>
        <Button variant="ghost" disabled={!dirty} onClick={() => { setF(orig); setSaveErr(null); setRestored(false); }}>ביטול שינויים</Button>
        {dirty && !saveErr && <span className="text-sm text-ink-500" data-testid="settings-dirty">{restored ? 'החזרנו את מה שהקלדתם לפני שתוקף הכניסה פג. עדיין לא נשמר' : 'יש שינויים שלא נשמרו'}</span>}
        {saveErr && <span role="alert" className="text-sm text-critical-ink font-bold" data-testid="settings-error">{saveErr}</span>}
      </div>
    </div>
  );
}

/** גבי עיצוב 20.12 — H10 · R4: «מתוך N פתוחות: X עם נייד · Y מייל בלבד · Z בלי פרטי קשר» + רמז כש-Z>0. */
