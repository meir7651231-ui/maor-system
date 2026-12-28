/**
 * כרטיס תומכ/ת — פרטי קשר, ציון RFM ודרגה, היסטוריית תרומות,
 * רישום תרומה חדשה ותאריך יעד "קשר הבא" עם תזכורת מקושרת בלוח השנה.
 */
import { useMemo, useState, type ReactNode } from 'react';
import type { Supporter } from '../../types/domain';
import { useApp } from '../../store/useApp';
import { canGrantedAction, featureOn, integrationOn, integrationSetting, isSuperAdmin, telephonyOn, termOf } from '../../lib/config';
import { canIssueReceipt } from '../platform/lib';
import { orgPayLabels, orgPayWho, orgSolaPayUrl, payLink, supporterPayPerson } from '../../lib/payLink';
import { askClaude, readAiKey, thanksPrompt } from '../../lib/ai';
import { annualReportLines, donationYears, downloadAnnualReport } from '../../lib/annualReport';
import { callStats } from '../../lib/dialer';
import { WaBtn } from '../WaBtn';
import { CallBtn } from '../CallBtn';
import { hebDateFull } from '../../lib/hebrew';
import { Btn, Empty, Field, FormError, Modal, Select, StickyBackBar, TextInput } from '../ui';
import { HebDateInput } from '../HebDateInput';
import { CardPendingCharges, LastDonationLine } from './CardCharges';
import { allSupPhones, chipStyle, fmtDate, HOK_CAT, hokMethodLabel, hokRecordedThisMonth, isoToday, RECUR_MODES, recurDates, recurDef, recurStatus, SEGULA_OFFSETS, segulaStatus, supCount, type RecurCal, type RecurMode, supDonEvents, supLast, supScore, supTier, totalLabel } from './lib';
import { deliverReceipt, receiptFmtOf, receiptLines } from '../../lib/receipt';
import { guardDemo } from '../../lib/exportGate';
import { SupporterForm } from './SupporterForm';
import { DonationModal } from './DonationModal';
import { AyinCard } from './AyinCard';
import { PrayerNames } from './PrayerNames';
import { SupporterPhotos } from './SupporterPhotos';
import { useArmed } from '../useArmed';
import { PlannedChargesSection } from './PlannedChargesSection';
import { DonationCalendar } from './DonationCalendar';
import { addId, persistLayout, removeId, sanitizeIds, shiftId } from '../../lib/widgetLayout';

/** תיאור-קצב לשורת-ההסבר מתחת לכפתור-הזריעה (13.10). */
const RECUR_PACE: Record<RecurMode, string> = {
  segula: 'בימים 1·7·21·35·40',
  daily: 'יום אחרי יום',
  weekly: 'אחת לשבוע',
  monthly: 'אחת לחודש',
  bimonthly: 'אחת לחודשיים',
  yearly: 'אחת לשנה',
  roshchodesh: 'בכל ראש חודש',
};

function InfoRow(props: { k: string; v: string; ltr?: boolean }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, padding: '4px 0', fontSize: 14 }}>
      <span style={{ color: 'var(--ink-faint)', whiteSpace: 'nowrap' }}>{props.k}</span>
      <span
        style={{
          fontWeight: 600,
          textAlign: 'left',
          overflowWrap: 'anywhere',
          direction: props.ltr ? 'ltr' : undefined,
        }}
      >
        {props.v}
      </span>
    </div>
  );
}

export function SupporterDetail(props: { supporter: Supporter; onBack: () => void }) {
  const sp = props.supporter;
  const events = useApp((s) => s.db.events);
  const usdRate = useApp((s) => s.db.usdRate);
  const upsertSupporter = useApp((s) => s.upsertSupporter);
  const deleteSupporter = useApp((s) => s.deleteSupporter);
  const upsertEvent = useApp((s) => s.upsertEvent);
  const deleteEvent = useApp((s) => s.deleteEvent);
  const unlinkEvent = useApp((s) => s.unlinkEvent);
  const setSupporterNext = useApp((s) => s.setSupporterNext);
  const nextId = useApp((s) => s.nextId);
  const toast = useApp((s) => s.toast);
  const setDb = useApp((s) => s.setDb);
  const supCardLayout = useApp((s) => s.db.ui.supCardLayout);
  // ✎ סידור הכרטיס (5.10): draft מקומי בזמן עריכה; השמירה מתמידה ל-db.ui.supCardLayout (לארגון, מסתנכרן עם הנתונים)
  const [layoutEdit, setLayoutEdit] = useState(false);
  const [layoutDraft, setLayoutDraft] = useState<string[]>([]);
  const config = useApp((s) => s.config);
  // 🔐 רק המנהל מנפיק קבלות (הכרעת-בעלים 14.8) — כפתורי-הרישום מוסתרים מעובד/ת;
  // האכיפה-הקשיחה בליבה (addDonation). לקוח-שורש/מקומי/מנהל = מנפיק.
  const cloud = useApp((s) => s.cloud);
  const canIssue = canIssueReceipt({ superAdmin: isSuperAdmin(cloud.user?.email), isManager: !!cloud.isManager, cloudRoot: config.cloudRoot === true, cloudConnected: !!cloud.user });
  // הרשאה אחידה (בקשת-בעלים 23.8): מחיקת-תורם למנהל/בעלים תמיד; עובד/ת רק אם הודלק/ה.
  // featureOn נשמר (מכבד כיבוי-ארגוני קיים של supporters.delete) ⇒ אפס-רגרסיה.
  const canDeleteSupporter = featureOn(config, 'supporters.delete') && canGrantedAction(config, cloud.user?.email, !!cloud.isManager, 'supporters.delete');
  // 🔒 ייעוד-הרשאה (13.8): גם בכרטיס של תורם-גלוי, התצוגה (ציון/סטטיסטיקה/רשימה/
  // לוח/דוח-שנתי-לתורם) מסתירה תרומות בייעוד אסור. `sp` הגולמי נשמר לכל הכתיבות
  // (upsertSupporter/addDonation) — `dsp` הוא עותק-תצוגה בלבד.
  const allowedDesignations = useApp((s) => s.cloud.allowedDesignations ?? null);
  const desigLimit = featureOn(config, 'supporters.purpose') ? allowedDesignations : null;
  const dsp = desigLimit
    ? { ...sp, donations: sp.donations.filter((d) => { const p = (d.purpose ?? '').trim(); return !p || desigLimit.includes(p); }) }
    : sp;
  // גל ג׳ — פעולות-הרחבה בכרטיס: 💳 עמוד-תרומה (payments) · 🤖 מכתב-תודה (ai)
  const donateHref = integrationOn(config, 'payments')
    ? payLink(integrationSetting(config, 'payments', 'payUrl'), 0, orgPayWho(config.slug, supporterPayPerson(sp)))
    : null;
  // 💳 סולה (23.8, "אני לוחץ על אייקון אשראי אני מגיע לנדרים — ומה עם סולה"):
  // עמוד-התשלום של סולה לצד נדרים — אותה בניית-קישור, השם ממולא.
  const solaDonateHref = integrationOn(config, 'payments')
    ? payLink(orgSolaPayUrl(integrationSetting(config, 'payments', 'solaPayUrl'), config.slug), 0, orgPayWho(config.slug, supporterPayPerson(sp)))
    : null;
  // 3.11.2026: במאור — הכפתורים אומרים את המטבע (נדרים ₪ · סולה $); אחרים — התווית הקיימת
  const payLbl = orgPayLabels(config.slug);
  const aiReady = integrationOn(config, 'ai') && !!readAiKey();
  // גל ד׳ (sms): תור-שליחה בענן — הכפתור רק לארגון-ענן מחובר עם ההרחבה
  const cloudReady = useApp((s) => s.cloud.enabled && !!s.cloud.user);
  const smsReady = integrationOn(config, 'sms') && cloudReady && !!sp.phone;
  const [smsOpen, setSmsOpen] = useState(false);
  const [smsText, setSmsText] = useState('');
  // ביקורת 3.9 (A6): מגן-כפילות כמו mailBusy — SMS בתשלום; לחיצה-כפולה לפני ה-await הכניסה שתי הודעות לתור
  const [smsBusy, setSmsBusy] = useState(false);
  async function sendSms() {
    const t = smsText.trim();
    if (!t) return toast('כתבו הודעה קודם');
    if (smsBusy) return;
    setSmsBusy(true);
    try {
      const mod = await import('../../store/cloudSync');
      await mod.writeSmsOutbox(sp.phone, t);
      toast('📱 ההודעה נכנסה לתור-השליחה');
      setSmsOpen(false);
      setSmsText('');
    } catch {
      toast('⚠ ההכנסה לתור נכשלה — נסו שוב');
    } finally {
      setSmsBusy(false);
    }
  }
  // 📧 שליחת-מייל ידנית (בקשת-בעלים 26.8) — מעל-mailOutbox הקיים (שמשמש
  // אוטומטית לקבלות). ‏mailReady כבר מוגדר למטה (לצרור-הלילה); אנחנו רק מוסיפים
  // מודאל-שליחה חופשי (נושא+תוכן) על תשתית-הקבלות הקיימת.
  const [mailOpen, setMailOpen] = useState(false);
  const [mailSubject, setMailSubject] = useState('');
  const [mailBody, setMailBody] = useState('');
  const [mailBusy, setMailBusy] = useState(false);
  async function sendMail() {
    const subj = mailSubject.trim();
    const body = mailBody.trim();
    if (!subj) return toast('כתבו נושא-מייל');
    if (!body) return toast('כתבו תוכן קודם');
    if (mailBusy) return;
    setMailBusy(true);
    try {
      const mod = await import('../../store/cloudSync');
      await mod.writeMailOutbox(sp.email.trim(), subj, body);
      toast('📧 המייל נכנס לתור-השליחה');
      setMailOpen(false);
      setMailSubject('');
      setMailBody('');
    } catch {
      toast('⚠ ההכנסה לתור נכשלה — ודאי שהמייל מוגדר בהרחבות');
    } finally {
      setMailBusy(false);
    }
  }
  const [aiDraft, setAiDraft] = useState('');
  const [aiBusy, setAiBusy] = useState(false);
  const [aiOpen, setAiOpen] = useState(false);
  async function draftThanks() {
    if (aiBusy) return;
    setAiBusy(true);
    setAiOpen(true);
    setAiDraft('');
    try {
      const last = [...sp.donations].sort((a, b) => b.date.localeCompare(a.date))[0];
      const draft = await askClaude(
        readAiKey(),
        thanksPrompt({
          orgName: config.orgName || '',
          supporterName: sp.name,
          lastAmount: last ? (last.cur === '$' ? '$' : '₪') + last.amount.toLocaleString('he-IL') : totalLabel(sp),
          designation: last?.designation || undefined,
          totalSoFar: totalLabel(sp),
        }),
      );
      setAiDraft(draft);
    } catch (e) {
      setAiDraft('');
      toast('⚠ ' + (e instanceof Error ? e.message : 'הטיוטה נכשלה'));
      setAiOpen(false);
    } finally {
      setAiBusy(false);
    }
  }
  const rfmOn = featureOn(config, 'supporters.rfm');
  const nextOn = featureOn(config, 'supporters.nextdate');
  // 🕯 סגולת 40 יום — הדגל שנקרא "סגולת 40 יום" הוא זה ששולט (חסר=דלוק, רק false מכבה).
  // 6.10 (בעלים: "40 יום לא עובד אפילו שהפעלתי אותו"): מאז #501 הנראות נגזרה מ-core.taxreceipt
  // ("קבלת סעיף 46") — הבעלים הדליק את "סגולת 40 יום" בלוח-הבקרה (נשמר, raw=undefined) והכפתור
  // נשאר מוסתר כי §46 כבוי אצלו. דגל חייב לשלוט במה ששמו אומר. ורטיקל מסחרי מכבה אותו
  // דרך COMMERCIAL_OFF (verticalPacks) — לא דרך פרוקסי. ה-#501 נולד מ-false תקוע בענן
  // (merge:true, תוקן ב-#504) — עכשיו הדלקה בלוח-הבקרה באמת נשמרת.
  const segulaOn = featureOn(config, 'supporters.segula');
  // מצב-הסגולה נגזר מאירועי-הלוח של התומך/ת (בקשת-בעלים 3.9 "40 יום לא מופיע" — הכפתור זרע בשקט).
  const segula = segulaOn ? segulaStatus(events, sp.id, isoToday()) : null;
  const seedSegulaReminders = useApp((s) => s.seedSegulaReminders);
  // בקשת-בעלים 6.9 "מה קורה עם הכפתור": אחרי הזריעה הכפתור נעלם ונשארה שורת-מצב בלבד —
  // עכשיו פאנל: רשימת 5 התזכורות (✓ בוצע), 🔄 התחלה-מחדש, ✖ ביטול (חימוש דו-לחיצתי).
  const cancelSegula = useApp((s) => s.cancelSegula);
  const restartSegula = useApp((s) => s.restartSegula);
  const toggleEventDone = useApp((s) => s.toggleEventDone);
  const { armed: segArmed, confirmTwice: segConfirm } = useArmed(featureOn(config, 'shell.armdel'));
  // 🔁 בקשת-בעלים 16.9 "בחירה האם חזרה יומי שבועי חודשי או 40 יום": בורר-מצב + כמות; סדרות
  // חוזרות פעילות (לא-סגולה) מוצגות בפאנלים משלהן. הסגולה נשארת כמו-שהיא.
  const [recurMode, setRecurMode] = useState<RecurMode>('segula');
  const [recurCount, setRecurCount] = useState(0); // 0 = ברירת-המחדל של המצב
  const recurActive = segulaOn
    ? RECUR_MODES.filter((m) => m.key !== 'segula').map((m) => ({ def: m, st: recurStatus(events, sp.id, isoToday(), m.key) })).filter((x) => x.st.active)
    : [];
  const recurSelDef = recurDef(recurMode);
  const recurSelCount = recurCount > 0 ? recurCount : recurSelDef.defaultCount;
  const recurSelActive = recurMode !== 'segula' && recurActive.some((x) => x.def.key === recurMode);
  // 📅 13.10 (בקשת-בעלים "לבחור את התאריך הראשוני ואז את המסלול"): תאריך-התחלה נבחר (ברירת-מחדל היום)
  // + לוח עברי/לועזי לחודשי/דו-חודשי/שנתי. בסדרות-החוזרות התאריך שנבחר = התזכורת הראשונה;
  // בסגולה הוא יום 0 (התזכורות בימים 1·7·21·35·40 ממנו).
  const [recurStart, setRecurStart] = useState(() => isoToday());
  const [recurCal, setRecurCal] = useState<RecurCal>('greg');
  const recurOpts = { cal: recurCal, firstOnStart: true };
  const recurStartLabel = recurStart === isoToday() ? 'מהיום' : 'מ-' + fmtDate(recurStart);
  const recurMax = recurSelDef.maxCount ?? 365;
  // תצוגה-מקדימה של 6 התאריכים הראשונים (זול — 6 בלבד, גם בשנתי-עברי).
  const recurPreview = recurStart ? recurDates(recurStart, recurMode, Math.min(6, recurSelCount), recurOpts) : [];
  // 🔁 הו"ק (ROADMAP-100 ‏#2): הגדרה+רישום — התרומה דרך addDonation (קבלה רציפה)
  const hokOn = featureOn(config, 'supporters.hok');
  const [hokOpen, setHokOpen] = useState(false);
  const addDonation = useApp((s) => s.addDonation);
  function recordHok() {
    const hok = sp.hok;
    if (!hok) return;
    const res = addDonation(sp.id, { date: isoToday(), amount: hok.amount, cur: hok.cur, cat: HOK_CAT });
    if (!res.ok || !res.rid) return; // ה-store כבר הציג טוסט-דחייה
    if (featureOn(config, 'core.receipts')) {
      // הקבלה טרייה — נבנית מהסטור המעודכן (sp שבידינו עלול להיות ישן לרנדר הזה)
      const fresh = useApp.getState().db.supporters.find((x) => x.id === sp.id);
      const d = fresh?.donations.find((x) => x.rid === res.rid);
      if (d) {
        // 5.5d (הכרעה 9.8): מסירה לפי בחירת-הלקוח — קובץ טקסט או PDF/הדפסה
        deliverReceipt({
          rid: res.rid,
          verify: featureOn(config, 'core.receipt.verifycode'),
          orgName: config.orgName || useApp.getState().db.orgName,
          payer: sp.name,
          amount: d.amount,
          currency: d.cur,
          date: d.date,
          forWhat: termOf(config, 'entity.donation', 'תרומה') + ' — ' + HOK_CAT,
          taxReceipt: featureOn(config, 'core.taxreceipt'),
          mark: featureOn(config, 'core.receipt.copymark'),
          orgTaxId: config.orgTaxId,
          signatory: config.orgSignatory,
          payerId: sp.idNum || undefined,
        }, receiptFmtOf(config, useApp.getState().db.ui));
      }
    }
    toast('🔁 חיוב-החודש נרשם' + (featureOn(config, 'core.receipts') ? ' — קבלה ' + res.rid : ''));
  }
  const ayinOn = featureOn(config, 'supporters.ayin');
  const prayerOn = featureOn(config, 'supporters.prayernames'); // 🙏 שמות לתפילה (5.9)
  // 📅 חיובים-מתוכננים (בקשת-בעלים 25.8) — opt-in מפורש; חסר-הדגל ⇒ מוסתר.
  const plannedOn = config.features?.['supporters.plannedcharges'] === true;
  // גלריית-תמונות — opt-in מפורש (=== true), שומר על ברירת-המחדל ביט-זהה בלקוח-החי.
  const photosOn = config.features?.['supporters.photos'] === true;
  const histOn = featureOn(config, 'supporters.hist');
  const receiptsOn = featureOn(config, 'core.receipts');

  /** נתוני-הקבלה המשותפים להורדה-חוזרת ולשליחה-במייל — אותם נתונים ו-rid. */
  function receiptInfoFor(rid: string) {
    const d = sp.donations.find((x) => x.rid === rid);
    if (!d) return null;
    return {
      rid,
      verify: featureOn(config, 'core.receipt.verifycode'),
      orgName: config.orgName || useApp.getState().db.orgName,
      payer: sp.name,
      amount: d.amount,
      currency: d.cur,
      date: d.date,
      forWhat: termOf(config, 'entity.donation', 'תרומה') + ' — ' + (d.cat || 'כללי'),
      taxReceipt: featureOn(config, 'core.taxreceipt'),
      orgTaxId: config.orgTaxId,
      signatory: config.orgSignatory,
      payerId: sp.idNum || undefined,
      copy: true, // הנפקה-חוזרת ⇒ "העתק נאמן למקור" (5.5d)
      mark: featureOn(config, 'core.receipt.copymark'),
    };
  }

  /** 🧾 הורדה חוזרת של קבלת תרומה (P3, לגאסי supReceipt). */
  function redownloadReceipt(rid: string) {
    const info = receiptInfoFor(rid);
    if (!info) return;
    const fmt = receiptFmtOf(config, useApp.getState().db.ui);
    if (!deliverReceipt(info, fmt)) return; // 🔒 סירוב-דמו — בלי "ירדה" אחרי הודעת-הדמו
    toast(fmt === 'pdf' ? 'קבלה ' + rid + ' נפתחה להדפסה/PDF' : 'קבלה ' + rid + ' ירדה שוב למחשב');
  }

  // צרור-הלילה (ROADMAP-100 ‏#1): קבלה במייל — תור mailOutbox, נשלח ע"י ה-Function
  const mailReady = integrationOn(config, 'mail') && cloudReady && !!sp.email;
  // ביקורת 3.9 (A6): מגן-כפילות כמו mailBusy — לחיצה-כפולה שלחה את אותה קבלה פעמיים לתור
  const [mailRcptBusy, setMailRcptBusy] = useState(false);
  async function mailReceipt(rid: string) {
    const info = receiptInfoFor(rid);
    if (!info) return;
    if (mailRcptBusy) return;
    setMailRcptBusy(true);
    try {
      const mod = await import('../../store/cloudSync');
      await mod.writeMailOutbox(sp.email, 'קבלה ' + rid + ' — ' + info.orgName, receiptLines(info).join('\n'));
      toast('📧 קבלה ' + rid + ' נכנסה לתור-המייל');
    } catch {
      toast('⚠ ההכנסה לתור נכשלה — נסו שוב');
    } finally {
      setMailRcptBusy(false);
    }
  }

  const [editOpen, setEditOpen] = useState(false);
  const [donOpen, setDonOpen] = useState(false);
  const [armDelete, setArmDelete] = useState(false);
  // 📝 "על מה לדבר בפעם הבאה" — טיוטה מקומית, נשמרת ב-blur (בלי כתיבה-לכל-תו).
  const [nextNoteDraft, setNextNoteDraft] = useState(sp.nextNote || '');
  // ✓ הבזק-אישור-שמירה גלוי (בקשת-בעלים 30.8 "כפתור שמירה שיראו בעיניים שזה בוצע").
  const [nextSaved, setNextSaved] = useState(false);
  // P3 פריט 11 — לחיצה על תרומה מסמנת את יומה בלוח האישי
  const [calFocus, setCalFocus] = useState<string | null>(null);

  const score = supScore(dsp, usdRate);
  const tier = supTier(score);
  const callNotes = termOf(config, 'entity.family', 'משפחה') + ' תומכת · ' + (sp.phone || '') + (sp.email ? ' · ' + sp.email : '');

  /**
   * עריכת "קשר הבא" — התזכורת נוצרת/מתעדכנת אוטומטית בלי confirm (P1.9,
   * ratchet legacy saveSupNext, legacy-main-script.js:1432-1444); ניקוי התאריך
   * מוחק גם את התזכורת המקושרת (unlinkEvent — תיקון האירוע היתום, באג ידוע #6).
   */
  // תזכורת-האג'נדה נכנסת גם ל-notes של אירוע-הלוח המקושר (מה לדבר, לא רק מתי).
  const nextEventNotes = (topic: string) => callNotes + (topic.trim() ? ' · 📝 ' + topic.trim() : '');
  function setNextDate(v: string) {
    if (!v) {
      unlinkEvent('supporterNext', sp.id);
      toast('תאריך היעד נוקה');
      return;
    }
    // 5.10: המנגנון עצמו ב-store (setSupporterNext) — משותף עם «קשר הבא» שאחרי «הושלם» במעקב-הטיפול
    const hadLinked = !!(sp.nextEventId && events.some((e) => e.id === sp.nextEventId));
    setSupporterNext(sp.id, v, nextNoteDraft);
    toast('נקבע תאריך יעד ' + hebDateFull(v) + (hadLinked ? ' — התזכורת בלוח השנה עודכנה' : ' — נוספה תזכורת ללוח השנה'));
  }

  /** שמירת "על מה לדבר בפעם הבאה" — על התומך + רענון notes של תזכורת-הלוח.
   *  `explicit` (לחיצת-כפתור) מציג אישור-גלוי גם כשאין שינוי; ‏blur נשאר שקט. */
  function saveNextNote(explicit = false) {
    const v = nextNoteDraft.trim();
    if (v !== (sp.nextNote || '')) {
      const linked = sp.nextEventId ? events.find((e) => e.id === sp.nextEventId) : undefined;
      if (linked) upsertEvent({ ...linked, notes: nextEventNotes(v) });
      upsertSupporter({ ...sp, nextNote: v });
    }
    if (explicit) {
      setNextSaved(true);
      toast('📝 התזכורת נשמרה ✓');
      window.setTimeout(() => setNextSaved(false), 2500);
    }
  }

  /** 📞 תזכורת טלפון לתודה — נכנסת ללוח השנה כאירוע 'שיחה' ירוק להיום. */
  function thankYouCall() {
    upsertEvent({
      id: nextId('ev'),
      title: 'להתקשר לתודה — ' + sp.name,
      date: isoToday(),
      time: '',
      type: 'call',
      customType: '',
      notes: callNotes,
      price: 0,
      roomId: '',
      famId: '',
      priority: 'green',
      done: false,
    });
    toast('תזכורת טלפון לתודה נוספה ללוח השנה');
  }

  /** מחיקה בשתי לחיצות (חימוש) — מוחקת גם את תזכורת היעד המקושרת. */
  function onDelete() {
    if (!armDelete) {
      setArmDelete(true);
      window.setTimeout(() => setArmDelete(false), 4000);
      return;
    }
    if (sp.nextEventId) deleteEvent(sp.nextEventId);
    deleteSupporter(sp.id);
    toast('ה' + termOf(config, 'entity.supporter', 'תומך/ת') + ' "' + sp.name + '" נמחק/ה מהמערכת');
    props.onBack();
  }

  // רשימת "כל התרומות" — עם הדגל: מיזוג קבלות + הקובץ ההיסטורי כמו בלגאסי
  // (supDonEvents); בלעדיו: הקבלות בלבד (ההתנהגות הקודמת).
  const donRows = histOn
    ? supDonEvents(dsp, config)
    // הדגל מכבה את **הקובץ ההיסטורי** בלבד; חיוב-אשראי חי (clearer) הוא תרומה — תמיד מוצג (28.12.2026)
    : supDonEvents({ ...dsp, first: '', last: '', hist: (dsp.hist ?? []).filter((h) => !!h.clearer) }, config);
  // הכרעת 9.8 "לכולל": שורת-הסטטיסטיקה כוללת את הקובץ ההיסטורי
  const statsLine =
    supCount(dsp) +
    ' ' +
    termOf(config, 'entity.donations', 'תרומות') +
    ' · ' +
    totalLabel(dsp) +
    (dsp.first ? ' · מ-' + hebDateFull(dsp.first) : '') +
    (supLast(dsp) ? ' · אחרונה ' + hebDateFull(supLast(dsp)) : '');

  // ── הקוביות של הכרטיס (5.10) — רשימה אחת בסדר-החי (סגולה · ציון · פרטים · חיובים · קשר-הבא · תרומות · תמונות · תפילה · טיפול · לוח · הו"ק);
  //    הסדר/ההסתרה נשלטים ע"י db.ui.supCardLayout (כמו לוח-הבית). חסר = בדיוק הסדר הזה.
  const cardWidgets: { id: string; label: string; visible: boolean; wide?: boolean; node: ReactNode }[] = [
      /* 🕯 סגולת 40 יום — סעיף עצמאי בראש-הכרטיס (בקשת-בעלים 9.9: "כפתור ענק שיראו אותו";
           לא תלוי עוד בסעיף קשר-הבא / supporters.nextdate). */
      /* 22.9 (הכרעת-בעלים "40 יום דלוק ברירת-מחדל"): אין יותר הודעת-דגל-כבוי — הסגולה
           דלוקה בכל עמותה. בוורטיקל מסחרי היא פשוט מוסתרת (חסרת-משמעות שם). */
      { id: 'segula', label: 'סגולת 40 יום 🕯', visible: segulaOn, wide: true, node: (
        <div className="card" style={{ marginBottom: 12, padding: 12 }}>
        {/* 🔁 בורר-חזרה (16.9): 40 יום · יומי · שבועי · חודשי + כמות לסדרות החוזרות */}
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center', marginBottom: 8 }}>
          <label style={{ fontSize: 12.5, color: 'var(--ink-soft)', display: 'inline-flex', alignItems: 'center', gap: 6, whiteSpace: 'nowrap' }}>
            {recurMode === 'segula' ? '📅 תאריך תחילת הסגולה:' : '📅 תאריך התזכורת הראשונה:'}
            <input
              type="date"
              value={recurStart}
              onChange={(e) => setRecurStart(e.target.value || isoToday())}
              aria-label="תאריך התחלה"
              dir="ltr"
              style={{ padding: '3px 6px', fontSize: 12.5 }}
            />
          </label>
          {recurStart && <span style={{ fontSize: 12, color: 'var(--ink-faint)' }}>{hebDateFull(recurStart)}</span>}
        </div>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
          <span style={{ fontSize: 12.5, color: 'var(--ink-faint)' }}>מסלול:</span>
          {RECUR_MODES.map((m) => (
            <button
              key={m.key}
              type="button"
              className={'chip' + (recurMode === m.key ? ' on' : '')}
              aria-pressed={recurMode === m.key}
              onClick={() => { setRecurMode(m.key); setRecurCount(0); }}
              style={{ cursor: 'pointer' }}
            >
              {m.emoji + ' ' + m.chip}
            </button>
          ))}
          {recurMode !== 'segula' && (
            <label style={{ fontSize: 12.5, color: 'var(--ink-soft)', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
              כמות:
              <input
                type="number"
                min={1}
                max={recurMax}
                value={recurSelCount}
                onChange={(e) => setRecurCount(Math.max(0, Math.min(recurMax, Math.floor(+e.target.value || 0))))}
                aria-label="כמות תזכורות"
                dir="ltr"
                style={{ width: 64, padding: '3px 6px', fontSize: 12.5 }}
              />
            </label>
          )}
          {recurSelDef.calChoice && (
            <span role="group" aria-label="לוח שנה" style={{ display: 'inline-flex', gap: 4 }}>
              {(['greg', 'heb'] as const).map((c) => (
                <button key={c} type="button" className={'chip' + (recurCal === c ? ' on' : '')} aria-pressed={recurCal === c} onClick={() => setRecurCal(c)} style={{ cursor: 'pointer' }}>
                  {c === 'heb' ? 'עברי' : 'לועזי'}
                </button>
              ))}
            </span>
          )}
        </div>
        {recurPreview.length > 0 && (
          <div style={{ fontSize: 12, color: 'var(--ink-faint)', marginTop: 6 }}>
            {'התאריכים: ' + recurPreview.map((r) => (recurMode === 'roshchodesh' || (recurSelDef.calChoice && recurCal === 'heb') ? hebDateFull(r.date) : fmtDate(r.date))).join(' · ') + (recurSelCount > recurPreview.length ? ' …' : '')}
          </div>
        )}
        {/* 🔁 סדרות-חוזרות פעילות (יומי/שבועי/חודשי) — פאנל לכל אחת */}
        {recurActive.map(({ def, st }) => (
          <div key={def.key} style={{ marginTop: 8, paddingTop: 8, borderTop: '1px solid var(--line)', fontSize: 13, color: 'var(--ink)' }}>
            <div role="status" className="btn primary" style={{ width: '100%', minHeight: 64, fontSize: 20, fontWeight: 800, borderRadius: 14, display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'default', boxSizing: 'border-box' }}>
              {def.emoji + ' ' + def.label + ' פעילה · תזכורת ' + st.day + ' מתוך ' + st.total + ' · סיום ' + fmtDate(st.end)}
            </div>
            <div style={{ fontSize: 12, color: 'var(--ink-faint)', fontWeight: 500, marginTop: 4 }}>
              {st.done + '/' + st.total + ' בוצעו' + (st.next ? ' · הבאה: ' + fmtDate(st.next) : '') + ' — לחיצה על תזכורת מסמנת ✓ בוצע'}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 6, maxHeight: 132, overflowY: 'auto' }}>
              {st.reminders.map((r) => (
                <button
                  key={r.id || r.date}
                  type="button"
                  className="chip"
                  onClick={() => r.id && toggleEventDone(r.id)}
                  aria-pressed={r.done}
                  style={{ cursor: 'pointer', fontSize: 12, padding: '3px 9px', borderRadius: 999, border: '1px solid ' + (r.done ? 'var(--green)' : r.date < isoToday() ? 'var(--red)' : 'var(--line)'), color: r.done ? 'var(--green)' : r.date < isoToday() ? 'var(--red)' : 'var(--ink)', textDecoration: r.done ? 'line-through' : 'none', background: 'transparent' }}
                >
                  {(r.done ? '☑ ' : '☐ ') + r.day + ' · ' + fmtDate(r.date)}
                </button>
              ))}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>
              <Btn kind="plain" sm onClick={() => { if (segConfirm('rec-restart-' + def.key, 'להתחיל את הסדרה מחדש ' + recurStartLabel + '?')) restartSegula(sp.id, recurStart, 'זיווג', def.key, st.total, recurOpts); }}>
                {segArmed === 'rec-restart-' + def.key ? '🔄 לחצו שוב לאישור' : '🔄 התחלה מחדש ' + recurStartLabel}
              </Btn>
              <Btn kind="danger" sm onClick={() => { if (segConfirm('rec-cancel-' + def.key, 'לבטל את הסדרה? התזכורות יוסרו מהיומן ומקשר-הבא.')) cancelSegula(sp.id, def.key); }}>
                {segArmed === 'rec-cancel-' + def.key ? '✖ לחצו שוב לאישור' : '✖ ביטול ' + def.label}
              </Btn>
            </div>
          </div>
        ))}
        {/* 🔁 כפתור-זריעה לסדרה חוזרת שנבחרה (לא-סגולה) — כשאינה פעילה */}
        {recurMode !== 'segula' && !recurSelActive && (
          <div style={{ marginTop: 8, paddingTop: 8, borderTop: '1px solid var(--line)' }}>
            <button
              type="button"
              className="btn primary"
              onClick={() => seedSegulaReminders(sp.id, recurStart, 'זיווג', recurMode, recurSelCount, recurOpts)}
              style={{ width: '100%', minHeight: 64, fontSize: 20, fontWeight: 800, borderRadius: 14, letterSpacing: 0.2 }}
            >
              {recurSelDef.emoji + ' ' + recurSelDef.label + (recurSelDef.calChoice ? (recurCal === 'heb' ? ' (עברי)' : ' (לועזי)') : '') + ' ×' + recurSelCount + ' — ' + recurStartLabel}
            </button>
            <div style={{ fontSize: 12, color: 'var(--ink-faint)', marginTop: 4 }}>
              {'זריעת ' + recurSelCount + ' תזכורות ' + RECUR_PACE[recurMode] + ' ' + recurStartLabel + ' — נכנס לקשר-הבא וללוח.'}
            </div>
          </div>
        )}
        {/* 🕯 סגולת 40 יום — כפתור אחד שמחשב לבד מהיום וזורע תזכורות-סגולה
             לזיווג לתוך קשר-הבא/הלוח (בקשת-בעלים 30.8: "כפתור בשם 40 ימים
             שיחשב לבד וירשום תזכורת בקשר הבא, מוטבע קשר לזיווג"). */}
        {segulaOn && segula?.active && (
          <div style={{ marginTop: 8, paddingTop: 8, borderTop: '1px solid var(--line)', fontSize: 13, color: 'var(--ink)' }}>
            {/* בקשת-בעלים 10.9 "כל התיקונים קיימים חוץ מ-40 יום": אצל תורם שכבר הופעלה לו סגולה
                 הכפתור הענק הוחלף בשורת-טקסט קטנה ⇒ נראה "לא קיים". עכשיו גם המצב-הפעיל = פס ענק
                 באותו גודל בדיוק (64px / 20px), עם אותה תווית "40 ימים". */}
            <div
              role="status"
              className="btn primary"
              style={{ width: '100%', minHeight: 64, fontSize: 20, fontWeight: 800, borderRadius: 14, display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'default', boxSizing: 'border-box' }}
            >
              {'🕯 40 ימים — סגולה פעילה · יום ' + segula.day + ' מתוך ' + segula.target + ' · סיום ' + fmtDate(segula.end)}
            </div>
            <div style={{ fontWeight: 700, marginTop: 8 }}>
              {'🕯 סגולה פעילה · יום ' + segula.day + ' מתוך ' + segula.target + (segula.next ? ' · תזכורת הבאה: ' + fmtDate(segula.next) : '') + ' · סיום: ' + fmtDate(segula.end)}
            </div>
            <div style={{ fontSize: 12, color: 'var(--ink-faint)', fontWeight: 500, marginTop: 2 }}>
              {segula.done + '/' + segula.total + ' תזכורות בוצעו — התזכורות ביומן ובקשר-הבא · לחיצה על תזכורת מסמנת ✓ בוצע'}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 6 }}>
              {segula.reminders.map((r) => (
                <button
                  key={r.id || r.date}
                  type="button"
                  className="chip"
                  onClick={() => r.id && toggleEventDone(r.id)}
                  aria-pressed={r.done}
                  title={r.done ? 'לחיצה מבטלת את הסימון' : 'לחיצה מסמנת שבוצע'}
                  style={{
                    cursor: 'pointer',
                    fontSize: 12.5,
                    padding: '4px 10px',
                    borderRadius: 999,
                    border: '1px solid ' + (r.done ? 'var(--green)' : r.date < isoToday() ? 'var(--red)' : 'var(--line)'),
                    background: r.done ? 'color-mix(in srgb, var(--green) 12%, transparent)' : 'transparent',
                    color: r.done ? 'var(--green)' : r.date < isoToday() ? 'var(--red)' : 'var(--ink)',
                    textDecoration: r.done ? 'line-through' : 'none',
                  }}
                >
                  {(r.done ? '☑ ' : '☐ ') + (r.final ? '🎯 סיום · ' : '') + 'יום ' + r.day + ' · ' + fmtDate(r.date)}
                </button>
              ))}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>
              <Btn
                kind="plain"
                sm
                onClick={() => {
                  if (segConfirm('seg-restart', 'להתחיל את הסגולה מחדש ' + recurStartLabel + '? התזכורות הנוכחיות יוחלפו בחדשות.')) restartSegula(sp.id, recurStart, 'זיווג');
                }}
              >
                {segArmed === 'seg-restart' ? '🔄 לחצו שוב לאישור' : '🔄 התחלה מחדש ' + recurStartLabel}
              </Btn>
              <Btn
                kind="danger"
                sm
                onClick={() => {
                  if (segConfirm('seg-cancel', 'לבטל את הסגולה? התזכורות יוסרו מהיומן ומקשר-הבא.')) cancelSegula(sp.id);
                }}
              >
                {segArmed === 'seg-cancel' ? '✖ לחצו שוב לאישור' : '✖ ביטול הסגולה'}
              </Btn>
            </div>
          </div>
        )}
        {segulaOn && !segula?.active && (
          <div style={{ marginTop: 8, paddingTop: 8, borderTop: '1px solid var(--line)' }}>
            {segula?.lastEnd ? (
              <div style={{ fontSize: 12, color: 'var(--ink-faint)', marginBottom: 4 }}>
                {'🕯 סגולה קודמת הסתיימה ב-' + fmtDate(segula.lastEnd) + ' · ' + segula.done + '/' + segula.total + ' תזכורות בוצעו'}
              </div>
            ) : null}
            {/* בקשת-בעלים 9.9 "כפתור 40 יום עדיין לא קיים מצידי — כפתור ענק שיראו אותו":
                 יצא מסעיף קשר-הבא (היה תלוי ב-supporters.nextdate) לראש-הכרטיס, ברוחב מלא. */}
            {recurMode === 'segula' && (
            <button
              type="button"
              className="btn primary"
              onClick={() => seedSegulaReminders(sp.id, recurStart, 'זיווג')}
              style={{ width: '100%', minHeight: 64, fontSize: 20, fontWeight: 800, borderRadius: 14, letterSpacing: 0.2 }}
            >
              {'🕯 40 ימים — התחלת סגולה לזיווג ' + recurStartLabel}
            </button>
            )}
            {recurMode === 'segula' && (
            <div style={{ fontSize: 12, color: 'var(--ink-faint)', marginTop: 4 }}>
              {'זריעת ' + SEGULA_OFFSETS.length + ' תזכורות-סגולה לזיווג ' + recurStartLabel + ' (ימים 1·7·21·35·40) — מחושב לבד, נכנס לקשר-הבא וללוח.'}
            </div>
            )}
          </div>
        )}
        </div>
      ) },

      /* פס ציון משוקלל */
      { id: 'score', label: 'ציון משוקלל', visible: rfmOn, wide: true, node: (
        <div
          className="card"
          style={{ background: tier.bg, color: tier.c, fontSize: 13.5, fontWeight: 600, padding: '10px 16px' }}
        >
          ציון משוקלל: {score}/1000 · דרגת {tier.label} — משוקלל לפי טריות (R), תדירות (F) וסכום (M)
        </div>
      ) },

        /* פרטי קשר */
        { id: 'details', label: 'פרטי ' + termOf(config, 'entity.supporter', 'התומך/ת'), visible: true, node: (
        <div className="card">
          <h3 style={{ fontSize: 15, marginBottom: 8 }}>{'פרטי ' + termOf(config, 'entity.supporter', 'התומך/ת')}</h3>
          {/* INTEGRATIONS — פעולות-הרחבה: 💬 וואטסאפ · 💳 עמוד-תרומה · 🤖 מכתב-תודה */}
          {(telephonyOn(config) || integrationOn(config, 'whatsapp') || integrationOn(config, 'payments') || aiReady || smsReady) && (
            <div style={{ textAlign: 'left', marginBottom: 2, display: 'flex', gap: 8, justifyContent: 'flex-end', alignItems: 'center' }}>
              {aiReady && (
                <Btn sm onClick={() => void draftThanks()} title="טיוטת מכתב-תודה אישי (עוזר-AI)">
                  🤖 מכתב תודה
                </Btn>
              )}
              {donateHref && (
                // היה אמוג׳י-💳 בודד (בלי תווית ובלי aria-label) — נעלם-הפשר במגע
                // וחריג לאחיו (🤖 מכתב תודה / 📱 SMS) שנושאים טקסט. עכשיו תווית גלויה
                // + aria-label, בסגנון-צ׳יפ אחיד. אותו href/target — אפס שינוי-התנהגות.
                <a
                  href={donateHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="chip"
                  title="עמוד-התרומה של הארגון — קישור לתשלום מקוון"
                  aria-label="פתיחת עמוד-התרומה של הארגון"
                  style={{ textDecoration: 'none' }}
                >
                  {payLbl?.ned ?? '💳 עמוד תרומה'}
                </a>
              )}
              {solaDonateHref && (
                <a
                  href={solaDonateHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="chip"
                  title="עמוד-התשלום בסולה — קישור לתשלום מקוון (נקלט אוטומטית בתשלומים-הנכנסים)"
                  aria-label="פתיחת עמוד-התשלום בסולה"
                  style={{ textDecoration: 'none' }}
                >
                  {payLbl?.sola ?? '💳 סולה'}
                </a>
              )}
              {smsReady && (
                <Btn sm onClick={() => setSmsOpen(true)} title="שליחת SMS דרך תור-הענן (דורש שרת-הרחבות פרוס)">
                  📱 SMS
                </Btn>
              )}
              {mailReady && (
                <Btn sm onClick={() => setMailOpen(true)} title="שליחת מייל דרך תור-הענן (דורש SMTP מוגדר בהרחבות)">
                  📧 מייל
                </Btn>
              )}
              {telephonyOn(config) && sp.phone && <CallBtn phone={sp.phone} title={'חיוג ל' + sp.name} />}
              {integrationOn(config, 'whatsapp') && sp.phone && <WaBtn phone={sp.phone} title={'וואטסאפ ל' + sp.name} />}
            </div>
          )}
          <InfoRow k="טלפון" v={sp.phone || '—'} ltr />
          {/* טלפונים נוספים (ריבוי-טלפונים) — כל אחד עם תווית, הערה "ממי זה", סיווג ישראל/חו"ל, וכפתורי חיוג/וואטסאפ */}
          {(sp.phones ?? []).length > 0 && (
            <div style={{ margin: '2px 0 6px', display: 'flex', flexDirection: 'column', gap: 5 }}>
              {allSupPhones(sp).filter((r) => !r.primary).map((r, i) => (
                <div key={i} style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 6, fontSize: 13 }}>
                  <span dir="ltr" style={{ fontWeight: 600 }}>{r.num}</span>
                  {r.label && <span style={{ color: 'var(--ink-faint, #8a8378)' }}>· {r.label}</span>}
                  {r.note && <span style={{ color: 'var(--ink-faint, #8a8378)' }}>({r.note})</span>}
                  <span style={{ fontSize: 11, color: r.region === 'intl' ? '#a5651a' : '#2f7d52', fontWeight: 700 }}>{r.region === 'intl' ? '🌍 חו"ל' : '🇮🇱 ישראל'}</span>
                  {telephonyOn(config) && <CallBtn phone={r.num} title={'חיוג ל' + sp.name} />}
                  {integrationOn(config, 'whatsapp') && (r.wa || r.region !== 'intl') && <WaBtn phone={r.num} title={'וואטסאפ ל' + sp.name} />}
                </div>
              ))}
            </div>
          )}
          <InfoRow k="אימייל" v={sp.email || '—'} ltr />
          <InfoRow k="כתובת" v={sp.address || '—'} />
          <InfoRow k='ת"ז' v={sp.idNum || '—'} ltr />
          <InfoRow k="קטגוריה" v={sp.cat || '—'} />
          <InfoRow k={'ייעוד ' + termOf(config, 'entity.donation', 'התרומה')} v={sp.forWho || '—'} />
          {sp.notes && <InfoRow k="הערות" v={sp.notes} />}
        </div>
        ) },

        /* 🔁 הוראת-קבע הועברה לתחתית הכרטיס (בקשת-בעלים 30.8: "הוראת קבע תוריד למטה") */

        /* 📅 חיובים-מתוכננים (בקשת-בעלים 25.8): פריסת-תשלומים עתידית בלי-קבלה
             עד שהחיוב באמת יורד. opt-in supporters.plannedcharges. */
        { id: 'planned', label: 'חיובים-מתוכננים 📅', visible: plannedOn, node: <PlannedChargesSection supporter={sp} /> },

        /* קשר הבא */
        { id: 'next', label: 'קשר הבא 🎯', visible: nextOn, node: (
          <div className="card">
            <h3 style={{ fontSize: 15, marginBottom: 8 }}>קשר הבא 🎯</h3>
            <Field label="תאריך יעד ליצירת קשר">
              <HebDateInput value={sp.nextDate || ''} onChange={setNextDate} />
            </Field>
            <Field label="על מה לדבר בפעם הבאה (תזכורת)">
              <textarea
                value={nextNoteDraft}
                onChange={(e) => {
                  setNextNoteDraft(e.currentTarget.value);
                  if (nextSaved) setNextSaved(false);
                }}
                onBlur={() => saveNextNote()}
                rows={4}
                placeholder="למשל: לעדכן על הקבלה · לבקש חידוש הו״ק · לברר כתובת"
                style={{ width: '100%', resize: 'vertical', minHeight: 88 }}
              />
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 6 }}>
                <Btn kind="primary" onClick={() => saveNextNote(true)}>💾 שמירה</Btn>
                {nextSaved && (
                  <span style={{ color: 'var(--green)', fontWeight: 600, fontSize: 13 }}>נשמר ✓</span>
                )}
              </div>
            </Field>
            {sp.nextDate ? (
              <div style={{ fontSize: 13, color: sp.nextDate < isoToday() ? 'var(--red)' : 'var(--ink-soft)' }}>
                {sp.nextDate < isoToday()
                  ? // קוהרנטיות ווידג'ט↔יעד (20.8): אותה שפת-"באיחור" כמו בווידג'ט אנשי-הקשר בבית
                    `⏰ באיחור ${Math.max(1, Math.round((new Date(isoToday() + 'T12:00:00').getTime() - new Date(sp.nextDate + 'T12:00:00').getTime()) / 86400000))} ימים — הגיע הזמן להתקשר`
                  : sp.nextDate === isoToday()
                    ? '🔔 היעד היום — הגיע הזמן להתקשר'
                    : hebDateFull(sp.nextDate)}
                {sp.nextEventId && events.some((e) => e.id === sp.nextEventId)
                  ? ' · תזכורת 📞 מקושרת בלוח השנה'
                  : ''}
                {sp.nextNote ? <div style={{ marginTop: 2 }}>📝 {sp.nextNote}</div> : null}
              </div>
            ) : (
              <div style={{ fontSize: 12.5, color: 'var(--ink-faint)' }}>
                קביעת תאריך תציע להוסיף תזכורת שיחה ללוח השנה
              </div>
            )}
          </div>
        ) },

      /* היסטוריית תרומות — הועלתה לראש הכרטיס (בקשת-בעלים 30.8:
          "תתן לי את כל התרומות במקום שעכשיו הוראות-קבע") */
      { id: 'history', label: 'כל ה' + termOf(config, 'entity.donations', 'תרומות'), visible: true, wide: true, node: (
      <div className="card" style={{ padding: 0 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 16px' }}>
          <h3 style={{ fontSize: 15 }}>
            {'כל ה' + termOf(config, 'entity.donations', 'תרומות') + ' — מתי וכמה'} ({donRows.length})
          </h3>
          {/* 🐛 FLAGMAX: הכפתור-התאום בכותרת מגודר canIssue (רק מנפיק-קבלות) —
              זה נשכח ונחשף גם לעובד/ת; אותו תנאי בדיוק. */}
          {canIssue && (
            <Btn sm onClick={() => setDonOpen(true)}>
              ➕ רישום {termOf(config, 'entity.donation', 'תרומה')}
            </Btn>
          )}
        </div>
        <LastDonationLine rows={donRows} />
        {cloudReady && integrationOn(config, 'payments') && <CardPendingCharges supporter={sp} />}
        {donRows.length === 0 ? (
          <Empty>{'עדיין אין ' + termOf(config, 'entity.donations', 'תרומות') + ' מתועדות — רשמו עם "➕ רישום ' + termOf(config, 'entity.donation', 'תרומה') + '"'}</Empty>
        ) : (
          <div style={{ overflowX: 'auto', overflowY: 'hidden' }}>
            <table className="table">
              <thead>
                <tr>
                  <th>תאריך</th>
                  <th>תאריך עברי</th>
                  <th>סכום</th>
                  <th>קטגוריה</th>
                  <th>{histOn ? 'מקור' : 'קבלה'}</th>
                  <th aria-hidden />
                </tr>
              </thead>
              <tbody>
                {/* P3 פריט 11: קיטום תצוגה ל-60 (slice בלבד — הנתונים נשמרים);
                    לחיצה על שורה מסמנת את יומה בלוח האישי (כמו בלגאסי) */}
                {donRows.slice(0, 60).map((r, i) => (
                  <tr
                    key={r.rid ?? r.src + '|' + r.date + '|' + i}
                    onClick={() => setCalFocus(r.date)}
                    title="סימון היום בלוח התרומות האישי"
                    style={{ cursor: 'pointer' }}
                  >
                    <td>{fmtDate(r.date)}</td>
                    <td>{hebDateFull(r.date)}</td>
                    <td style={{ fontWeight: 700 }}>
                      {r.cur === '' ? '—' : (r.cur === '$' ? '$' : '₪') + r.amount.toLocaleString('he-IL')}
                    </td>
                    <td>{(r.rid && dsp.donations.find((d) => d.rid === r.rid)?.cat) || '—'}</td>
                    <td style={{ direction: 'ltr', textAlign: 'right', color: 'var(--ink-faint)' }}>
                      {histOn || !r.rid ? r.src : r.rid}
                    </td>
                    {/* 🧾 הורדה חוזרת פר-תרומה (P3, לגאסי supReceipt) — רק לתרומות עם קבלה.
                        היו אמוג׳י-בלבד (🧾/📧) עם title בלבד — נעלם-הפשר במגע. עכשיו תווית
                        גלויה בכל כפתור (הטקסט = השם-הנגיש). אותם handlers — אפס שינוי-התנהגות. */}
                    <td onClick={(e) => e.stopPropagation()} style={{ whiteSpace: 'nowrap' }}>
                      {r.rid && receiptsOn ? (
                        <>
                          <Btn sm onClick={() => redownloadReceipt(r.rid!)} title={'הורדה חוזרת של קבלה ' + r.rid}>
                            🧾 הורדה
                          </Btn>
                          {mailReady && (
                            <Btn sm onClick={() => void mailReceipt(r.rid!)} disabled={mailRcptBusy} title={'שליחת קבלה ' + r.rid + ' למייל ' + termOf(config, 'entity.supporter', 'התורם')}>
                              📧 מייל
                            </Btn>
                          )}
                        </>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {donRows.length > 60 && (
              <div style={{ fontSize: 12, color: 'var(--ink-faint)', padding: '6px 2px' }}>
                {'מוצגות 60 מתוך ' + donRows.length + ' — הכול נשמר וזמין בייצוא ובדוח המותאם'}
              </div>
            )}
          </div>
        )}
      </div>
      ) },

      /* גלריית-תמונות מקומית (opt-in supporters.photos) */
      { id: 'photos', label: 'גלריית-תמונות 📷', visible: photosOn, wide: true, node: (
        <div className="card">
          <SupporterPhotos supporter={sp} />
        </div>
      ) },

      /* מעקב טיפול רב-שלבי */
      { id: 'prayer', label: 'שמות לתפילה 🙏', visible: prayerOn, wide: true, node: <PrayerNames supporter={sp} /> },
      { id: 'ayin', label: 'מעקב טיפול 🗂', visible: ayinOn, wide: true, node: <AyinCard supporter={sp} /> },

      /* לוח-חודש של תרומות (feature: supporters.doncal) */
      { id: 'doncal', label: termOf(config, 'entity.donations', 'תרומות') + ' לפי חודש 🗓', visible: featureOn(config, 'supporters.doncal') && dsp.donations.length > 0, wide: true, node: (
        <div className="card">
          <h3 style={{ fontSize: 15, marginBottom: 10 }}>
            🗓 {termOf(config, 'entity.donations', 'תרומות')} לפי חודש
          </h3>
          <DonationCalendar supporter={dsp} focusIso={calFocus ?? undefined} />
        </div>
      ) },

      /* 🔁 הוראת קבע — למטה (בקשת-בעלים 30.8: "הוראת קבע תוריד למטה") */
      { id: 'hok', label: 'הוראת קבע 🔁', visible: hokOn, wide: true, node: (
        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
            <h3 style={{ fontSize: 15 }}>הוראת קבע 🔁</h3>
            {/* חיווי מקושר-נדרים — extId נקלט לשיוך אך לא הוצג עד היום */}
            {sp.extId && (
              <span style={chipStyle('#e8f0fb', '#1d4ed8')} title={'מזהה-נדרים (ToremId): ' + sp.extId}>
                🔗 מקושר-נדרים
              </span>
            )}
            <div style={{ flex: 1 }} />
            <Btn sm onClick={() => setHokOpen(true)}>{sp.hok ? '✏️ עריכה' : '➕ הגדרה'}</Btn>
          </div>
          {sp.hok ? (
            <>
              <div style={{ fontSize: 13.5 }}>
                {(sp.hok.cur === '$' ? '$' : '₪') + sp.hok.amount.toLocaleString('he-IL') +
                  ' · יום ' + sp.hok.day + ' בחודש · ' + hokMethodLabel(sp.hok.method) +
                  (sp.hok.startedAt ? ' · מאז ' + fmtDate(sp.hok.startedAt) : '') +
                  (sp.hok.active ? '' : ' · ⏸ מושהית')}
              </div>
              {sp.hok.note && <div style={{ fontSize: 12.5, color: 'var(--ink-faint)', marginTop: 2 }}>{sp.hok.note}</div>}
              {sp.hok.active && canIssue && (
                hokRecordedThisMonth(sp, isoToday()) ? (
                  <div style={{ fontSize: 12.5, color: 'var(--ink-faint)', marginTop: 6 }}>✓ חיוב-החודש נרשם</div>
                ) : (
                  <div style={{ marginTop: 8 }}>
                    <Btn sm kind="primary" onClick={recordHok} title="רישום תרומת-ההו״ק של החודש — קבלה בסדרה הרציפה">
                      🔁 רישום חיוב-החודש
                    </Btn>
                  </div>
                )
              )}
            </>
          ) : (
            <div style={{ fontSize: 12.5, color: 'var(--ink-faint)' }}>
              אין הוראת-קבע. ההגדרה כאן = מעקב ותזכורת-חודשית; החיוב עצמו מוגדר אצל הסליקה/הבנק.
            </div>
          )}
        </div>
      ) },
  ];
  const layoutOn = featureOn(config, 'supporters.cardlayout');
  const allIds = cardWidgets.map((w) => w.id);
  const byId = Object.fromEntries(cardWidgets.map((w) => [w.id, w]));
  const idsKey = allIds.join('|');
  // eslint-disable-next-line react-hooks/exhaustive-deps -- idsKey מייצג את allIds (קבוע לכל רינדור)
  const savedLayout = useMemo(() => sanitizeIds(supCardLayout, allIds, allIds, { fallbackIfEmpty: true }), [supCardLayout, idsKey]);
  const isVisible = (id: string) => !!byId[id]?.visible;
  const shownIds = (layoutEdit ? layoutDraft : savedLayout).filter(isVisible);
  const hiddenIds = allIds.filter((id) => isVisible(id) && !shownIds.includes(id));
  const startLayoutEdit = () => {
    setLayoutDraft(savedLayout.filter(isVisible));
    setLayoutEdit(true);
  };
  const saveLayout = () => {
    const supCardLayoutNext = persistLayout(layoutDraft, savedLayout, isVisible, allIds.filter(isVisible));
    setDb((cur) => ({ ui: { ...cur.ui, supCardLayout: supCardLayoutNext } }));
    setLayoutEdit(false);
    toast('סידור הכרטיס נשמר ✓');
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14, paddingBottom: 60 }}>
      {/* כותרת הכרטיס */}
      <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap' }}>
        <div
          aria-hidden
          style={{
            width: 52,
            height: 52,
            borderRadius: 99,
            background: 'var(--dark)',
            color: 'var(--amber)',
            fontWeight: 800,
            fontSize: 22,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            flex: 'none',
          }}
        >
          {sp.name ? sp.name[0] : '💛'}
        </div>
        <div style={{ flex: 1, minWidth: 200 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <span style={{ fontWeight: 800, fontSize: 19 }}>{sp.name}</span>
            {rfmOn && (
              <span style={chipStyle(tier.bg, tier.c)} title={'ציון משוקלל (R·F·M): ' + score}>
                {tier.label}
              </span>
            )}
          </div>
          <div style={{ fontSize: 13.5, color: 'var(--ink-soft)', marginTop: 2 }}>{statsLine}</div>
          {/* 📞 מונה-שיחות עמיד (23.8, "גם אצל המנהל") — אותו יומן Supporter.calls
              כמו בחייגן; נראה לכל מי שפותח את הכרטיס, גם בלי קמפיין פעיל */}
          {(() => {
            const cst = callStats(sp.calls);
            return (
              <div
                style={{ fontSize: 12.5, color: cst.total ? 'var(--ink-soft)' : 'var(--ink-faint)', marginTop: 2 }}
                title={cst.total ? 'שיחות שנרשמו מהחייגן (כל הקמפיינים)' : 'טרם נרשמה שיחה מהחייגן'}
              >
                {cst.total === 0 && <>📞 טרם התקשרו (החייגן רושם כל שיחה)</>}
                {cst.total === 1 && <>📞 התקשרו פעם אחת · {fmtDate(cst.last)}</>}
                {cst.total > 1 && <>📞 התקשרו {cst.total} פעמים · אחרונה {fmtDate(cst.last)}{cst.noanswer > 0 && <> · 📵 {cst.noanswer} ללא-מענה</>}</>}
              </div>
            );
          })()}
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {canIssue && (
            <Btn kind="primary" onClick={() => setDonOpen(true)}>
              ➕ רישום {termOf(config, 'entity.donation', 'תרומה')}
            </Btn>
          )}
          {/* ROADMAP-100 ‏#4: דוח-שנתי-לתורם — ריכוז תרומות שנת-המס (לא קבלה!) */}
          {featureOn(config, 'supporters.annualreport') && donationYears(dsp.donations).length > 0 && (
            <Btn
              onClick={() => {
                const year = donationYears(dsp.donations)[0];
                const ok = downloadAnnualReport(
                  'annual-' + year + '-' + sp.name.replace(/\s+/g, '_') + '.txt',
                  annualReportLines({
                    orgName: config.orgName || useApp.getState().db.orgName,
                    orgTaxId: config.orgTaxId,
                    supporterName: sp.name,
                    payerId: sp.idNum,
                    year,
                    donations: dsp.donations,
                    // TP-15: מונחי-הארגון לכותרות-הדוח (חבילות מסחריות); ברירת-המחדל ביט-זהה ('תרומות' / 'התורם/ת')
                    terms: {
                      donations: termOf(config, 'entity.donations', 'תרומות'),
                      supporter: 'ה' + termOf(config, 'entity.supporter', 'תורם/ת'),
                    },
                  }),
                );
                if (ok) toast('📄 דוח שנת ' + year + ' ירד'); // 🔒 false = סירוב-דמו — בלי "ירד" אחרי הודעת-הדמו
              }}
              title="ריכוז כל תרומות השנה האחרונה — לתורם/רו״ח (הקבלות המקוריות מצוינות בכל שורה)"
            >
              📄 דוח שנתי
            </Btn>
          )}
          {featureOn(config, 'supporters.thankyou') && (
            <Btn onClick={thankYouCall} title="תזכורת טלפון לתודה — נכנסת ללוח השנה">
              📞 תודה
            </Btn>
          )}
          <Btn onClick={() => setEditOpen(true)}>✎ עריכה</Btn>
          {canDeleteSupporter && (
            <Btn kind="danger" onClick={onDelete}>
              {armDelete ? 'לאשר מחיקה סופית?' : '🗑 מחיקה'}
            </Btn>
          )}
        </div>
      </div>
      {layoutOn && !layoutEdit && (
        <div style={{ textAlign: 'left' }}>
          <Btn sm onClick={startLayoutEdit} title="סידור הקוביות בכרטיס — חצים, הסתרה, איפוס; נשמר לארגון">
            ✎ סידור הכרטיס
          </Btn>
        </div>
      )}
      {layoutOn && layoutEdit && (
        <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', padding: '10px 14px' }}>
          <strong style={{ fontSize: 13.5 }}>✎ סידור הכרטיס</strong>
          <span style={{ fontSize: 12.5, color: 'var(--ink-soft)' }}>חצים ▲▼ להזזה · ✕ להסתרה · «+» להחזרה</span>
          <span style={{ flex: 1 }} />
          <Btn sm onClick={() => setLayoutDraft(allIds.filter(isVisible))}>איפוס לברירת-המחדל</Btn>
          <Btn sm onClick={() => setLayoutEdit(false)}>ביטול</Btn>
          <Btn sm kind="primary" onClick={saveLayout}>שמירה ✓</Btn>
        </div>
      )}
      {/* 6.10 — כלל 16.9: דגל שמסתיר יכולת אומר זאת על המסך (לא העלמה שקטה). מוצג רק כשהדגל false מפורש. */}
      {!segulaOn && (
        <div className="card" style={{ padding: '8px 12px', fontSize: 12.5, color: 'var(--ink-faint)' }}>
          🕯 "40 ימים" כבוי בהגדרות-הארגון הזה (דגל <code dir="ltr">supporters.segula</code>) — המנהל/ת מדליק/ה בלוח-הבקרה ← דגלים ← תורמים.
        </div>
      )}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 14 }}>
        {shownIds.map((id, i) => {
          const w = byId[id];
          return (
            <div key={id} style={w.wide ? { gridColumn: '1 / -1' } : undefined}>
              {layoutEdit && (
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4, fontSize: 12.5, color: 'var(--ink-soft)' }}>
                  <span style={{ flex: 1 }}>{w.label}</span>
                  <Btn sm disabled={i === 0} onClick={() => setLayoutDraft(shiftId(layoutDraft, id, -1))} title="הזזה למעלה">▲</Btn>
                  <Btn sm disabled={i === shownIds.length - 1} onClick={() => setLayoutDraft(shiftId(layoutDraft, id, 1))} title="הזזה למטה">▼</Btn>
                  <Btn sm onClick={() => setLayoutDraft(removeId(layoutDraft, id))} title="הסתרה (ניתן להחזיר)">✕</Btn>
                </div>
              )}
              {w.node}
            </div>
          );
        })}
        {layoutEdit && hiddenIds.length > 0 && (
          <div className="card" style={{ gridColumn: '1 / -1', borderStyle: 'dashed', display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
            <span style={{ fontSize: 12.5, color: 'var(--ink-soft)' }}>מוסתרים:</span>
            {hiddenIds.map((id) => (
              <Btn sm key={id} onClick={() => setLayoutDraft(addId(layoutDraft, id))} title="החזרה לכרטיס">
                + {byId[id].label}
              </Btn>
            ))}
          </div>
        )}
      </div>

      {editOpen && <SupporterForm supporter={sp} onClose={() => setEditOpen(false)} />}
      {donOpen && <DonationModal supporter={sp} onClose={() => setDonOpen(false)} />}
      {hokOpen && <HokModal supporter={sp} onClose={() => setHokOpen(false)} />}
      {smsOpen && (
        <Modal title={'📱 SMS אל ' + sp.name} onClose={() => setSmsOpen(false)}>
          <textarea
            value={smsText}
            onChange={(e) => setSmsText(e.target.value)}
            rows={4}
            maxLength={670}
            placeholder="תוכן ההודעה…"
            style={{ width: '100%', fontSize: 13.5, padding: 10, borderRadius: 10, border: '1px solid var(--line)', resize: 'vertical' }}
          />
          <div style={{ fontSize: 11.5, color: 'var(--ink-faint)', marginTop: 4 }}>
            נשלח אל {sp.phone} דרך תור-הענן (שרת-ההרחבות שולח תוך דקה).
          </div>
          <div className="modal-actions">
            <Btn kind="primary" onClick={() => void sendSms()} disabled={smsBusy}>
              {smsBusy ? 'שולח…' : 'שליחה לתור'}
            </Btn>
            <Btn onClick={() => setSmsOpen(false)}>ביטול</Btn>
          </div>
        </Modal>
      )}
      {mailOpen && (
        <Modal title={'📧 מייל אל ' + sp.name} onClose={() => setMailOpen(false)}>
          <input
            type="text"
            value={mailSubject}
            onChange={(e) => setMailSubject(e.target.value)}
            placeholder="נושא-המייל…"
            maxLength={200}
            style={{ width: '100%', fontSize: 13.5, padding: 10, borderRadius: 10, border: '1px solid var(--line)', marginBottom: 8 }}
          />
          <textarea
            value={mailBody}
            onChange={(e) => setMailBody(e.target.value)}
            rows={8}
            maxLength={10000}
            placeholder="תוכן המייל…"
            style={{ width: '100%', fontSize: 13.5, padding: 10, borderRadius: 10, border: '1px solid var(--line)', resize: 'vertical' }}
          />
          <div style={{ fontSize: 11.5, color: 'var(--ink-faint)', marginTop: 4 }}>
            נשלח אל <span dir="ltr">{sp.email}</span> דרך תור-הענן (שרת-ההרחבות שולח מיד).
          </div>
          <div className="modal-actions">
            <Btn kind="primary" onClick={() => void sendMail()} disabled={mailBusy}>
              {mailBusy ? 'שולח…' : 'שליחה לתור'}
            </Btn>
            <Btn onClick={() => setMailOpen(false)}>ביטול</Btn>
          </div>
        </Modal>
      )}
      {aiOpen && (
        <Modal title={'🤖 מכתב תודה — ' + sp.name} onClose={() => setAiOpen(false)}>
          {aiBusy ? (
            <div className="empty">מנסח טיוטה…</div>
          ) : (
            <>
              <textarea
                value={aiDraft}
                onChange={(e) => setAiDraft(e.target.value)}
                rows={8}
                style={{ width: '100%', fontSize: 13.5, padding: 10, borderRadius: 10, border: '1px solid var(--line)', resize: 'vertical' }}
              />
              <div style={{ fontSize: 11.5, color: 'var(--ink-faint)', marginTop: 4 }}>
                טיוטה בלבד — ערכו לפני שליחה. הטקסט לא נשמר במערכת.
              </div>
              <div className="modal-actions">
                <Btn
                  kind="primary"
                  onClick={() => {
                    if (!guardDemo()) return; // 🔒 העתקה=הוצאת-מידע — נחסמת בדמו בלבד (22.10.2026)
                    void navigator.clipboard
                      ?.writeText(aiDraft)
                      .then(() => toast('המכתב הועתק — הדביקו בוואטסאפ/מייל'))
                      .catch(() => toast('העתקה נכשלה — סמנו והעתיקו ידנית'));
                  }}
                >
                  📋 העתקה
                </Btn>
                <Btn onClick={() => void draftThanks()}>🔄 נסח מחדש</Btn>
                <Btn onClick={() => setAiOpen(false)}>סגירה</Btn>
              </div>
            </>
          )}
        </Modal>
      )}

      {/* פריט ג' (19.8): כפתור-חזרה מרחף קבוע בתחתית — רכיב משותף */}
      <StickyBackBar onBack={props.onBack} label={'→ כל ' + termOf(config, 'nav.supporters', 'התומכים')} />
    </div>
  );
}

/** 🔁 מודאל הגדרת/עריכת הוראת-קבע — ההגדרה בלבד; הרישום דרך recordHok (קבלה רציפה). */
function HokModal(props: { supporter: Supporter; onClose: () => void }) {
  const sp = props.supporter;
  const upsertSupporter = useApp((s) => s.upsertSupporter);
  const toast = useApp((s) => s.toast);
  const config = useApp((s) => s.config);
  const multiCurOn = featureOn(config, 'supporters.multicur');
  const [amount, setAmount] = useState(sp.hok ? String(sp.hok.amount) : '');
  const [cur, setCur] = useState<'₪' | '$'>(sp.hok?.cur ?? '₪');
  const [day, setDay] = useState(String(sp.hok?.day ?? 1));
  const [method, setMethod] = useState(sp.hok?.method ?? 'bank');
  const [note, setNote] = useState(sp.hok?.note ?? '');
  const [active, setActive] = useState(sp.hok?.active ?? true);
  const [error, setError] = useState('');

  function save() {
    const amt = Math.round(Number(amount) * 100) / 100;
    const d = Math.round(Number(day));
    if (!amount.trim() || !isFinite(amt) || amt <= 0) return setError('הקלידו סכום חודשי תקין');
    if (!isFinite(d) || d < 1 || d > 28) return setError('יום-החיוב: 1 עד 28 (קיים בכל חודש)');
    upsertSupporter({
      ...sp,
      hok: {
        amount: amt,
        cur,
        day: d,
        method,
        note: note.trim(),
        active,
        startedAt: sp.hok?.startedAt || isoToday(),
      },
    });
    toast(active ? '🔁 הוראת-הקבע נשמרה' : '⏸ הוראת-הקבע הושהתה');
    props.onClose();
  }

  function remove() {
    const { hok: _drop, ...rest } = sp;
    upsertSupporter(rest as Supporter);
    toast('הוראת-הקבע הוסרה');
    props.onClose();
  }

  return (
    <Modal title={'הוראת קבע 🔁 — ' + sp.name} onClose={props.onClose}>
      <FormError error={error} />
      <div className="form-grid">
        <Field label="סכום חודשי">
          <TextInput value={amount} onChange={setAmount} type="number" dir="ltr" placeholder="180" />
        </Field>
        {multiCurOn && (
          <Field label="מטבע">
            <Select
              value={cur}
              onChange={(v) => setCur(v === '$' ? '$' : '₪')}
              options={[
                { value: '₪', label: '₪ שקל' },
                { value: '$', label: '$ דולר' },
              ]}
            />
          </Field>
        )}
        <Field label="יום בחודש (1–28)">
          <TextInput value={day} onChange={setDay} type="number" dir="ltr" placeholder="10" />
        </Field>
        <Field label="אמצעי">
          <Select
            value={method}
            onChange={setMethod}
            options={[
              { value: 'bank', label: 'הו"ק בנקאית' },
              { value: 'card', label: 'אשראי בסליקה' },
              { value: 'cash', label: 'מזומן חודשי' },
              { value: 'other', label: 'אחר' },
            ]}
          />
        </Field>
        <Field label="הערה (אופציונלי)">
          <TextInput value={note} onChange={setNote} placeholder="למשל: לזכות פלוני" />
        </Field>
      </div>
      <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13.5, margin: '8px 0' }}>
        <input type="checkbox" checked={active} onChange={(e) => setActive(e.target.checked)} />
        פעילה (תופיע בתזכורת-החודשית)
      </label>
      <div style={{ fontSize: 12, color: 'var(--ink-faint)', marginBottom: 8 }}>
        ההגדרה כאן = מעקב ותזכורות; החיוב-בפועל מוגדר אצל חברת-הסליקה או בבנק.
      </div>
      <div className="modal-actions">
        <Btn kind="primary" onClick={save}>שמירה</Btn>
        {sp.hok && <Btn kind="danger" onClick={remove}>🗑 הסרה</Btn>}
        <Btn onClick={props.onClose}>ביטול</Btn>
      </div>
    </Modal>
  );
}
