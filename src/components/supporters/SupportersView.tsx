/**
 * משפחות תומכות (תורמים) — חיפוש מנורמל, סינון קטגוריה ודרגות RFM,
 * טבלה עם מיון תלת-מצבי (עולה/יורד/כבוי), טופס תומכ/ת וכרטיס מפורט.
 */
import { memo, useCallback, useDeferredValue, useEffect, useMemo, useState } from 'react';
import { IncMoreCard, IncMoreRow, incSlice, useIncCap } from '../incremental';
import type { Supporter } from '../../types/domain';
import { useApp } from '../../store/useApp';
import { useListScrollRestore } from '../../lib/scrollMemory';
import { useRemembered } from '../../lib/filterMemory';
import { useDbWatch } from '../../store/dbWatch';
import { featureOn, integrationOn, integrationSetting, isAdminUser, safeHttpsUrl, telephonyOn, termOf } from '../../lib/config';
import { DialerModal } from '../dialer/DialerModal';
import { WaBtn } from '../WaBtn';
import { DialLink } from '../DialLink';
import { isDemoSession } from '../../lib/demoLock';
import { IncomingPaymentsModal } from './IncomingPayments';
import { requestSettingsSection } from '../settings/lib';
import { annualAllLines, downloadAnnualReport } from '../../lib/annualReport';
import { hebDateFull } from '../../lib/hebrew';
import { ayinAllRows, ayinDailyRows, ayinActive,
  ayinOnBoard, eyesTotal, featLabel, itemLabel, stageLabel, unitLabel } from '../../lib/ayin';
import { downloadCsv } from '../../lib/csvx';
import { printHtmlDoc } from '../../lib/printDoc';
import { prayerDocHtml, prayerGroups } from './prayer';
import { ActionsMenu, Btn, Chip, Empty, Modal, PageHead, Select, TextInput } from '../ui';
import { buildSupporterStats, chipStyle, donationYearsFromStats, filterSupporterList, fmtDate, hokDue, hokRecordedThisMonth, isoToday, sortSupporterList, statOf, sup12m, supAvgDon, supCount, LAST_BUCKETS, type LastBucket, supScoreBins, supTier, type SupSortKey, type SupStats, supporterVisibleForDesignations, totalLabelOf, visibleSupportersForDesignations, TIER_ORDER } from './lib';
import type { OrgConfig } from '../../types/config';
import { SupporterForm } from './SupporterForm';
import { SupporterDetail } from './SupporterDetail';
import { SupporterCard } from './SupporterCard';
import { SupportersCockpit } from './SupportersCockpit';
import { OneFlow } from './OneFlow';
import { atRiskIdSet, matchSegment, SEGMENTS, takeSupportersSegment, type SegmentKey } from './segments';

import { SupportersIntel } from './SupportersIntel';
import { SupportersGalaxy } from './SupportersGalaxy';
import { SupportersUniverse3D } from './SupportersUniverse3D';
import { WarehouseBoard } from './WarehouseBoard';
import { SupportersKpiStrip } from './SupportersKpiStrip';
import { SupportersViewSwitcher } from './SupportersViewSwitcher';
import { CommandPalette } from './CommandPalette';
import type { Command } from './commands';
import { AyinBoard, AyinDueBadge } from './AyinBoard';
import { AyinNamesBoard } from './AyinNamesBoard';
import { OrgDonationCalendar } from './DonationCalendar';
import { SupDedupModal } from './SupDedupModal';
import { NameSplitModal } from './NameSplitModal';
import { HokBulkModal } from './HokBulkModal';
import { findSupporterDupGroups } from '../../lib/dedup';
import { bulkMailRecipients, bulkWaRecipients } from '../../lib/bulkContact';
import { waLink } from '../../lib/wa';
import { CustomExport } from '../reports/CustomExport';

type SortKey = SupSortKey;

const HEAD: { key: SortKey; label: string }[] = [
  { key: 'name', label: 'תומכ/ת' },
  // 🪪 שם-משפחה (13.10) — עמודה ממוינת+מסוננת; מוצגת רק כש-supporters.lastname דלוק
  { key: 'lastName', label: 'שם משפחה' },
  { key: 'cat', label: 'קטגוריה' },
  { key: 'phone', label: 'טלפון' },
  { key: 'email', label: 'אימייל' },
  { key: 'count', label: 'תרומות' },
  { key: 'ils', label: 'סה"כ ₪' },
  { key: 'usd', label: 'סה"כ $' },
  { key: 'last', label: 'תרומה אחרונה' },
  { key: 'nextDate', label: 'קשר הבא' },
  { key: 'score', label: 'ציון RFM' },
  { key: 'stage', label: 'שלב טיפול' },
  { key: 'eyes', label: 'כמות' },
  // "שולם" ברמת התיק (P3 פריט 14; paid במודל מ-P0.4)
  { key: 'paid', label: 'שולם' },
];

/** צ'יפ דרגת RFM (זהב/כסף/ארד/רדומה) עם הציון בכלי-עזר. */
function TierChip(props: { score: number }) {
  const score = props.score;
  const tier = supTier(score);
  return (
    <span style={chipStyle(tier.bg, tier.c)} title={'ציון משוקלל (R·F·M): ' + score + '/1000'}>
      {tier.label}
    </span>
  );
}

/* ── ⚡ ביצועים (12.10.2026) — שורות ממומואיזות ─────────────────────────────────
   השורות היו closures-אינליין שקראו לכל שורה supLast×4, supIls×2, supUsd×2, supCount,
   totalLabel, supScore×2 (כולל TierChip) ו-hebDateFull(supLast(sp)) לכותרת-ריחוף —
   ומצוירות מחדש בכל אחד מ-2–4 הרינדורים של כל הקשה (16k תורמים: הקשה 1.1–1.4 שנ׳).
   עכשיו: רכיב memo שקורא מספרים מוכנים מ-SupStats; props פרימיטיביים + callbacks
   יציבים ⇒ הקשה שלא משנה שורה לא מציירת אותה מחדש. אותו DOM בדיוק. ──────────── */
interface RowProps {
  sp: Supporter;
  st: SupStats;
  checked: boolean;
  selMode: boolean;
  nextOn: boolean;
  rfmOn: boolean;
  ayinOn: boolean;
  lastNameOn: boolean;
  click2call: boolean;
  /** 🔒 דמו — קישור-החיוג בלי href (DialLink; מחושב פעם לרינדור, לא פר-שורה). */
  dialLocked: boolean;
  waOn: boolean;
  config: OrgConfig;
  today: string;
  onOpen: (id: string) => void;
  onToggle: (id: string) => void;
}

const SupporterRow = memo(function SupporterRow(props: RowProps) {
  const { sp, st, config, today, selMode, nextOn, rfmOn, ayinOn, lastNameOn } = props;
  return (
    <tr
      onClick={() => (selMode ? props.onToggle(sp.id) : props.onOpen(sp.id))}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          props.onOpen(sp.id);
        }
      }}
      tabIndex={0}
      style={{ cursor: 'pointer', background: selMode && props.checked ? 'var(--sel, #eef3ff)' : undefined }}
    >
      {selMode && (
        <td style={{ width: 34, textAlign: 'center' }}>
          <input type="checkbox" checked={props.checked} readOnly aria-label={'בחירת ' + sp.name} />
        </td>
      )}
      <td>
        <div style={{ fontWeight: 700 }}>{sp.name}</div>
        {(sp.cat || sp.forWho) && (
          <div style={{ fontSize: 12, color: 'var(--ink-faint)' }}>
            {[sp.cat, sp.forWho].filter(Boolean).join(' · ')}
          </div>
        )}
      </td>
      {lastNameOn && <td>{sp.lastName || '—'}</td>}
      <td>{sp.cat || '—'}</td>
      <td style={{ direction: 'ltr', textAlign: 'right' }}>{sp.phone || '—'}</td>
      <td style={{ direction: 'ltr', textAlign: 'right' }}>{sp.email || '—'}</td>
      <td title={'מתי וכמה בכל ' + termOf(config, 'entity.donation', 'תרומה') + ' — בכרטיס'}>{st.count}</td>
      <td>{st.ils ? '₪' + st.ils.toLocaleString('he-IL') : '—'}</td>
      <td>{st.usd ? '$' + st.usd.toLocaleString('he-IL') : '—'}</td>
      <td title={totalLabelOf(st.ils, st.usd) + (st.last ? ' · ' + hebDateFull(st.last) : '')}>
        {st.last ? fmtDate(st.last) : '—'}
      </td>
      {nextOn && (
        <td style={{ whiteSpace: 'nowrap' }}>
          {sp.nextDate ? (
            sp.nextDate <= today ? (
              <span style={{ color: 'var(--red)', fontWeight: 700 }}>🔔 יעד עבר</span>
            ) : (
              // התאריך העברי ראשי — הלועזי בשורת משנה (חובה אצל הקהל החרדי)
              <span title={fmtDate(sp.nextDate)}>
                🎯 {hebDateFull(sp.nextDate)}
                <span style={{ display: 'block', fontSize: 11, color: 'var(--ink-faint)' }}>
                  {fmtDate(sp.nextDate)}
                </span>
              </span>
            )
          ) : (
            '—'
          )}
        </td>
      )}
      {rfmOn && <td style={{ fontWeight: 700 }}>{st.score}</td>}
      {ayinOn && <td>{sp.ayin && ayinActive(sp.ayin) ? stageLabel(config, sp.ayin.stage) : '—'}</td>}
      {ayinOn && <td>{sp.ayin && eyesTotal(sp.ayin) ? eyesTotal(sp.ayin) : '—'}</td>}
      {ayinOn && <td>{sp.ayin?.paid ? '✓' : '—'}</td>}
      {rfmOn && (
        <td>
          <TierChip score={st.score} />
        </td>
      )}
      {/* P3 פריט 12 — 📞 פר-שורה: חיוג ישיר בלי לפתוח את הכרטיס.
          INTEGRATIONS גל א׳ — 💬 וואטסאפ לצדו (הרחבה נמכרת, חסר=כבוי) */}
      <td onClick={(e) => e.stopPropagation()}>
        {sp.phone && props.click2call ? (
          <DialLink locked={props.dialLocked} className="tel-link" href={'tel:' + sp.phone.replace(/\D/g, '')} title={'חיוג ל' + sp.name + ' — ' + sp.phone} ariaLabel={'חיוג ל' + sp.name}>
            📞
          </DialLink>
        ) : (
          ''
        )}
        {sp.phone && props.waOn ? <WaBtn phone={sp.phone} title={'וואטסאפ ל' + sp.name} /> : ''}
      </td>
    </tr>
  );
});

/* תצוגת גריד (5.8) — כרטיסים ידידותיים-למובייל; אותו דפוס כמו המשפחות (ממומואיז, 12.10.2026) */
const SupporterGridCard = memo(function SupporterGridCard(props: Omit<RowProps, 'ayinOn' | 'click2call' | 'dialLocked' | 'waOn' | 'lastNameOn'>) {
  const { sp, st, config, today, selMode, nextOn, rfmOn } = props;
  const tier = st.tier;
  return (
    <div
      className="card"
      role="button"
      tabIndex={0}
      onClick={() => (selMode ? props.onToggle(sp.id) : props.onOpen(sp.id))}
      onKeyDown={(e) => {
        if (e.key !== 'Enter' && e.key !== ' ') return;
        if (selMode) props.onToggle(sp.id);
        else props.onOpen(sp.id);
      }}
      style={{ cursor: 'pointer', outline: selMode && props.checked ? '2px solid var(--brand)' : undefined }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
        {selMode && (
          <input type="checkbox" checked={props.checked} readOnly aria-label={'בחירת ' + sp.name} style={{ flex: 'none' }} />
        )}
        {rfmOn && (
          <span
            title={tier.label + ' · ציון ' + st.score}
            style={{ width: 10, height: 10, borderRadius: 99, background: tier.dot, display: 'inline-block', flex: 'none' }}
          />
        )}
        <span style={{ fontWeight: 700, fontSize: 15, flex: 1 }}>{sp.name}</span>
        {sp.hok?.active && (
          <span title={'הו"ק ' + (sp.hok.cur === '$' ? '$' : '₪') + sp.hok.amount + (hokRecordedThisMonth(sp, today) ? ' · נרשמה החודש ✓' : ' · טרם נרשמה החודש')} style={{ fontSize: 13 }}>
            🔁
          </span>
        )}
        {sp.cat && <span style={{ fontSize: 11.5, color: 'var(--ink-faint)' }}>{sp.cat}</span>}
      </div>
      {sp.phone && (
        <div style={{ fontSize: 13, color: 'var(--ink-soft)', direction: 'ltr', textAlign: 'end' }}>{sp.phone}</div>
      )}
      <div style={{ fontSize: 12.5, color: 'var(--ink-faint)', marginTop: 4 }}>
        {st.count + ' ' + termOf(config, 'entity.donations', 'תרומות') + ' · ' + totalLabelOf(st.ils, st.usd)}
        {st.last ? ' · אחרונה ' + fmtDate(st.last) : ''}
      </div>
      {nextOn && sp.nextDate && (
        <div style={{ fontSize: 12, color: sp.nextDate <= today ? 'var(--warn, #b45309)' : 'var(--ink-faint)', marginTop: 2 }}>
          {'☎ קשר הבא: ' + fmtDate(sp.nextDate)}
        </div>
      )}
    </div>
  );
});

/** 7.11: תווית-דלי "תרומה אחרונה" דרך termOf — "ללא תרומה" דלף בוורטיקלים מסחריים (e2e:verticals). ברירת-מחדל ביט-זהה. */
function lastBucketLabel(config: OrgConfig, b: { key: string; label: string } | undefined): string {
  if (!b) return '';
  return b.key === 'never' ? 'ללא ' + termOf(config, 'entity.donation', 'תרומה') : b.label;
}

export function SupportersView() {
  const db = useDbWatch('orgName', 'supporters', 'ui', 'usdRate');
  const rate = db.usdRate; // שער-דולר עריך — משוקלל בכל חישובי ה-₪-שקול והציון
  const config = useApp((s) => s.config);
  // תוויות-עמודה מונחיות — בורטיקל מסחרי "תורם/תרומות" הופכים למונח-הענף (termOf).
  const headLabel = (h: { key: SortKey; label: string }): string => {
    switch (h.key) {
      case 'name':
        return termOf(config, 'entity.supporter', 'תומכ/ת');
      case 'count':
        return termOf(config, 'entity.donations', 'תרומות');
      case 'last':
        return termOf(config, 'entity.donation', 'תרומה') + ' אחרונה';
      // עמודת "כמות" (eyes) = יחידת-המעקב; היה קשיח 'כמות' ⇒ עקף termOf ולא עקב
      // אחרי שינוי-שם בורטיקל. עכשיו דרך unitLabel (ברירת-מחדל 'כמות' — ביט-זהה).
      case 'eyes':
        return unitLabel(config);
      default:
        return h.label;
    }
  };
  const rfmOn = featureOn(config, 'supporters.rfm');
  const nextOn = featureOn(config, 'supporters.nextdate');
  const ayinOn = featureOn(config, 'supporters.ayin');
  const customReportOn = featureOn(config, 'supporters.customreport');
  // גל ג׳ (campaign): קישור-הקמפיין מהקונפיג — https בלבד (חיטוי-ענן)
  const campaignHref = integrationOn(config, 'campaign')
    ? safeHttpsUrl(integrationSetting(config, 'campaign', 'url'))
    : null;
  // גל ד׳ (payments): מסך תשלומים-נכנסים — רק לארגון-ענן מחובר
  const cloudOn = useApp((s) => s.cloud.enabled && !!s.cloud.user);
  const nedPending = useApp((s) => s.nedPending); // מונה-ממתינים חי (תג על הכפתור)
  // ג' (13.8) — ייעוד כהרשאת-תצוגה: העובד/ת רואה רק תורמים של הייעודים שהוקצו לו/ה.
  // null = בלי הגבלה (מנהל/בעלים/לקוח-מקומי). מסתיר ברמת-הממשק (כמו shell.privacy).
  const purposeOn = featureOn(config, 'supporters.purpose');
  const allowedDesignations = useApp((s) => s.cloud.allowedDesignations ?? null);
  const cloudEmail = useApp((s) => s.cloud.user?.email);
  // הרשאת פעולות-הבחירה-המרובה (בקשת-בעלים 23.8): מנהל/בעלים תמיד; עובד/ת רק אם
  // המנהל **הדליק** לו/ה את היכולת בכרטיס-העובד (features[key]===true בקונפיג-האפקטיבי).
  const isOrgMgr = useApp((s) => s.cloud.isManager) === true;
  const canBulkManage = isAdminUser(config, cloudEmail) || isOrgMgr;
  // חוזה-הדגלים (FLAGMAX, ביקורת-e2e 1.9): false מפורש **מכבה** גם למנהל — קודם
  // canBulkManage קיצר-דרך והתעלם מהדגל, כך ש-supporters.bulkselect:false לא הסתיר
  // את "☑ בחירה". חסר-הדגל ⇒ כמו קודם (מנהל רואה; לא-מנהל רק ב-opt-in מפורש).
  const bulkGranted = (key: string) => config.features?.[key] !== false && (canBulkManage || config.features?.[key] === true);
  const desigLimit = purposeOn ? allowedDesignations : null;
  const [incomingOpen, setIncomingOpen] = useState(false);
  const dailyReportOn = featureOn(config, 'supporters.ayin.dailyreport');
  const importOn = featureOn(config, 'settings.import');
  // גידור-דגלים (FLAGMAX): מיון-כותרות / סינון-עמודות / פאנל-מתקדם / מסך-השמות —
  // חסר-דגל = פעיל (עטיפה = אפס-שינוי-ברירת-מחדל); false מסתיר, לא מנטרל.
  const sortOn = featureOn(config, 'supporters.sort');
  const lastNameOn = featureOn(config, 'supporters.lastname'); // 🪪 13.10
  const colFilterOn = featureOn(config, 'supporters.colfilter');
  const advFilterOn = featureOn(config, 'supporters.advfilter');
  const ayinNamesOn = featureOn(config, 'supporters.ayin.names');
  // דליפת-מונח (ביקורת 3.9): "כל השמות"/הטוסטים — כשהארגון שינה את שם-הפריט (חבילות
  // מסחריות) הנוסח עוקב; בלי מונח מותאם נשמר 'שמות' ההיסטורי ביט-זהה.
  const ayinItemsLabel = termOf(config, 'entity.ayinItem', 'שמות');
  const toast = useApp((s) => s.toast);
  const go = useApp((s) => s.go);
  // תצוגת גריד (5.8, בקשת-בעלים) — נשמרת ב-db.ui.supView, אותו דפוס כמו famView
  const setDb = useApp((s) => s.setDb);
  // UX סבב-ד׳: ברירת-מחדל חכמה — מסך-צר בלי העדפה-שמורה ⇒ גריד (טבלת 14
  // עמודות במגע = גלילה-צידית עיוורת); בחירה מפורשת של המשתמש תמיד גוברת.
  const supView = db.ui.supView ?? (typeof window !== 'undefined' && window.matchMedia('(max-width: 760px)').matches ? 'grid' : 'list');
  const toggleSupView = () =>
    setDb((d) => ({ ui: { ...d.ui, supView: (d.ui.supView ?? 'list') === 'grid' ? 'list' : 'grid' } }));

  const [q, setQ] = useRemembered('sup.q', '');
  // ⚡ מהירות (VISION-LIGHT ‏#4): ההקלדה בתיבת-החיפוש מיידית; הסינון-והמיון על
  // אלפי-תורמים רצים בעדיפות-נדחית (useDeferredValue) — האות מופיעה מיד.
  const dq = useDeferredValue(q);
  const [cat, setCat] = useRemembered('sup.cat', 'all');
  // סינון אזור-טלפון (בקשת-שטח) — הפרדת מספרי חו"ל ממספרי ישראל.
  const [regionF, setRegionF] = useRemembered<'all' | 'il' | 'intl'>('sup.regionF', 'all');
  // בקשת-בעלים 15.8 ("פר תורם") — סינון לפי ייעוד-שעל-הכרטיס (forWho), מגודר supporters.purpose
  const [purposeF, setPurposeF] = useRemembered('sup.purposeF', 'all');
  const [tierF, setTierF] = useRemembered<string | null>('sup.tierF', null);
  // פילטרים פר-עמודה בתחביר numMatch — 'N' / 'N+' / 'N-M' (P3 פריט 13, לגאסי scf:2809-2811)
  const [colF, setColF] = useRemembered('sup.colF', { count: '', total: '', score: '' });
  // 🪪 סינון שם-משפחה (13.10) — בשורת-הסינון שמתחת לכותרות, נזכר במעבר-מסך כמו שאר המסננים
  const [lastNameF, setLastNameF] = useRemembered('sup.lastNameF', '');
  const dLastNameF = useDeferredValue(lastNameF);
  // סינון מעקב הטיפול (P3 פריט 14, לגאסי): עם מונה / בלי מונה / עודכן היום
  const [ayinF, setAyinF] = useRemembered<null | 'eyes' | 'noeyes' | 'today'>('sup.ayinF', null);
  // 📞 קוהרנטיות ווידג'ט↔יעד (20.8): סינון יעדי-קשר שהגיעו — הרשימה המלאה של ווידג'ט-הבית
  const [nextF, setNextF] = useRemembered('sup.nextF', false);
  // 📋 מסך-השמות המלא (20.8, "מה עם המסך טיפול") — הרשימה פר-שם שהייתה CSV-בלבד
  // 17.9 שומר-מסך במעקב-טיפול: מסך-השמות נשאר "פתוח" גם בזמן הכרטיס (הרשימה לא מרונדרת) ⇒ חוזר מאליו ב-"→ כל התומכים".
  const [ayinNamesOpen, setAyinNamesOpen] = useRemembered('sup.ayinNamesOpen', false);
  // 🔁 סינון הו"ק (ROADMAP-100 ‏#2): פעילות / טרם-נרשמו-החודש
  const hokOn = featureOn(config, 'supporters.hok');
  // opt-in מפורש (=== true, לא featureOn) — יוצר קבלות-מס, חייב הפעלה מכוונת.
  const hokBulkOn = config.features?.['supporters.hokbulk'] === true;
  const [hokBulkOpen, setHokBulkOpen] = useState(false);
  const [hokF, setHokF] = useRemembered<null | 'active' | 'due'>('sup.hokF', null);
  // סינון-סגמנט מהקוקפיט/הבנדים — קליק על סגמנט מסנן את הטבלה (לא רק פותח מסך ריק).
  // אתחול-עצל: אם הבית ביקש נחיתה-על-סגמנט (התראת-סיכון) — נכנסים כבר מסונן.
  const [segF, setSegF] = useRemembered<SegmentKey | null>('sup.segF', null);
  // בקשת-סגמנט מהבית (חד-פעמית) גוברת על הזיכרון — רק כשיש בקשה.
  useEffect(() => {
    const req = takeSupportersSegment();
    if (req) setSegF(req);
  }, []);
  // סינון-חודש (מפת-עונתיות) + שנת-גיוס (קוהורטה) — דריל-אין מהבנדים האנליטיים.
  const [monthF, setMonthF] = useRemembered<number | null>('sup.monthF', null);
  const [acqYearF, setAcqYearF] = useRemembered<number | null>('sup.acqYearF', null);
  // חיפוש-מפורש לפי תקופת-נתינה (בקשת-בעלים "חיפוש לפי שנה לפי חודש בקטגוריה"):
  // שנת-נתינה נבחרת (מובחנת משנת-הגיוס acqYearF); החודש חולק את monthF כדי
  // שדריל-אין מהעונתיות ובורר-החודש ישקפו זה את זה.
  const [gaveYearF, setGaveYearF] = useRemembered<number | null>('sup.gaveYearF', null);
  // מצב-התקופה (בקשת-בעלים "סינון לפי תרומה אחרונה"): אותם בוררי שנה/חודש מסננים
  // או לפי **כל** תרומה בתקופה ('gave', ברירת-מחדל = התנהגות קיימת ביט-זהה) או לפי
  // ה**אחרונה** בלבד ('last'). מוצג רק כשנבחרה תקופה — אינרטי אחרת (אפס-שינוי).
  const [periodMode, setPeriodMode] = useRemembered<'gave' | 'last'>('sup.periodMode', 'gave');
  // 🕐 סינון עצמאי "תרומה אחרונה" (בקשת-בעלים 6.9 "נעלם הסינון") — תמיד-גלוי, דליי-זמן
  // מהיום; נפרד מבורר-התקופה (שנה/חודש) שנשאר כמו-שהוא.
  const [lastF, setLastF] = useRemembered<LastBucket | null>('sup.lastF', null);
  // פאנל-סינון מתקדם (בקשת-בעלים) — עוטף דרגות/הו״ק/מעקב לפאנל אחד מתקפל.
  // הצ׳יפים והסינון נשמרים בדיוק — רק מתקפלים; החיפוש+קטגוריה גלויים תמיד.
  const [advOpen, setAdvOpen] = useRemembered('sup.advOpen', false);
  // חלון-העבודה (הקוקפיט) — opt-in מפורש בלבד (‏featureOn ברירת-מחדל=on, לכן === true).
  // חסר במפורש בכל הלקוחות-החיים ⇒ אפס-השפעה על הפרודקשן.
  const cockpitOn = config.features?.['supporters.cockpit'] === true;
  // ▶ "פעולה אחת עכשיו" (VISION-LIGHT #16) — opt-in מפורש: חסר-דגל = דורמנטי
  const oneflowOn = config.features?.['supporters.oneflow'] === true;
  const [workMode, setWorkMode] = useState(false);
  // מרכז-המודיעין — opt-in מפורש נפרד (אותו טעם: === true, לא featureOn).
  const intelOn = config.features?.['supporters.intel'] === true;
  const [intelMode, setIntelMode] = useState(false);
  // גלקסיית-התורמים — opt-in מפורש נפרד.
  const galaxyOn = config.features?.['supporters.galaxy'] === true;
  const [galaxyMode, setGalaxyMode] = useState(false);
  // היקום התלת-ממדי — opt-in מפורש נפרד (ענן-כוכבים מסתובב).
  const universeOn = config.features?.['supporters.universe3d'] === true;
  const [universeMode, setUniverseMode] = useState(false);
  // מחסן-החומרים — ורטיקל-הסטודיו (מסחרי בלבד: §46 כבוי + דגל).
  const warehouseOn = featureOn(config, 'supporters.ayin.warehouse') && !featureOn(config, 'core.taxreceipt');
  const [warehouseMode, setWarehouseMode] = useState(false);
  const [oneflowOpen, setOneflowOpen] = useState(false);
  // ריברנד — רצועת-KPI חיה מעל הטבלה הקיימת (opt-in מפורש).
  const rebrandOn = config.features?.['supporters.rebrand'] === true;
  // כרטיס-תורם מאוחד (לשוניות) — opt-in מפורש; כבוי = הכרטיס הרגיל (ביט-זהה).
  const cardOn = config.features?.['supporters.card'] === true;
  const [paletteOpen, setPaletteOpen] = useState(false);
  // 🔁 זיהוי-הו"ק-מהיסטוריה — הפעולה מקומית-טהורה (detectRecurringHok על hist);
  // עד היום הכפתור היחיד היה קבור ב-NedarimSyncModal שנעול payments+ענן. חושפים אותו
  // כאן (מגודר hokOn) — מוצג רק כשיש חיובי-נדרים ב-hist, לא-דורס-הו"ק-ידני, no-op כשריק.
  // 🔗 איחוד-כפולים (#13) — הכפתור מוצג רק כשיש מה לאחד
  const [dedupOpen, setDedupOpen] = useState(false);
  // 🪪 פיצול שם פרטי/משפחה לכל התורמים הקיימים (הכרעת-בעלים 13.10) — למנהל, עם תצוגה-מקדימה
  const [nameSplitOpen, setNameSplitOpen] = useState(false);
  // 🐛 נחיל-9×9 (13.8): Union-Find על כל התורמים רץ בכל render (כל הקשה/סינון) —
  // ממומואיז על db.supporters בלבד.
  const dedupCount = useMemo(() => findSupporterDupGroups(db.supporters).length, [db.supporters]);
  const rfmBins = useMemo(() => supScoreBins(db.supporters, rate), [db.supporters, rate]);
  // "היום" המקומי — פעם-אחת לרנדר (isoToday, לא UTC), משמש גם את סינון-הרשימה למטה.
  const today = isoToday();
  // ⚠️ ביקורת (12.10): מונה-הימים של הציון (rfmScore) מעוגן ל-12:00 המקומי של התרומה האחרונה ⇒ R יכול
  // להתחלף רק על שעה-עגולה-מצהריים (12:00, ועם הפרש-שעון-קיץ 11:00/13:00). memo-הסטטיסטיקה תלוי
  // בדלי-השעה-מצהריים ⇒ בכל רינדור אחרי חציית-גבול (30/90/180/365 יום) הרשימה/דרגה/צ'יפים/מיון
  // שווים ל-supScore הטרי של הכרטיס — כמו קודם, כשהציון חושב בכל רינדור (בלי זה: דרגה ישנה עד חצות).
  const hourFromNoon = Math.floor((Date.now() - new Date(today + 'T12:00:00').getTime()) / 3600000);
  // 🐛 ביצועים (21.8): סינון-סגמנט 'atrisk' הריץ cockpitAtRisk (סינון+מיון+פרסור-תאריכים)
  // פר-תורם ⇒ O(n²) על כל הקשה. ה-Set מחושב פעם-אחת (useMemo) ומוזרק ל-matchSegment.
  const atRiskIds = useMemo(
    () => (segF === 'atrisk' ? atRiskIdSet(db.supporters, today) : undefined),
    [segF, db.supporters, today],
  );
  const rfmMax = Math.max(1, ...rfmBins);
  const [sort, setSort] = useRemembered<{ key: SortKey; dir: 1 | -1 } | null>('sup.sort', null);
  // ⚡ ציור-מדורג (VISION-LIGHT ‏#15): חלון-שגדל-בגלילה במקום כל הרשימה בבת-אחת;
  // שינוי חיפוש/סינון מחזיר את החלון להתחלה. הלוגיקה נשארת על הרשימה המלאה.
  // (regionF/lastF לא במפתח — כמו היום; ביקורת 12.10: שינוי-התנהגות מחוץ למנדט-הזהות, יידון בנפרד.)
  const inc = useIncCap(JSON.stringify([dq, cat, purposeF, tierF, colF, ayinF, nextF, hokF, segF, monthF, acqYearF, gaveYearF, periodMode, sort]));
  const [selId, setSelId] = useState<string | null>(null);
  useListScrollRestore('supporters', !!selId); // חזרה מהכרטיס למיקום-הגלילה הקודם (5.9)
  // בחירה-מרובה למחיקה (בקשת-בעלים 13.8) — מצב-בחירה + קבוצת-ids + אישור-הרסני.
  const [selMode, setSelMode] = useState(false);
  const [selSet, setSelSet] = useState<ReadonlySet<string>>(new Set<string>());
  const [confirmDel, setConfirmDel] = useState(false);
  const [assignOpen, setAssignOpen] = useState(false);
  const [assignVal, setAssignVal] = useState('');
  // מיזוג-ידני מהבחירה (בקשת-שטח 22.8) — בורר-מנצח + מיזוג group.
  const [mergeSelOpen, setMergeSelOpen] = useState(false);
  const [mergeKeep, setMergeKeep] = useState('');
  const mergeSupportersGroup = useApp((s) => s.mergeSupportersGroup);
  // בקשת-בעלים 23.8: הסרת-ייעוד מפורשת (forWho ריק) — לא רק שיוך; אישור-דו-שלבי
  const [clearPurposeConfirm, setClearPurposeConfirm] = useState(false);
  // בקשת-בעלים 26.8: שליחה-מרובה — מייל דרך התור (writeMailOutbox) · וואטסאפ
  // דרך wa.me (הודעה-אחת פר-טלפון, המזכירה לוחצת פתח פר-שורה). הכול additive
  // ומגודר bulkGranted+integrationOn — אפס-השפעה בלי-הדגלים+בלי-ההרחבה.
  const [bulkMailOpen, setBulkMailOpen] = useState(false);
  const [bulkMailSubject, setBulkMailSubject] = useState('');
  const [bulkMailBody, setBulkMailBody] = useState('');
  const [bulkMailBusy, setBulkMailBusy] = useState(false);
  const [bulkMailResult, setBulkMailResult] = useState<{ ok: number; fail: number } | null>(null);
  const [bulkWaOpen, setBulkWaOpen] = useState(false);
  const [bulkWaText, setBulkWaText] = useState('');
  const [bulkWaSent, setBulkWaSent] = useState<ReadonlySet<string>>(new Set<string>());
  const deleteSupporters = useApp((s) => s.deleteSupporters);
  const setSupportersPurpose = useApp((s) => s.setSupportersPurpose);
  // callbacks יציבים (useCallback) — כדי ש-memo של השורות יחזיק בין רינדורים (12.10.2026)
  const toggleSel = useCallback(
    (id: string) =>
      setSelSet((prev) => {
        const next = new Set(prev);
        if (next.has(id)) next.delete(id);
        else next.add(id);
        return next;
      }),
    [],
  );
  const openSupporter = useCallback((id: string) => setSelId(id), []);
  const exitSelMode = () => {
    setSelMode(false);
    setSelSet(new Set<string>());
    setConfirmDel(false);
  };
  const [formOpen, setFormOpen] = useState(false);
  const [expOpen, setExpOpen] = useState(false);
  const [dialerOpen, setDialerOpen] = useState(false);
  const dialer = useApp((s) => s.db.ui.dialer);
  const dialerStart = useApp((s) => s.dialerStart);
  // צ'יפ-הקמפיין-הצף (20.8) — בקשת-פתיחה מכל מסך (דפוס famFormReq)
  const dialerOpenReq = useApp((s) => s.dialerOpenReq);
  const ackDialerOpen = useApp((s) => s.ackDialerOpen);
  useEffect(() => {
    if (dialerOpenReq) {
      setDialerOpen(true);
      ackDialerOpen();
    }
  }, [dialerOpenReq, ackDialerOpen]);
  // לוח התרומות הכלל-ארגוני (P1.4, legacy supCalOn/supCalAll) — מוצג בלחיצה
  const [orgCalOpen, setOrgCalOpen] = useState(false);
  // בקשת-בעלים 19.8 (פריט ז'): לוח מעקב-הטיפול מוסתר כברירת-מחדל — בחירה מפורשת להצגה.
  const [ayinBoardOpen, setAyinBoardOpen] = useRemembered('sup.ayinBoardOpen', false); // 17.9: הלוח נשאר פתוח בחזרה מכרטיס/ממסך אחר
  const donCalOn = featureOn(config, 'supporters.doncal');
  // בקשת "+ תומכת" מהפלטה (P1.6) — אותו דפוס כמו famFormReq
  const supFormReq = useApp((s) => s.supFormReq);
  const ackSupporterForm = useApp((s) => s.ackSupporterForm);
  useEffect(() => {
    if (supFormReq) {
      setFormOpen(true);
      ackSupporterForm();
    }
  }, [supFormReq, ackSupporterForm]);
  // UX סבב-ז׳: חיפוש-גלובלי נוחת על הכרטיס — בקשת-פתיחה מהפלטה (דפוס supFormReq)
  const supOpenReq = useApp((s) => s.supOpenReq);
  const ackSupporterOpen = useApp((s) => s.ackSupporterOpen);
  useEffect(() => {
    if (supOpenReq) {
      setSelId(supOpenReq);
      ackSupporterOpen();
    }
  }, [supOpenReq, ackSupporterOpen]);
  // 📞 "+N יעדי קשר נוספים" מהבית — נוחת על הרשימה המסוננת המלאה (דפוס supOpenReq)
  const supListReq = useApp((s) => s.supListReq);
  const ackSupportersFiltered = useApp((s) => s.ackSupportersFiltered);
  useEffect(() => {
    if (supListReq === 'contacts') {
      setNextF(true);
      setAdvOpen(true);
      ackSupportersFiltered();
    }
  }, [supListReq, ackSupportersFiltered]);
  // הכרעת-בעלים 19.8 (פריט ד'): עובד-סגור-לייעוד ננעל לייעודו — בורר-הייעוד מוסר
  // "כל הייעודים", ולכן ברירת-המסנן עוברת לייעוד הראשון שלו (לא 'all' שאינו קיים).
  useEffect(() => {
    if (desigLimit && desigLimit.length && purposeF === 'all') setPurposeF(desigLimit[0]);
  }, [desigLimit, purposeF]);

  /** דוח יומי של מעקב הטיפול — כל מי שטופל היום. */
  function dailyReport() {
    // 🔒 ייעוד-הרשאה (13.8): הדוח-היומי יוצא רק על תורמים בייעוד המותר לעובד/ת
    const rows = ayinDailyRows(config, visibleSupportersForDesignations(db.supporters, desigLimit), isoToday());
    if (rows.length <= 1) {
      toast('עדיין לא עודכן אף פריט היום — עדכנו בכרטיס והדוח יתמלא');
      return;
    }
    if (!downloadCsv('ayin-daily-' + isoToday() + '.csv', rows)) return; // 🔒 סירוב-דמו — בלי "ירד" אחרי הודעת-הדמו
    toast('דוח יומי: ' + (rows.length - 1) + ' פריטים שטופלו היום — הקובץ ירד');
  }

  /** דוח מלא של כל השמות (למשל שמות-לתפילה) — להורדת-מנהל, בסגנון דוחות התרומות. */
  function namesReport() {
    const rows = ayinAllRows(config, visibleSupportersForDesignations(db.supporters, desigLimit));
    if (rows.length <= 1) {
      toast('עדיין לא נוספו ' + ayinItemsLabel + ' בכרטיסי ' + termOf(config, 'nav.ayin', 'מעקב-הטיפול'));
      return;
    }
    if (!downloadCsv('ayin-names-' + isoToday() + '.csv', rows)) return; // 🔒 סירוב-דמו — בלי "ירד" אחרי הודעת-הדמו
    toast('דוח ' + ayinItemsLabel + ': ' + (rows.length - 1) + ' ' + ayinItemsLabel + ' — הקובץ ירד');
  }

  /**
   * 🙏 שמות לתפילה — קובץ מסודר של כל הארגון (בקשת-בעלים 13.10): השמות הפעילים מכל התורמים,
   * מקובצים לפי תורם, להדפסה/שמירה כ-PDF. 🔒 רק תורמים גלויים לעובד/ת (ייעוד-הרשאה).
   * מחושב רק בלחיצה — לא מעבר נוסף על כל התורמים בכל רינדור (ביצועי-16k).
   */
  function prayerAllDoc() {
    const groups = prayerGroups(visibleSupportersForDesignations(db.supporters, desigLimit));
    const n = groups.reduce((s, g) => s + g.names.length, 0);
    if (!n) {
      toast('אין עדיין שמות פעילים לתפילה בכרטיסי ה' + termOf(config, 'entity.supporters', 'תורמים'));
      return;
    }
    const html = prayerDocHtml(groups, { title: '🙏 שמות לתפילה', dateLabel: fmtDate(isoToday()) });
    if (printHtmlDoc(html)) toast(n + ' שמות · נפתח חלון הדפסה — אפשר לבחור "שמירה כ-PDF"');
  }

  // 🐛 נחיל-9×9 (13.8): גם פתיחת-כרטיס-ישיר (מהפלטה/עומק) מכובדת להרשאת-הייעוד —
  // id מחוץ-להיקף לא ייפתח (הגנה-בעומק מעל סינון visibleBase).
  // ⌘K — פלטת-הפיקוד (קופיילוט). מגודרת opt-in (cockpitOn); עוטפת פעולות קיימות.
  useEffect(() => {
    if (!cockpitOn) return;
    const onKey = (e: globalThis.KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && (e.key === 'k' || e.key === 'K')) {
        e.preventDefault();
        setPaletteOpen(true);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [cockpitOn]);

  const paletteCtx = useMemo(
    () => ({
      supporters: visibleSupportersForDesignations(db.supporters, desigLimit).map((s) => ({
        id: s.id,
        name: s.name,
        phone: s.phone,
        phones: s.phones,
      })),
      cockpitOn,
      importOn,
      customReportOn,
      dedupCount,
      paymentsOn: integrationOn(config, 'payments') && cloudOn,
      supporterTerm: termOf(config, 'entity.supporter', 'תומך/ת'),
    }),
    [db.supporters, desigLimit, cockpitOn, importOn, customReportOn, dedupCount, config, cloudOn],
  );

  // ניווט-חוצה-מסכים לסעיף-הגדרות (דפוס FamiliesView) — הייבוא גר במסך-המנהל
  function goSettingsSection(sectionId: string) {
    requestSettingsSection(sectionId);
    go('settings');
    setTimeout(() => document.getElementById(sectionId)?.scrollIntoView({ behavior: 'smooth' }), 250);
  }

  const runCommand = (c: Command) => {
    switch (c.kind) {
      case 'add': setFormOpen(true); break;
      case 'work': setWorkMode(true); break;
      case 'data': setWorkMode(false); break;
      // הכרעת-בעלים 23.8: הייבוא רוכז במסך-המנהל — הפקודות מנווטות לשם
      case 'import': goSettingsSection('sec-import'); break;
      case 'customreport': setExpOpen(true); break;
      case 'dedup': setDedupOpen(true); break;
      case 'incoming': setIncomingOpen(true); break;
      case 'nedarim': goSettingsSection('sec-donor-import'); break;
      case 'openDonor': if (c.arg) setSelId(c.arg); break;
    }
  };

  const paletteEl =
    cockpitOn && paletteOpen ? (
      <CommandPalette ctx={paletteCtx} onRun={runCommand} onClose={() => setPaletteOpen(false)} />
    ) : null;

  /* ── ⚡ ביצועים (12.10.2026): צינור-הרשימה ממומואיז — כל ה-hooks כאן, לפני ה-return-ים
     המוקדמים (כרטיס/קוקפיט/מודיעין/גלקסיה/יקום/מחסן) ⇒ סדר-hooks קבוע (אין React #300).
     קודם: הנגזרת רצה בגוף-הרכיב אחרי ה-return-ים (בלי hook) ⇒ חושבה מחדש בכל רינדור —
     2–4 רינדורים לכל הקשה/מיון/כתיבה (useDeferredValue, טוסטים, סטטוס-ענן, כותבי db.ui).
     נמדד: 16,000 תורמים — הקשה 1.1–1.4 שנ׳, מיון 1.0 שנ׳, פתיחת-הטאב 2.1 שנ׳ (CPU ×4). ── */
  // ג' (13.8) — בסיס-הראייה של המשתמש: תורמים המותרים לפי הייעודים שהוקצו.
  // כל הנגזרות בתצוגה (רשימה, מונים, סה"כ, קטגוריות) יוצאות מ-visibleBase כדי
  // שעובד מוגבל לא יראה — ולא יסיק — תורמים של ייעוד אחר.
  // (היה מערך-חדש בכל רינדור לעובד-מוגבל-ייעוד ⇒ שבר כל memo במורד — עכשיו יציב.)
  const visibleBase = useMemo(
    () => (desigLimit ? db.supporters.filter((sp) => supporterVisibleForDesignations(sp, desigLimit)) : db.supporters),
    [db.supporters, desigLimit],
  );
  // המספרים של כל תורם במעבר-אחד (supIls/supUsd/supCount/supLast/supTotalIls/supScore/
  // supTier/supAcqYear — ביט-זהה, ratchet). `today`+`hourFromNoon` בתלויות: הציון תלוי-בזמן (R) —
  // מתרענן ביום-חדש ובכל שעה-עגולה-מצהריים (הגבולות היחידים שבהם R משתנה; ביקורת 12.10).
  const stats = useMemo(() => buildSupporterStats(visibleBase, rate, Date.now()), [visibleBase, rate, today, hourFromNoon]);
  // מצברי-הכותרת — על בסיס-הראייה, פעם-אחת לשינוי-נתונים (לא פר-הקשה)
  const agg = useMemo(() => {
    // 🩺 מוני-הטיפול על בסיס-הראייה (ביקורת 3.9): הלוח סגור כברירת-מחדל ⇒ הכותרת
    // המקופלת צריכה אות-גילוי (מונה-פעילים); "עודכן היום" נספר על visibleBase ולא על
    // db.supporters — עובד/ת מוגבל/ת לייעוד לא יסיק מונה של תורמים מוסתרים.
    const ayinActiveCount = visibleBase.filter((sp) => ayinOnBoard(sp.ayin)).length; // בלי 'הושלם' (הכרעת-בעלים 3.9)
    const ayinTodayCount = visibleBase.filter(
      (sp) => sp.ayin && (sp.ayin.lastTouch === today || sp.ayin.log?.some((l) => l.date === today)),
    ).length;
    // 📞 מונה יעדי-הקשר שהגיעו — אותו מספר בדיוק כמו הבאדג' בווידג'ט-הבית
    const dueCount = visibleBase.filter((sp) => sp.nextDate && sp.nextDate <= today).length;
    const catOptions = [...new Set(visibleBase.map((s) => s.cat).filter(Boolean))];
    const purposeOptions = [...new Set(visibleBase.map((s) => (s.forWho || '').trim()).filter(Boolean))].sort((a, b) => a.localeCompare(b));
    const tierCounts: Record<string, number> = { זהב: 0, כסף: 0, ארד: 0, רדומה: 0 };
    // הכרעת-בעלים 9.8 ("לכולל"): סה"כ-הכותרת = הצבירה המוצגת (קבלות + היסטוריה),
    // דרך SupStats.ils/usd (≡ supIls/supUsd) — לא sp.ils/sp.usd השמורים (קבלות-בלבד). בלי זה
    // עסקאות הסליקה/נדרים ב-hist[] לא נספרות בכותרת אף שהן מופיעות בכל שורה. (באג: "הסך
    // תרומות לא מתעדכן" אחרי ייבוא/סנכרון נדרים — 19.8.2026.) סדר-הסכימה כמו ה-reduce המקורי.
    let tIls = 0;
    let tUsd = 0;
    for (const sp of visibleBase) {
      const st = statOf(stats, sp, rate);
      tierCounts[st.tier.label]++;
      tIls += st.ils;
      tUsd += st.usd;
    }
    const yearOptions = donationYearsFromStats(stats.values());
    return { ayinActiveCount, ayinTodayCount, dueCount, catOptions, purposeOptions, tierCounts, tIls, tUsd, yearOptions };
  }, [visibleBase, stats, today, rate]);
  const { ayinActiveCount, ayinTodayCount, dueCount, catOptions, purposeOptions, tierCounts, tIls, tUsd, yearOptions } = agg;
  // P3 פריט 12 — סטטים (sup12m/supAvgDon רצו 3× בכל רינדור כשהפאנל פתוח; פעם-אחת לשינוי-נתונים)
  const rfmStats = useMemo(() => ({ in12m: sup12m(db.supporters, today), avg: supAvgDon(db.supporters, rate) }), [db.supporters, today, rate]);
  // סינון-סגמנט מוזרק לפרדיקט הטהור (segments.ts נשען על lib.ts — בלי ייבוא-מעגלי)
  const matchSeg = useMemo(
    () => (segF ? (sp: Supporter) => matchSegment(sp, segF, visibleBase, today, rate, atRiskIds) : null),
    [segF, visibleBase, today, rate, atRiskIds],
  );
  const matched = useMemo(
    () => filterSupporterList(visibleBase, stats, { dq, cat, purposeF, regionF, hokF, tierF, lastF, monthF, gaveYearF, periodMode, acqYearF, colF, nextF, ayinF, lastNameF: lastNameOn ? dLastNameF : '' }, today, rate, matchSeg),
    [visibleBase, stats, dq, cat, purposeF, regionF, hokF, tierF, lastF, monthF, gaveYearF, periodMode, acqYearF, colF, nextF, ayinF, lastNameOn, dLastNameF, today, rate, matchSeg],
  );
  // מיון-מעוטר: מפתח-אחד פר-שורה (היה sortVal×2 לכל השוואה; מיון-ציון = supScore ‎N·logN‎)
  const list = useMemo(() => (sort ? sortSupporterList(matched, stats, sort.key, sort.dir, rate) : matched), [matched, stats, sort, rate]);
  // ⚠️ ביקורת (12.10): הקולבקים של רצועת-ה-KPI יציבים — אחרת ה-React.memo של SupportersKpiStrip מעולם לא פגע
  // (arrow-חדש בכל רינדור). useRemembered ⇒ setter של useState (יציב); התלות היא הערך הנוכחי בלבד.
  const onKpiTier = useCallback((t: string) => setTierF(tierF === t ? null : t), [tierF, setTierF]);
  const onKpiHokDue = useCallback(() => setHokF(hokF === 'due' ? null : 'due'), [hokF, setHokF]);
  const onKpiRisk = useCallback(() => setSegF(segF === 'atrisk' ? null : 'atrisk'), [segF, setSegF]);
  // ⚡ ‏#15: החלון-לציור — כל הלוגיקה (בחירה/CSV/סיכומים) נשארת על `list` המלאה
  const shownRows = incSlice(list, inc.cap);

  const selRaw = db.supporters.find((s) => s.id === selId);
  const selected = selRaw && supporterVisibleForDesignations(selRaw, desigLimit) ? selRaw : undefined;
  if (selected) {
    // 🔑 key לפי אדם (24.12.2026, מירי «מה שכותבים אצל אחד נכתב אצל כולם»): החיפוש המהיר מחליף כרטיס בלי unmount —
    // בלי key, הטיוטות המקומיות (הערה · שם · כמות · תשובה) של האדם הקודם הופיעו בכרטיס הבא, ו-blur שמר אותן עליו.
    return cardOn
      ? <SupporterCard supporter={selected} supporters={db.supporters} config={config} usdRate={db.usdRate} onBack={() => setSelId(null)} />
      : <SupporterDetail key={selected.id} supporter={selected} onBack={() => setSelId(null)} />;
  }

  // חלון-העבודה — נפרס רק כשהוא opt-in ובמצב-עבודה. פתיחת-כרטיס מנתבת ל-SupporterDetail
  // (ה-early-return למעלה), וחזרה ממנו חוזרת לקוקפיט (workMode נשמר).
  if (cockpitOn && workMode) {
    const cockpitList = visibleSupportersForDesignations(db.supporters, desigLimit);
    return (
      <div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16, flexWrap: 'wrap' }}>
          <h1 style={{ fontSize: 24, fontWeight: 800, margin: 0 }}>חלון העבודה</h1>
          <span style={{ fontSize: 13, color: 'var(--ink-faint)' }}>
            המערכת סידרה את היום — לחיצה-אחת לכל פעולה
          </span>
          <Btn
            onClick={() => setWorkMode(false)}
            title="מעבר לטבלה המלאה — כל התורמים, סינון, מיון וייצוא"
          >
            ☰ מסך הנתונים
          </Btn>
        </div>
        <SupportersCockpit
          supporters={cockpitList}
          config={config}
          usdRate={db.usdRate}
          onOpen={(id) => setSelId(id)}
          onExit={() => setWorkMode(false)}
          onSegment={(k) => { setSegF(k); setWorkMode(false); }}
          onDial={telephonyOn(config) ? (ids) => { dialerStart(ids, termOf(config, 'nav.supporters', 'תורמים')); setWorkMode(false); setDialerOpen(true); } : undefined}
        />
        {paletteEl}
      </div>
    );
  }

  if (intelOn && intelMode) {
    const intelList = visibleSupportersForDesignations(db.supporters, desigLimit);
    return (
      <div>
        <SupportersIntel
          supporters={intelList}
          config={config}
          usdRate={db.usdRate}
          onOpen={(id) => setSelId(id)}
          onExit={() => setIntelMode(false)}
          onSegment={(k) => { setSegF(k); setIntelMode(false); }}
          onMonth={(m) => { setMonthF(m); setIntelMode(false); }}
          onYear={(y) => { setAcqYearF(y); setIntelMode(false); }}
        />
        {paletteEl}
      </div>
    );
  }

  if (galaxyOn && galaxyMode) {
    const galaxyList = visibleSupportersForDesignations(db.supporters, desigLimit);
    return (
      <div>
        <SupportersGalaxy
          supporters={galaxyList}
          config={config}
          usdRate={db.usdRate}
          onOpen={(id) => setSelId(id)}
          onExit={() => setGalaxyMode(false)}
        />
        {paletteEl}
      </div>
    );
  }

  if (universeOn && universeMode) {
    const uniList = visibleSupportersForDesignations(db.supporters, desigLimit);
    return (
      <div>
        <SupportersUniverse3D
          supporters={uniList}
          config={config}
          usdRate={db.usdRate}
          onOpen={(id) => setSelId(id)}
          onExit={() => setUniverseMode(false)}
        />
        {paletteEl}
      </div>
    );
  }

  if (warehouseOn && warehouseMode) {
    return (
      <div>
        <WarehouseBoard onExit={() => setWarehouseMode(false)} />
        {paletteEl}
      </div>
    );
  }

  const clickSort = (key: SortKey) =>
    setSort(sort && sort.key === key ? (sort.dir > 0 ? { key, dir: -1 } : null) : { key, dir: 1 });

  // 🐛 (21.8): hokF ו-purposeF מצמצמים את הרשימה אבל לא נכללו בדגל ⇒ הכותרת
  // הציגה "M תומכות" בלי "N מתוך" כשסיננו לפי הו"ק/ייעוד. עכשיו כל מסנן נספר.
  const filtered =
    q.trim() !== '' || cat !== 'all' || purposeF !== 'all' || !!tierF || !!hokF || !!ayinF || nextF || !!segF || !!lastF || !!monthF || !!gaveYearF || !!acqYearF ||
    colF.count.trim() !== '' || colF.total.trim() !== '' || colF.score.trim() !== '' ||
    (lastNameOn && lastNameF.trim() !== '');
  const segLabel = segF ? SEGMENTS.find((s) => s.key === segF)?.label : null;
  const MONTHS_HE = ['ינואר', 'פברואר', 'מרץ', 'אפריל', 'מאי', 'יוני', 'יולי', 'אוגוסט', 'ספטמבר', 'אוקטובר', 'נובמבר', 'דצמבר'];
  // תווית-התקופה: שנה+חודש = "נתנו ב-8/2025"; רק-חודש = "נתנו בחודש אוגוסט";
  // רק-שנה = "נתנו ב-2025". במצב 'last' — "תרומה אחרונה ב-…". צ׳יפ יחיד מנקה הכול.
  const periodVerb = periodMode === 'last' ? 'תרומה אחרונה' : 'נתנו';
  const periodLabel =
    monthF && gaveYearF
      ? periodVerb + ' ב-' + MONTHS_HE[monthF - 1] + ' ' + gaveYearF
      : monthF
        ? periodVerb + ' בחודש ' + MONTHS_HE[monthF - 1]
        : gaveYearF
          ? periodVerb + ' ב-' + gaveYearF
          : null;
  const drillChips: { label: string; clear: () => void }[] = [
    ...(segLabel ? [{ label: 'סגמנט: ' + segLabel, clear: () => setSegF(null) }] : []),
    ...(lastF ? [{ label: '🕐 ' + termOf(config, 'entity.donation', 'תרומה') + ' אחרונה ' + lastBucketLabel(config, LAST_BUCKETS.find((b) => b.key === lastF)), clear: () => setLastF(null) }] : []),
    ...(periodLabel ? [{ label: periodLabel, clear: () => { setMonthF(null); setGaveYearF(null); setPeriodMode('gave'); } }] : []),
    ...(acqYearF ? [{ label: 'גויסו ב-' + acqYearF, clear: () => setAcqYearF(null) }] : []),
  ];
  const countLabel =
    (filtered ? list.length + ' מתוך ' : '') +
    visibleBase.length +
    ' ' + termOf(config, 'nav.supporters', 'משפחות תומכות') + ' · סה"כ ₪' +
    tIls.toLocaleString('he-IL') +
    ' + $' +
    tUsd.toLocaleString('he-IL');


  // פאנל-סינון מתקדם: כמה מסננים-מתקדמים פעילים כרגע (לבאדג׳), והאם יש בכלל
  // תוכן-מתקדם להציג (אחרת אין פאנל — מסך ברירת-מחדל נשאר רזה).
  const advActive = (tierF ? 1 : 0) + (hokF ? 1 : 0) + (ayinF ? 1 : 0) + (nextF ? 1 : 0);
  const hasAdvFilters =
    rfmOn || (hokOn && db.supporters.some((sp) => sp.hok)) || (ayinOn && db.supporters.length > 0) ||
    dueCount > 0;

  // דגלי-שורה פעם-אחת לרינדור (לא פר-שורה) — props פרימיטיביים ל-memo של השורות
  const click2call = featureOn(config, 'supporters.click2call');
  const dialLocked = isDemoSession(config); // 🔒 דמו: 📞 בלי tel: (DialLink) — מחוץ לדמו false ⇒ ביט-זהה
  const waOn = integrationOn(config, 'whatsapp');

  // "נקה הכל" — איפוס כל מסנני-המסך בקליק אחד (מוצג רק כשיש סינון פעיל).
  const clearAllFilters = () => {
    setQ('');
    setCat('all');
    setPurposeF('all');
    setTierF(null);
    setHokF(null);
    setAyinF(null);
    setNextF(false);
    setSegF(null);
    setLastF(null);
    setMonthF(null);
    setGaveYearF(null);
    setAcqYearF(null);
    setPeriodMode('gave');
    setColF({ count: '', total: '', score: '' });
    setLastNameF('');
  };

  return (
    <div>
      <PageHead
        title={'💛 ' + termOf(config, 'nav.supporters', 'משפחות תומכות')}
        sub={countLabel}
        actions={
          <>
            {/* גל ד׳ (payments+ענן): תשלומים-נכנסים מה-webhook — לאישור-רישום.
                תג-מונה + חיווי "מושהה" (⏸) כשמעל 400 (החיבור-החי מדלג — צריך סנכרון ידני). */}
            {integrationOn(config, 'payments') && cloudOn && (
              <Btn
                onClick={() => setIncomingOpen(true)}
                title={nedPending > 400 ? 'מעל 400 ממתינים — רק חיובים מ-45 הימים האחרונים נרשמים לבד בכרטיסים; את השאר יש לשייך כאן' : 'תשלומים שדווחו מחברת-הסליקה — ממתינים לרישום'}
              >
                💰 תשלומים נכנסים
                {nedPending > 0 && (
                  <span style={{ marginInlineStart: 6, fontSize: 11, fontWeight: 700, background: nedPending > 400 ? 'var(--danger, #e05252)' : 'var(--accent)', color: '#fff', borderRadius: 9, padding: '1px 6px' }}>
                    {nedPending > 400 ? '⏸ ' : ''}{nedPending.toLocaleString('he-IL')}
                  </span>
                )}
              </Btn>
            )}
            {/* הכרעת-בעלים 23.8: פעולות-הייבוא (נדרים/סולה/CSV/הו"ק) רוכזו במסך-
                המנהל (הגדרות ← 📚 נתונים ← 🔄 ייבוא תורמים ותורמות); כאן נשאר רק
                תור-התשלומים-הנכנסים לצפייה ורישום. */}
            {/* UX סבב-ד׳: כל הפעולות המשניות בתפריט ⋯ אחד — אפס אובדן-יכולת,
                אותם handlers בדיוק, קליק-אחד-נוסף */}
            <ActionsMenu
              title={'עוד פעולות — ' + termOf(config, 'nav.supporters', 'תורמים')}
              items={[
                customReportOn && { label: '📊 דו"ח מותאם', onClick: () => setExpOpen(true), title: 'בחירת טווח ונתונים' },
                featureOn(config, 'supporters.annualreport') && {
                  label: '📄 דוחות שנתיים לכולם',
                  onClick: () => {
                    const year = isoToday().slice(0, 4);
                    // 🔒 ייעוד-הרשאה: הדוח-לכולם יוצא רק על תורמים גלויים לעובדת, ובכל תורם
                    // רק התרומות בייעוד המותר (לא db.supporters הגולמי)
                    // TP-15: מונחי-הארגון לכותרות-הדוח (חבילות מסחריות: 'רכישות'/'תשלומים'); ברירת-המחדל ביט-זהה
                    const lines = annualAllLines(config.orgName || db.orgName, config.orgTaxId, year, visibleSupportersForDesignations(db.supporters, desigLimit), undefined, {
                      donations: termOf(config, 'entity.donations', 'תרומות'),
                      supporter: 'ה' + termOf(config, 'entity.supporter', 'תורם/ת'),
                    });
                    if (!downloadAnnualReport('annual-all-' + year + '.txt', lines)) return; // 🔒 סירוב-דמו — בלי "ירד"
                    toast('📄 דוחות שנת ' + year + ' — הקובץ ירד (מקטע לכל ' + termOf(config, 'entity.supporter', 'תורם/ת') + ')');
                  },
                },
                // מונה "(N)" כמו בלגאסי (markup:1312 "🧿 דוח יומי (N)") — כמה טופלו היום
                ayinOn && dailyReportOn && { label: '📋 דוח יומי (' + ayinTodayCount + ')', onClick: dailyReport },
                // מסך-השמות המלא (20.8, בקשת-בעלים) — הרשימה פר-שם על-המסך, לא רק CSV
                ayinOn && ayinNamesOn && { label: '📋 ' + featLabel(config) + ' — כל ה' + ayinItemsLabel, onClick: () => setAyinNamesOpen(true), title: 'כל ה' + ayinItemsLabel + ' מכל הכרטיסים — טבלה חיה עם חיפוש וסינון' },
                ayinOn && isAdminUser(config, cloudEmail) && { label: '📥 דוח שמות (למנהל)', onClick: namesReport, title: 'כל השמות בכרטיסי מעקב-הטיפול — CSV' },
                featureOn(config, 'supporters.prayernames') && { label: '🙏 שמות לתפילה — קובץ מסודר', onClick: prayerAllDoc, title: 'כל השמות הפעילים מכל הכרטיסים, מקובצים לפי תורם — להדפסה או שמירה כ-PDF' },
                dedupCount > 0 && featureOn(config, 'supporters.dedup') && { label: '🔗 איחוד כפולים · ' + dedupCount, onClick: () => setDedupOpen(true) },
                lastNameOn && canBulkManage && { label: '🪪 פיצול שם פרטי / משפחה', onClick: () => setNameSplitOpen(true), title: 'הצעת פיצול לכל השמות הקיימים — בודקים ומאשרים לפני שמירה; השם על הקבלה לא משתנה' },
                !!campaignHref && { label: '📣 לקמפיין הגיוס', onClick: () => window.open(campaignHref!, '_blank', 'noopener') },
              ]}
            />
            {/* בחירה-מרובה — כל פעולותיה (שיוך/הסרת-ייעוד, מחיקה) למנהל בלבד
                (בקשת-בעלים 23.8: "כל היכולות האלה רק למנהל"). גידור בכניסה עצמה
                ⇒ עובד/ת לא-מנהל/ת כלל לא נכנס/ת למצב-הבחירה. */}
            {bulkGranted('supporters.bulkselect') && (
              <Btn onClick={() => (selMode ? exitSelMode() : setSelMode(true))} title="בחירה מרובה (למנהל)">
                {selMode ? '✕ סיום בחירה' : '☑ בחירה'}
              </Btn>
            )}
            {/* תצוגת גריד לתורמים (5.8, בקשת-בעלים) — אותו דפוס כמו המשפחות (db.ui) */}
            {featureOn(config, 'supporters.grid') && (
              <Btn onClick={toggleSupView} title="החלפת תצוגה: רשימה / גריד">
                {supView === 'grid' ? '☰ רשימה' : '▦ גריד'}
              </Btn>
            )}
            <SupportersViewSwitcher
              active="data"
              options={[
                { key: 'data', label: '☰ מסך הנתונים', title: 'הרשימה/הגריד המלא של התורמים' },
                ...(cockpitOn ? [{ key: 'work', label: '🎯 חלון העבודה', title: 'חלון-העבודה: המערכת מסדרת את משימות היום — שיחות, תודות והו״ק' }] : []),
                ...(oneflowOn ? [{ key: 'oneflow', label: '▶ פעולה אחת', title: 'פעולה אחת עכשיו: משימה אחת בכל רגע — בוצע/דלג והמערכת מתקדמת' }] : []),
                ...(intelOn ? [{ key: 'intel', label: '📊 מודיעין', title: 'מרכז-המודיעין: RFM · ערך-חיים · תחזית-מתנה · סיכון-נטישה' }] : []),
                ...(galaxyOn ? [{ key: 'galaxy', label: '🌌 גלקסיה', title: 'גלקסיית-התורמים: כל תורם ככוכב — גודל=ערך · צבע=דרגה · מרחק=טריות' }] : []),
                ...(universeOn ? [{ key: 'universe', label: '🪐 היקום 3D', title: 'היקום התלת-ממדי: ענן-כוכבים מסתובב — גררו לסובב, לחיצה לכרטיס' }] : []),
                ...(warehouseOn ? [{ key: 'warehouse', label: '🏭 מחסן', title: 'מחסן-החומרים: מלאי חוצה-פרויקטים — מלאי/הוקצה/נותר + התרעת-מחסור' }] : []),
              ]}
              onSelect={(k) => { if (k === 'work') setWorkMode(true); else if (k === 'oneflow') setOneflowOpen(true); else if (k === 'intel') setIntelMode(true); else if (k === 'galaxy') setGalaxyMode(true); else if (k === 'universe') setUniverseMode(true); else if (k === 'warehouse') setWarehouseMode(true); }}
            />
            {telephonyOn(config) && (
              <Btn
                onClick={() => {
                  if (!dialer) dialerStart(list.map((s) => s.id), termOf(config, 'nav.supporters', 'תורמים'));
                  setDialerOpen(true);
                }}
                title="חייגן-מונחה: עוברים על הרשימה, מחייגים בלחיצה, מסמנים תוצאה"
              >
                📞 {dialer ? 'המשך חייגן (' + dialer.queue.length + ')' : 'חייגן'}
              </Btn>
            )}
            <Btn kind="primary" onClick={() => setFormOpen(true)}>
              ➕ הוספת {termOf(config, 'entity.supporter', 'תומך/ת')}
            </Btn>
          </>
        }
      />

      {selMode && (
        <div
          className="card"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            flexWrap: 'wrap',
            marginBottom: 12,
            position: 'sticky',
            top: 0,
            zIndex: 5,
          }}
        >
          <b>{selSet.size + ' נבחרו'}</b>
          <Btn sm onClick={() => setSelSet(new Set(list.map((sp) => sp.id)))}>
            {'בחר הכל (' + list.length + ')'}
          </Btn>
          <Btn sm onClick={() => setSelSet(new Set<string>())}>
            נקה בחירה
          </Btn>
          <div style={{ flex: 1 }} />
          {/* בקשת-בעלים 19.8 (פריט ד'): המנהל משייך ייעוד לכמה תומכ/ות בבת-אחת */}
          {purposeOn && bulkGranted('supporters.purpose') && (
            <Btn disabled={!selSet.size} onClick={() => { setAssignVal(''); setAssignOpen(true); }}>
              {'🏷 שיוך ייעוד · ' + selSet.size}
            </Btn>
          )}
          {/* בקשת-בעלים 23.8: כפתור מפורש להסרת-ייעוד (forWho ריק) — היכולת הייתה סמויה
              ("השאירו ריק ושייכו"); עכשיו פעולה גלויה. הלא-מסומנים שומרים את ייעודם. */}
          {purposeOn && bulkGranted('supporters.purpose') && (
            <Btn disabled={!selSet.size} onClick={() => setClearPurposeConfirm(true)} title="הסרת הייעוד מהמסומנים — הלא-מסומנים שומרים את ייעודם">
              {'🧹 הסר ייעוד · ' + selSet.size}
            </Btn>
          )}
          {/* בקשת-שטח 22.8: מיזוג-ידני מהבחירה — למקרים שהמנוע-האוטומטי לא זיהה
              ("מצאתי 4 טלפונים למזג"). דורש ≥2 מסומנים; פותח בורר-מנצח. */}
          {bulkGranted('supporters.bulkmerge') && (
            <Btn disabled={selSet.size < 2} onClick={() => setMergeSelOpen(true)} title="מיזוג התומכים המסומנים לכרטיס אחד — כל התרומות והקבלות נשמרות">
              {'🔗 מזג נבחרים · ' + selSet.size}
            </Btn>
          )}
          {/* בקשת-בעלים 26.8: שליחה-מרובה — מייל דרך התור, וואטסאפ דרך wa.me.
              ‏N בכפתור = הנמענים-בפועל (אחרי דדופ/סינון) — לא מספר-המסומנים. */}
          {(() => {
            if (!selSet.size) return null;
            const chosen = db.supporters.filter((sp) => selSet.has(sp.id));
            const mailReady = integrationOn(config, 'mail') && cloudOn;
            const waReady = integrationOn(config, 'whatsapp');
            const mails = mailReady && bulkGranted('supporters.bulkmail') ? bulkMailRecipients(chosen) : [];
            const was = waReady && bulkGranted('supporters.bulkwa') ? bulkWaRecipients(chosen) : [];
            return (
              <>
                {mailReady && bulkGranted('supporters.bulkmail') && (
                  <Btn
                    disabled={!mails.length}
                    onClick={() => { setBulkMailResult(null); setBulkMailOpen(true); }}
                    title={mails.length ? 'שליחת אותו נוסח לכל התומכ/ות המסומנים בעלי מייל (דדופ לפי-כתובת)' : 'אף מסומן/ת ללא כתובת-מייל תקינה'}
                  >
                    {'📧 מייל למסומנים · ' + mails.length}
                  </Btn>
                )}
                {waReady && bulkGranted('supporters.bulkwa') && (
                  <Btn
                    disabled={!was.length}
                    onClick={() => { setBulkWaSent(new Set<string>()); setBulkWaOpen(true); }}
                    title={was.length ? 'רשימת wa.me פר-נמען — הודעה-אחת פר-טלפון; המזכירה לוחצת פתח פר-שורה' : 'אף מסומן/ת ללא טלפון-תקין ל-wa.me'}
                  >
                    {'💬 וואטסאפ למסומנים · ' + was.length}
                  </Btn>
                )}
              </>
            );
          })()}
          {bulkGranted('supporters.bulkdelete') && (
            <Btn kind="danger" disabled={!selSet.size} onClick={() => setConfirmDel(true)}>
              {'🗑 מחיקת ' + selSet.size}
            </Btn>
          )}
          <Btn sm onClick={exitSelMode}>
            ביטול
          </Btn>
        </div>
      )}

      {ayinOn && (
        <div className="card" style={{ marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
            <h3 style={{ fontSize: 15 }}>{'🩺 לוח ' + featLabel(config)}</h3>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              {/* 📋 מסך-השמות המלא — הלוח הוא תור פר-תומכ/ת; כאן כל השמות פר-שם */}
              {ayinNamesOn && (
                <Btn sm onClick={() => setAyinNamesOpen(true)} title={'כל ה' + itemLabel(config) + ' מכל הכרטיסים — טבלה חיה עם חיפוש וסינון'}>
                  {'📋 כל ה' + ayinItemsLabel}
                </Btn>
              )}
              {/* ⏰ 13.10: תזכורות שהגיע זמנן — גלוי גם כשהלוח סגור; לחיצה פותחת (והן ברצועה בראש הלוח) */}
              <AyinDueBadge onOpen={() => setAyinBoardOpen(true)} />
              {/* מונה-פעילים על המתג — הלוח סגור כברירת-מחדל (19.8) ובלי מונה אין אות-גילוי */}
              <Btn sm onClick={() => setAyinBoardOpen((v) => !v)}>
                {(ayinBoardOpen ? '▲ הסתרה' : '▼ הצגה') + (ayinActiveCount ? ' · ' + ayinActiveCount : '')}
              </Btn>
            </div>
          </div>
          {ayinBoardOpen && (
            <div style={{ marginTop: 10 }}>
              <AyinBoard onOpen={setSelId} />
            </div>
          )}
        </div>
      )}

      {/* לוח תרומות כלל-ארגוני — כל התומכות + אירועי המעקב (legacy supCalAll) */}
      {donCalOn && (
        <div className="card" style={{ marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
            <h3 style={{ fontSize: 15 }}>🗓 לוח ה{termOf(config, 'entity.donations', 'תרומות')} הכללי</h3>
            <Btn sm onClick={() => setOrgCalOpen((v) => !v)}>
              {orgCalOpen ? '▲ סגירה' : '▼ הצגה'}
            </Btn>
          </div>
          {orgCalOpen && (
            <div style={{ marginTop: 10 }}>
              <OrgDonationCalendar onOpen={setSelId} />
            </div>
          )}
        </div>
      )}

      {rebrandOn && (
        <SupportersKpiStrip
          supporters={visibleBase}
          config={config}
          usdRate={db.usdRate}
          activeTier={tierF}
          onTier={onKpiTier}
          onHokDue={onKpiHokDue}
          onRisk={onKpiRisk}
        />
      )}

      {(filtered || drillChips.length > 0) && (
        <div className="active-filters">
          {drillChips.map((c) => (
            <button key={c.label} type="button" className="filter-pill" onClick={c.clear}>
              {c.label} <b>({list.length})</b> <span className="x" aria-hidden>✕</span>
            </button>
          ))}
          {filtered && (
            <button type="button" className="filter-clear-all" onClick={clearAllFilters} title="איפוס כל הסינון והחיפוש">
              ✕ נקה הכל
            </button>
          )}
        </div>
      )}

      <div className="filterbar">
        <div className="fb-search">
          <TextInput value={q} onChange={setQ} placeholder="חיפוש לפי שם, טלפון, מייל או קטגוריה…" ariaLabel="חיפוש" />
        </div>
        <Select
          value={cat}
          onChange={setCat}
          ariaLabel="קטגוריה"
          options={[{ value: 'all', label: 'כל הקטגוריות' }, ...catOptions.map((c) => ({ value: c, label: c }))]}
        />
        {/* חיפוש-מפורש לפי תקופת-נתינה (בקשת-בעלים "לפי שנה לפי חודש") —
            שנה/חודש עצמאיים; יחד = חודש-מסוים-בשנה-מסוימת. אפס-נתונים ⇒ מוסתר. */}
        {yearOptions.length > 0 && (
          <Select
            value={gaveYearF == null ? 'all' : String(gaveYearF)}
            onChange={(v) => setGaveYearF(v === 'all' ? null : +v)}
            ariaLabel="שנת נתינה"
            options={[{ value: 'all', label: 'כל השנים' }, ...yearOptions.map((y) => ({ value: String(y), label: 'נתנו ב-' + y }))]}
          />
        )}
        <Select
          value={monthF == null ? 'all' : String(monthF)}
          onChange={(v) => setMonthF(v === 'all' ? null : +v)}
          ariaLabel="חודש נתינה"
          options={[{ value: 'all', label: 'כל החודשים' }, ...MONTHS_HE.map((m, i) => ({ value: String(i + 1), label: m }))]}
        />
        {/* 🕐 תרומה אחרונה — בורר עצמאי תמיד-גלוי (בקשת-בעלים 6.9 "נעלם הסינון של
            תרומה אחרונה": הבורר-לפי-תקופה למטה מופיע רק אחרי בחירת שנה/חודש). */}
        <Select
          value={lastF ?? 'all'}
          onChange={(v) => setLastF(v === 'all' ? null : (v as LastBucket))}
          ariaLabel={termOf(config, 'entity.donation', 'תרומה') + ' אחרונה'}
          options={[{ value: 'all', label: '🕐 ' + termOf(config, 'entity.donation', 'תרומה') + ' אחרונה: הכול' }, ...LAST_BUCKETS.map((b) => ({ value: b.key, label: '🕐 ' + lastBucketLabel(config, b) }))]}
        />
        {/* ↕ מיון בתצוגת-גריד — בגריד אין כותרות-טבלה ללחיצה ⇒ "תרומה אחרונה" ושאר
            המיונים לא היו נגישים כלל (אותו sort של הטבלה). */}
        {supView === 'grid' && sortOn && (
          <Select
            value={sort ? sort.key + ':' + (sort.dir > 0 ? 'asc' : 'desc') : 'none'}
            onChange={(v) => {
              if (v === 'none') return setSort(null);
              const [k, d] = v.split(':');
              setSort({ key: k as SortKey, dir: d === 'desc' ? -1 : 1 });
            }}
            ariaLabel="מיון"
            options={[
              { value: 'none', label: '↕ מיון: ללא' },
              ...HEAD.filter((h) => ['name', 'count', 'ils', 'usd', 'last', 'nextDate', 'score'].includes(h.key) || (lastNameOn && h.key === 'lastName'))
                .filter((h) => (nextOn || h.key !== 'nextDate') && (rfmOn || h.key !== 'score'))
                .flatMap((h) => [
                  { value: h.key + ':desc', label: '↓ ' + headLabel(h) + ' (יורד)' },
                  { value: h.key + ':asc', label: '↑ ' + headLabel(h) + ' (עולה)' },
                ]),
            ]}
          />
        )}
        {/* בקשת-בעלים "סינון לפי תרומה אחרונה של הלקוח": אותם בוררי שנה/חודש —
            מצב "כל תרומה בתקופה" מול "התרומה האחרונה בתקופה". מוצג רק כשנבחרה
            תקופה (אחרת אינרטי) — ברירת-המחדל 'gave' = התנהגות קיימת ביט-זהה. */}
        {(monthF || gaveYearF) && (
          <Select
            value={periodMode}
            onChange={(v) => setPeriodMode(v === 'last' ? 'last' : 'gave')}
            ariaLabel="מצב תקופה"
            options={[
              { value: 'gave', label: '📅 נתנו בתקופה' },
              { value: 'last', label: '🕐 תרומה אחרונה בתקופה' },
            ]}
          />
        )}
        {/* סינון אזור-טלפון (בקשת-שטח) — הפרדת חו"ל מישראל */}
        <Select
          value={regionF}
          onChange={(v) => setRegionF(v as 'all' | 'il' | 'intl')}
          ariaLabel="אזור טלפון"
          options={[
            { value: 'all', label: '🌐 כל הטלפונים' },
            { value: 'il', label: '🇮🇱 ישראל בלבד' },
            { value: 'intl', label: '🌍 חו"ל בלבד' },
          ]}
        />
        {/* בקשת-בעלים 15.8 ("פר תורם") — סינון לפי ייעוד-שעל-הכרטיס */}
        {purposeOn && purposeOptions.length > 0 && (
          <Select
            value={purposeF}
            onChange={setPurposeF}
            ariaLabel="ייעוד"
            // הכרעת-בעלים 19.8 (פריט ד'): עובד-סגור רואה בבורר רק את ייעודיו — בלי "כל הייעודים".
            options={[
              ...(desigLimit ? [] : [{ value: 'all', label: 'כל הייעודים' }]),
              ...purposeOptions.map((p) => ({ value: p, label: '🔐 ' + p })),
            ]}
          />
        )}
      </div>

      {advFilterOn && hasAdvFilters && (
        <div style={{ marginBottom: advOpen ? 8 : 10 }}>
          <button
            type="button"
            className="filter-toggle"
            onClick={() => setAdvOpen((v) => !v)}
            aria-expanded={advOpen}
            title="דרגות · הוראות-קבע · מעקב טיפול"
          >
            <span aria-hidden style={{ fontSize: 11 }}>{advOpen ? '▾' : '▸'}</span>
            🔎 סינון מתקדם
            {advActive > 0 && (
              <span className="chip on" style={{ padding: '0 8px', fontSize: 12 }} aria-label={advActive + ' מסננים פעילים'}>
                {advActive}
              </span>
            )}
          </button>
        </div>
      )}
      {advFilterOn && hasAdvFilters && advOpen && (
        <div className="filter-adv">
      {rfmOn && (
        <div className="filter-group">
          <span className="fg-label">דרגות (לחיצה מסננת):</span>
          {TIER_ORDER.map((t) => (
            <Chip key={t} on={tierF === t} onClick={() => setTierF(tierF === t ? null : t)}>
              {t + ' · ' + tierCounts[t]}
            </Chip>
          ))}
        </div>
      )}

      {/* P3 פריט 12 — סטטים והיסטוגרמת ציון (נוסחאות הלגאסי supBars/supAvgDon/sup12m) */}
      {rfmOn && db.supporters.length > 0 && (
        <div style={{ display: 'flex', alignItems: 'flex-end', gap: 16, flexWrap: 'wrap' }}>
          <div style={{ fontSize: 12.5, color: 'var(--ink-soft)', fontWeight: 600 }}>
            {'תרמו ב-12 החודשים: ' + rfmStats.in12m + ' · ממוצע ל' + termOf(config, 'entity.donation', 'תרומה') + ': ' +
              (rfmStats.avg != null ? '₪' + rfmStats.avg.toLocaleString('he-IL') : '—')}
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-end', gap: 2, height: 34 }} aria-label="היסטוגרמת פיזור הציון">
            {/* 🐛 נחיל-9×9 (13.8): supScoreBins חושב 11× (פעם ל-map ופעם בכל איטרציה) —
                מרומם ל-rfmBins/rfmMax המחושבים פעם אחת (useMemo על [db.supporters, rate]). */}
            {rfmBins.map((n, i) => {
              const mx = rfmMax;
              return (
                <span
                  key={i}
                  title={i * 100 + '–' + (i * 100 + 99) + ': ' + n + ' ' + termOf(config, 'nav.supporters', 'תומכות')}
                  style={{
                    width: 10,
                    height: Math.max(5, Math.round((n / mx) * 100)) + '%',
                    borderRadius: 3,
                    background: supTier(i * 100 + 50).dot,
                    display: 'inline-block',
                  }}
                />
              );
            })}
          </div>
        </div>
      )}

      {/* 🔁 הו"ק (ROADMAP-100 ‏#2): פעילות / טרם-נרשמו-החודש (לחיצה מסננת) */}
      {hokOn && db.supporters.some((sp) => sp.hok) && (
        <div className="filter-group">
          <span className="fg-label">הוראות קבע:</span>
          {db.supporters.some((sp) => sp.hok) && (
            <>
              <Chip on={hokF === 'active'} onClick={() => setHokF(hokF === 'active' ? null : 'active')}>
                {'🔁 פעילות · ' + visibleBase.filter((sp) => sp.hok?.active).length}
              </Chip>
              <Chip on={hokF === 'due'} onClick={() => setHokF(hokF === 'due' ? null : 'due')}>
                {'⏳ טרם נרשמו החודש · ' + hokDue(visibleBase, today).length}
              </Chip>
              {/* לחיצה-אחת-שמבצעת (הכרעת-בעלים "בחירה ידנית מרשימה") — רישום-הו״ק
                  המוני, מגודר opt-in מפורש כי יוצר קבלות-מס אמיתיות. */}
              {hokBulkOn && hokDue(db.supporters, today).length > 0 && (
                <Btn sm kind="primary" title="רישום חיוב-החודש למספר תורמים בבת-אחת — קבלות בסדרה הרציפה" onClick={() => setHokBulkOpen(true)}>
                  {'🔁 רישום המוני · ' + hokDue(db.supporters, today).length}
                </Btn>
              )}
            </>
          )}
        </div>
      )}

      {/* 📞 יעדי-קשר שהגיעו (20.8) — הרשימה המלאה של ווידג'ט "יעדי קשר" בבית.
          🐛 FLAGMAX: הצ'יפ הוצג גם כש-supporters.nextdate כבוי — נוסף תנאי nextOn. */}
      {nextOn && (dueCount > 0 || nextF) && (
        <div className="filter-group">
          <span className="fg-label">יעדי קשר:</span>
          <Chip on={nextF} onClick={() => setNextF(!nextF)}>
            {'📞 יעד שהגיע · ' + dueCount}
          </Chip>
        </div>
      )}

      {/* P3 פריט 14 — סינון מעקב הטיפול: עם מונה / בלי מונה / עודכן היום */}
      {ayinOn && db.supporters.length > 0 && (
        <div className="filter-group">
          <span className="fg-label">{featLabel(config)}:</span>
          <Chip on={ayinF === 'eyes'} onClick={() => setAyinF(ayinF === 'eyes' ? null : 'eyes')}>
            עם מונה
          </Chip>
          <Chip on={ayinF === 'noeyes'} onClick={() => setAyinF(ayinF === 'noeyes' ? null : 'noeyes')}>
            בלי מונה
          </Chip>
          <Chip on={ayinF === 'today'} onClick={() => setAyinF(ayinF === 'today' ? null : 'today')}>
            {'עודכן היום · ' + ayinTodayCount}
          </Chip>
        </div>
      )}
        </div>
      )}

      {db.supporters.length === 0 ? (
        <Empty>
          עדיין אין {termOf(config, 'nav.supporters', 'תומכים')} — הוסיפו עם "➕ הוספת{' '}
          {termOf(config, 'entity.supporter', 'תומך/ת')}"
        </Empty>
      ) : list.length === 0 ? (
        <Empty>לא נמצאו {termOf(config, 'nav.supporters', 'תומכים')} התואמים את החיפוש והסינון</Empty>
      ) : supView === 'grid' ? (
        /* תצוגת גריד (5.8) — כרטיסים ידידותיים-למובייל; אותו דפוס כמו המשפחות */
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: 12 }}>
          {shownRows.map((sp) => {
            const st = statOf(stats, sp, rate);
            return (
              <SupporterGridCard
                key={sp.id}
                sp={sp}
                st={st}
                checked={selMode && selSet.has(sp.id)}
                selMode={selMode}
                nextOn={nextOn}
                rfmOn={rfmOn}
                config={config}
                today={today}
                onOpen={openSupporter}
                onToggle={toggleSel}
              />
            );
          })}
          <IncMoreCard shown={shownRows.length} total={list.length} refCb={inc.ref} />
        </div>
      ) : (
        <div className="card hscroll" style={{ padding: 0, overflowX: 'auto', overflowY: 'hidden' }}>
          <table className="table">
            <thead>
              <tr>
                {selMode && <th aria-hidden style={{ width: 34 }} />}
                {HEAD.filter(
                  (h) =>
                    (lastNameOn || h.key !== 'lastName') &&
                    (nextOn || h.key !== 'nextDate') &&
                    (rfmOn || h.key !== 'score') &&
                    (ayinOn || (h.key !== 'stage' && h.key !== 'eyes' && h.key !== 'paid')),
                ).map((h) => {
                  // supporters.sort כבוי ⇒ כותרות רגילות — בלי לחיצה/חץ/aria-sort
                  if (!sortOn) {
                    return (
                      <th key={h.key} style={{ whiteSpace: 'nowrap' }}>
                        {headLabel(h)}
                      </th>
                    );
                  }
                  const dir = sort && sort.key === h.key ? sort.dir : 0;
                  return (
                    <th
                      key={h.key}
                      onClick={() => clickSort(h.key)}
                      style={{ cursor: 'pointer', whiteSpace: 'nowrap' }}
                      title={'מיון לפי ' + headLabel(h)}
                      aria-sort={dir ? (dir > 0 ? 'ascending' : 'descending') : 'none'}
                    >
                      {headLabel(h)}
                      {dir ? (dir > 0 ? ' ▲' : ' ▼') : ''}
                    </th>
                  );
                })}
                {rfmOn && <th>דרגה</th>}
                <th aria-hidden />
              </tr>
              {/* P3 פריט 13 — פילטרים פר-עמודה בתחביר numMatch ('3' / '3+' / '1-5'), כמו scf בלגאסי */}
              {colFilterOn && (
              <tr>
                {selMode && <th />}
                {HEAD.filter(
                  (h) =>
                    (lastNameOn || h.key !== 'lastName') &&
                    (nextOn || h.key !== 'nextDate') &&
                    (rfmOn || h.key !== 'score') &&
                    (ayinOn || (h.key !== 'stage' && h.key !== 'eyes' && h.key !== 'paid')),
                ).map((h) =>
                  h.key === 'lastName' ? (
                    <th key={h.key} style={{ padding: '3px 8px' }}>
                      <input
                        value={lastNameF}
                        onChange={(e) => setLastNameF(e.target.value)}
                        placeholder="סינון: כהן"
                        aria-label="סינון לפי שם משפחה"
                        className="colfilter"
                      />
                    </th>
                  ) : h.key === 'count' || h.key === 'ils' || h.key === 'score' ? (
                    <th key={h.key} style={{ padding: '3px 8px' }}>
                      <input
                        value={h.key === 'count' ? colF.count : h.key === 'ils' ? colF.total : colF.score}
                        onChange={(e) =>
                          setColF({
                            ...colF,
                            [h.key === 'count' ? 'count' : h.key === 'ils' ? 'total' : 'score']: e.target.value,
                          })
                        }
                        placeholder={h.key === 'ils' ? '₪-שקול: 500+' : '3 / 3+ / 1-5'}
                        aria-label={'סינון ' + h.label}
                        className="colfilter"
                        dir="ltr"
                      />
                    </th>
                  ) : (
                    <th key={h.key} />
                  ),
                )}
                {rfmOn && <th />}
                <th aria-hidden />
              </tr>
              )}
            </thead>
            <tbody>
              {shownRows.map((sp) => (
                <SupporterRow
                  key={sp.id}
                  sp={sp}
                  st={statOf(stats, sp, rate)}
                  checked={selMode && selSet.has(sp.id)}
                  selMode={selMode}
                  nextOn={nextOn}
                  rfmOn={rfmOn}
                  ayinOn={ayinOn}
                  lastNameOn={lastNameOn}
                  click2call={click2call}
                  dialLocked={dialLocked}
                  waOn={waOn}
                  config={config}
                  today={today}
                  onOpen={openSupporter}
                  onToggle={toggleSel}
                />
              ))}
              <IncMoreRow shown={shownRows.length} total={list.length} refCb={inc.ref} colSpan={12} />
            </tbody>
          </table>
        </div>
      )}

      {featureOn(config, 'supporters.hint') && (
        <p style={{ fontSize: 12.5, color: 'var(--ink-faint)', marginTop: 14 }}>
          {/* ביקורת 6.8: 'תומכות'+'לקורסים' היו קשיחים — דלפו בכל 7 הוורטיקלים */}
          💡 {termOf(config, 'nav.supporters', 'תורמים')} אינם מחוברים ל{termOf(config, 'nav.courses', 'חוגים')} — זמינים בחיפוש (⌘K), בלוח השנה (תזכורת 📞) ובגיבויים.
        </p>
      )}

      {formOpen && (
        <SupporterForm
          supporter={null}
          onClose={(newId) => {
            setFormOpen(false);
            if (newId) setSelId(newId);
          }}
        />
      )}

      {/* ▶ "פעולה אחת עכשיו" (VISION-LIGHT ‏#16) — מסך-מלא, opt-in מפורש */}
      {oneflowOpen && oneflowOn && (
        <OneFlow
          supporters={db.supporters}
          config={config}
          usdRate={db.usdRate}
          onOpen={(id) => { setOneflowOpen(false); setSelId(id); }}
          onClose={() => setOneflowOpen(false)}
        />
      )}

      {dedupOpen && <SupDedupModal onClose={() => setDedupOpen(false)} />}
      {nameSplitOpen && <NameSplitModal onClose={() => setNameSplitOpen(false)} />}
      {hokBulkOpen && <HokBulkModal config={config} onClose={() => setHokBulkOpen(false)} />}
      {/* 📋 מסך-השמות המלא (20.8) — הרשימה פר-שם מכל הכרטיסים; שורה ⇒ כרטיס */}
      {ayinNamesOpen && (
        <AyinNamesBoard
          config={config}
          supporters={visibleSupportersForDesignations(db.supporters, desigLimit)}
          onClose={() => setAyinNamesOpen(false)}
          /* 17.9: לא סוגרים את מסך-השמות בפתיחת-כרטיס — הכרטיס מכסה אותו, וב-"→ כל התומכים" חוזרים לאותו מקום. */
          onOpenSupporter={(id) => {
            setSelId(id);
          }}
          onCsv={isAdminUser(config, cloudEmail) ? namesReport : null}
        />
      )}
      {confirmDel && (
        <Modal
          title={'מחיקת ' + selSet.size + ' ' + termOf(config, 'nav.supporters', 'תומכים')}
          onClose={() => setConfirmDel(false)}
        >
          <p style={{ fontSize: 14, lineHeight: 1.6 }}>
            {'פעולה בלתי-הפיכה: יימחקו לצמיתות '}
            <b>{selSet.size}</b>
            {' ' + termOf(config, 'nav.supporters', 'תומכים') + ' — כולל היסטוריית ה' + termOf(config, 'entity.donations', 'תרומות') + ' והתזכורות שלהם. האם להמשיך?'}
          </p>
          <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
            <Btn
              kind="danger"
              onClick={() => {
                const ids = [...selSet];
                deleteSupporters(ids);
                toast('נמחקו ' + ids.length + ' ' + termOf(config, 'nav.supporters', 'תומכים'));
                exitSelMode();
              }}
            >
              {'🗑 מחק ' + selSet.size}
            </Btn>
            <Btn onClick={() => setConfirmDel(false)}>ביטול</Btn>
          </div>
        </Modal>
      )}

      {/* מיזוג-ידני מהבחירה (בקשת-שטח 22.8) — בורר-מנצח; כל התרומות/קבלות נשמרות */}
      {mergeSelOpen && (() => {
        const chosen = db.supporters.filter((sp) => selSet.has(sp.id));
        const keepId = mergeKeep && chosen.some((sp) => sp.id === mergeKeep)
          ? mergeKeep
          : [...chosen].sort((a, b) => supCount(b) - supCount(a))[0]?.id ?? '';
        return (
          <Modal title={'מיזוג ' + chosen.length + ' ' + termOf(config, 'nav.supporters', 'תומכים') + ' לכרטיס אחד'} onClose={() => { setMergeSelOpen(false); setMergeKeep(''); }}>
            <p style={{ fontSize: 13.5, color: 'var(--ink-soft)', lineHeight: 1.6 }}>
              בחרו את הכרטיס <b>שיישאר</b> — כל התרומות, הקבלות וההיסטוריה של השאר יעברו אליו, והם יימחקו. פעולה בלתי-הפיכה.
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6, maxHeight: 260, overflowY: 'auto', margin: '8px 0' }}>
              {chosen.map((sp) => (
                <label key={sp.id} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 8px', border: '1px solid var(--line, #e6ddce)', borderRadius: 8, cursor: 'pointer' }}>
                  <input type="radio" name="mergekeep" checked={sp.id === keepId} onChange={() => setMergeKeep(sp.id)} />
                  <span style={{ fontWeight: 700 }}>{sp.name}</span>
                  <span style={{ color: 'var(--ink-faint, #8a8378)', fontSize: 12.5 }} dir="ltr">{sp.phone || '—'}</span>
                  <span style={{ flex: 1 }} />
                  <span style={{ fontSize: 12, color: 'var(--ink-faint, #8a8378)' }}>{supCount(sp)} {termOf(config, 'entity.donations', 'תרומות')}</span>
                </label>
              ))}
            </div>
            <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
              <Btn kind="primary" disabled={!keepId || chosen.length < 2} onClick={() => {
                const losers = chosen.map((sp) => sp.id).filter((id) => id !== keepId);
                mergeSupportersGroup(keepId, losers);
                toast('מוזגו ' + (losers.length + 1) + ' ' + termOf(config, 'nav.supporters', 'תומכים') + ' לכרטיס אחד');
                setMergeSelOpen(false); setMergeKeep(''); exitSelMode();
              }}>
                🔗 מזג אל הנבחר
              </Btn>
              <Btn onClick={() => { setMergeSelOpen(false); setMergeKeep(''); }}>ביטול</Btn>
            </div>
          </Modal>
        );
      })()}

      {/* פריט ד' (19.8): שיוך-ייעוד לכמה תומכ/ות בבת-אחת */}
      {assignOpen && (
        <Modal title={'שיוך ייעוד ל-' + selSet.size + ' ' + termOf(config, 'nav.supporters', 'תומכים')} onClose={() => setAssignOpen(false)}>
          <p style={{ fontSize: 13.5, color: 'var(--ink-soft)', lineHeight: 1.6 }}>
            הייעוד קובע אילו עובדות רואות את התומכ/ת. הזינו ייעוד (או בחרו מהקיימים); ריק = ללא ייעוד.
          </p>
          <input
            list="assign-purposes"
            value={assignVal}
            onChange={(e) => setAssignVal(e.target.value)}
            placeholder="למשל: חתונות / קמחא דפסחא"
            style={{ width: '100%', padding: '8px 10px', fontSize: 14, borderRadius: 8, border: '1px solid var(--line)' }}
          />
          <datalist id="assign-purposes">
            {purposeOptions.map((p) => <option key={p} value={p} />)}
          </datalist>
          <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
            <Btn
              kind="primary"
              onClick={() => {
                const ids = [...selSet];
                setSupportersPurpose(ids, assignVal);
                toast('שויך ייעוד ל-' + ids.length + ' ' + termOf(config, 'nav.supporters', 'תומכים'));
                setAssignOpen(false);
                exitSelMode();
              }}
            >
              🏷 שייך
            </Btn>
            <Btn onClick={() => setAssignOpen(false)}>ביטול</Btn>
          </div>
        </Modal>
      )}

      {/* 🧹 אישור הסרת-ייעוד מהמסומנים */}
      {clearPurposeConfirm && (
        <Modal title={'🧹 הסרת ייעוד מ-' + selSet.size + ' ' + termOf(config, 'nav.supporters', 'תומכים')} onClose={() => setClearPurposeConfirm(false)}>
          <p style={{ fontSize: 14, lineHeight: 1.7, marginBottom: 12 }}>
            הייעוד יוסר מ-<b>{selSet.size}</b> המסומנים (השדה יתרוקן). <b>שאר התומכים שומרים את ייעודם.</b> אפשר לשייך ייעוד מחדש בכל עת.
          </p>
          <div className="modal-actions">
            <Btn kind="primary" onClick={() => {
              const ids = [...selSet];
              setSupportersPurpose(ids, '');
              toast('🧹 הוסר הייעוד מ-' + ids.length + ' ' + termOf(config, 'nav.supporters', 'תומכים'));
              setClearPurposeConfirm(false);
              exitSelMode();
            }}>
              {'🧹 הסר ייעוד · ' + selSet.size}
            </Btn>
            <Btn onClick={() => setClearPurposeConfirm(false)}>ביטול</Btn>
          </div>
        </Modal>
      )}

      {/* 📧 שליחת-מייל מרוכזת (בקשת-בעלים 26.8) — לולאה על writeMailOutbox
          פר-נמען; כשלים-רכים נספרים בנפרד (המשך-שליחה לשאר). */}
      {bulkMailOpen && (() => {
        const chosen = db.supporters.filter((sp) => selSet.has(sp.id));
        const rows = bulkMailRecipients(chosen);
        return (
          <Modal title={'📧 שליחת-מייל ל-' + rows.length + ' ' + termOf(config, 'nav.supporters', 'תומכים')} onClose={() => setBulkMailOpen(false)}>
            <p style={{ fontSize: 13.5, color: 'var(--ink-soft)', lineHeight: 1.6 }}>
              המייל ייכנס לתור-השליחה (mailOutbox) — כל הנמענים יקבלו את אותו נוסח.
              דדופ לפי-כתובת ⇒ שני-כרטיסים-אותו-מייל = הודעה-אחת.
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 8 }}>
              <label style={{ fontSize: 13, fontWeight: 600 }}>נושא</label>
              <input
                value={bulkMailSubject}
                onChange={(e) => setBulkMailSubject(e.target.value)}
                placeholder="למשל: עדכון לתורמים"
                style={{ width: '100%', padding: '8px 10px', fontSize: 14, borderRadius: 8, border: '1px solid var(--line)' }}
                disabled={bulkMailBusy}
              />
              <label style={{ fontSize: 13, fontWeight: 600 }}>תוכן</label>
              <textarea
                value={bulkMailBody}
                onChange={(e) => setBulkMailBody(e.target.value)}
                rows={7}
                placeholder="גוף המייל…"
                style={{ width: '100%', padding: '8px 10px', fontSize: 14, borderRadius: 8, border: '1px solid var(--line)', resize: 'vertical' }}
                disabled={bulkMailBusy}
              />
            </div>
            <details style={{ marginTop: 8 }}>
              <summary style={{ cursor: 'pointer', fontSize: 12.5, color: 'var(--ink-faint, #8a8378)' }}>
                {'רשימת-הנמענים (' + rows.length + ')'}
              </summary>
              <div style={{ maxHeight: 160, overflowY: 'auto', marginTop: 6, fontSize: 12.5, lineHeight: 1.6 }}>
                {rows.map((r) => (
                  <div key={r.id} style={{ display: 'flex', gap: 8 }}>
                    <span style={{ fontWeight: 600 }}>{r.name}</span>
                    <span dir="ltr" style={{ color: 'var(--ink-faint, #8a8378)' }}>{r.email}</span>
                  </div>
                ))}
              </div>
            </details>
            {bulkMailResult && (
              <p style={{ marginTop: 10, fontSize: 13.5, color: bulkMailResult.fail ? 'var(--warn, #c07a00)' : 'var(--good, #2b7a2b)' }}>
                {'נשלחו ' + bulkMailResult.ok + ' מתוך ' + rows.length + (bulkMailResult.fail ? ' (' + bulkMailResult.fail + ' נכשלו)' : ' ✓')}
              </p>
            )}
            <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
              <Btn
                kind="primary"
                disabled={bulkMailBusy || !rows.length || !bulkMailSubject.trim() || !bulkMailBody.trim()}
                onClick={async () => {
                  setBulkMailBusy(true);
                  setBulkMailResult(null);
                  let ok = 0;
                  let fail = 0;
                  try {
                    const mod = await import('../../store/cloudSync');
                    const subj = bulkMailSubject.trim();
                    const body = bulkMailBody.trim();
                    for (const r of rows) {
                      try {
                        await mod.writeMailOutbox(r.email, subj, body);
                        ok += 1;
                      } catch {
                        fail += 1;
                      }
                    }
                  } finally {
                    setBulkMailBusy(false);
                    setBulkMailResult({ ok, fail });
                    if (ok) toast('📧 נשלחו ' + ok + ' מיילים לתור' + (fail ? ' · ' + fail + ' נכשלו' : ''));
                    else if (fail) toast('⚠️ שליחת-המייל נכשלה');
                  }
                }}
              >
                {bulkMailBusy ? '⏳ שולח…' : '📧 שלח ל-' + rows.length}
              </Btn>
              <Btn onClick={() => setBulkMailOpen(false)} disabled={bulkMailBusy}>סגירה</Btn>
            </div>
          </Modal>
        );
      })()}

      {/* 💬 שליחת-וואטסאפ מרוכזת (בקשת-בעלים 26.8) — wa.me פר-נמען;
          המזכירה רואה מה-נשלח (סימון-מתמיד עד סגירת-המודאל) ולוחצת פתח פר-שורה. */}
      {bulkWaOpen && (() => {
        const chosen = db.supporters.filter((sp) => selSet.has(sp.id));
        const rows = bulkWaRecipients(chosen);
        const text = bulkWaText.trim();
        const sentCount = rows.filter((r) => bulkWaSent.has(r.digits)).length;
        return (
          <Modal title={'💬 וואטסאפ ל-' + rows.length + ' ' + termOf(config, 'nav.supporters', 'תומכים')} onClose={() => setBulkWaOpen(false)}>
            <p style={{ fontSize: 13.5, color: 'var(--ink-soft)', lineHeight: 1.6 }}>
              וואטסאפ **פותח** את הנוסח בכל שורה — לא שולח אוטומטית. המזכירה לוחצת "פתח",
              מוודאת, ולוחצת "שלח" בוואטסאפ. דדופ לפי-טלפון ⇒ שני-כרטיסים-אותו-טלפון = פתיחה-אחת.
            </p>
            <label style={{ fontSize: 13, fontWeight: 600, display: 'block', marginTop: 8 }}>נוסח-ההודעה</label>
            <textarea
              value={bulkWaText}
              onChange={(e) => setBulkWaText(e.target.value)}
              rows={5}
              placeholder="שלום, זו הודעה מהעמותה…"
              style={{ width: '100%', padding: '8px 10px', fontSize: 14, borderRadius: 8, border: '1px solid var(--line)', resize: 'vertical' }}
            />
            <p style={{ marginTop: 8, fontSize: 12.5, color: 'var(--ink-faint, #8a8378)' }}>
              {'נפתחו: ' + sentCount + ' / ' + rows.length}
            </p>
            <div style={{ maxHeight: 300, overflowY: 'auto', marginTop: 6, display: 'flex', flexDirection: 'column', gap: 4 }}>
              {rows.map((r) => {
                const href = waLink(r.phone, text);
                const opened = bulkWaSent.has(r.digits);
                return (
                  <div key={r.id} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 8px', border: '1px solid var(--line, #e6ddce)', borderRadius: 8, background: opened ? 'var(--sel, #eef3ff)' : undefined }}>
                    <span style={{ fontWeight: 600, minWidth: 0, flex: 1, overflow: 'hidden', textOverflow: 'ellipsis' }}>{r.name}</span>
                    <span dir="ltr" style={{ color: 'var(--ink-faint, #8a8378)', fontSize: 12.5 }}>{r.phone}</span>
                    {href ? (
                      <a
                        href={href}
                        target="_blank"
                        rel="noopener noreferrer"
                        onClick={() => setBulkWaSent((prev) => { const next = new Set(prev); next.add(r.digits); return next; })}
                        className="btn"
                        style={{ textDecoration: 'none', fontSize: 12.5, padding: '4px 10px' }}
                      >
                        {opened ? '↻ פתח שוב' : '💬 פתח'}
                      </a>
                    ) : null}
                  </div>
                );
              })}
            </div>
            <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
              <Btn onClick={() => setBulkWaOpen(false)}>סגירה</Btn>
            </div>
          </Modal>
        );
      })()}

      {expOpen && <CustomExport target="supporters" onClose={() => setExpOpen(false)} />}
      {paletteEl}
      {incomingOpen && <IncomingPaymentsModal onClose={() => setIncomingOpen(false)} />}
      {dialerOpen && <DialerModal onClose={() => setDialerOpen(false)} />}
    </div>
  );
}
