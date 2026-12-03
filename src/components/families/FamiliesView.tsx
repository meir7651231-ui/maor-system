/**
 * CRM המשפחות — רשימה/גריד (נשמר ב-db.ui.famView), חיפוש חכם (סבלני לשגיאות
 * הקלדה ולתעתיק) + צ'יפים של חיזוי, סינון סטטוס/עיר/קהילה, מיון בלחיצה על
 * כותרת עמודה, שורת סינון-עמודות, פאנל סינון מורחב וגלגל מאתר המשפחות.
 */
import { useDeferredValue, useEffect, useMemo, useState, type KeyboardEvent } from 'react';
import { IncMoreCard, IncMoreRow, incSlice, useIncCap } from '../incremental';
import type { Family } from '../../types/domain';
import { useApp } from '../../store/useApp';
import { useListScrollRestore } from '../../lib/scrollMemory';
import { useRemembered } from '../../lib/filterMemory';
import { featureOn, telephonyOn, termOf, tuitionDemoOn } from '../../lib/config';
import { CallBtn } from '../CallBtn';
import { levenshtein, smartFilter } from '../../lib/search';
import { normSearch } from '../../lib/validate';
import { hebDateFull } from '../../lib/hebrew';
import { ActionsMenu, Btn, Empty, PageHead, Select, TextInput } from '../ui';
import { chipStyle, finderAxisValue, maritalChipStyle, numMatch, STATUS_META, tierOf } from './lib';
import { requestSettingsSection } from '../settings/lib';
import { FamilyFinder } from './FamilyFinder';
import { FamilyForm } from './FamilyForm';
import { FamilyDetail } from './FamilyDetail';

function kidsOf(f: Family) {
  return f.members.filter((m) => !m.isParent);
}

function TierDot(props: { f: Family }) {
  const config = useApp((s) => s.config);
  const tier = tierOf(props.f.cred.score);
  return (
    <span
      title={termOf(config, 'entity.cred', 'מדד אמינות') + ': ' + props.f.cred.score + ' — ' + tier.label}
      style={{
        display: 'inline-block',
        width: 9,
        height: 9,
        borderRadius: 99,
        background: tier.dot,
        flex: 'none',
      }}
    />
  );
}

type SortKey = 'name' | 'phone' | 'kids' | 'courses' | 'status';

const EMPTY_COLF = { name: '', phone: '', kids: '', courses: '', status: 'all', marital: 'all' };

/** מסנני הפאנל המורחב — 'all' = לא מסנן. */
const EMPTY_ADV = { mar: 'all', lang: 'all', sefach: 'all', kids: 'all', enrolled: 'all', tier: 'all' };

const TIER_OPTIONS = [
  { value: 'all', label: 'הכל' },
  { value: 'titan', label: 'טיטאן (950+)' },
  { value: 'lion', label: 'לביאה (800+)' },
  { value: 'pale', label: 'טעון שיפור (500+)' },
  { value: 'red', label: 'סיכון (<500)' },
];

const YES_NO = (yes: string, no: string) => [
  { value: 'all', label: 'הכל' },
  { value: 'yes', label: yes },
  { value: 'no', label: no },
];

export function FamiliesView() {
  const db = useApp((s) => s.db);
  const setDb = useApp((s) => s.setDb);
  const selFamilyId = useApp((s) => s.selFamilyId);
  useListScrollRestore('families', !!selFamilyId); // חזרה מהכרטיס למיקום-הגלילה הקודם (5.9)
  const selectFamily = useApp((s) => s.selectFamily);
  const config = useApp((s) => s.config);
  const go = useApp((s) => s.go);
  const credOn = featureOn(config, 'families.cred');
  const finderOn = featureOn(config, 'families.finder');
  // מתג גריד/רשימה — כבוי ⇒ הכפתור מוסתר (התצוגה נשארת כפי שנשמרה)
  const viewtoggleOn = featureOn(config, 'families.viewtoggle');
  // סינון-עמודות ברשימה — כבוי ⇒ הכפתור ושורת-הסינון מוסתרים
  const colfilterOn = featureOn(config, 'families.colfilter');
  // צ׳יפי חיזוי-חיפוש — כבוי ⇒ שורת "חיזוי:" מוסתרת
  const suggestOn = featureOn(config, 'families.suggest');
  // תג מצב-משפחתי ברשימות — רגיש בחלק מהענפים; כבוי ⇒ מוסתר
  const maritalOn = featureOn(config, 'families.marital');
  // מיון בלחיצה על כותרת — כבוי ⇒ כותרות סטטיות
  const sortOn = featureOn(config, 'families.sort');

  // P3 פריט 18 — קיצור למקטע בהגדרות (⬆ ייבוא / ✓ בדיקת נתונים מהלגאסי).
  // UX סבב-ו׳: ההגדרות מקובצות ללשוניות — בקשת-המיקוד פותחת את הקבוצה הנכונה;
  // הגלילה המושהית נשארת כרשת-ביטחון (אם האחסון חסום והסעיף כבר על המסך).
  function goSettingsSection(sectionId: string) {
    requestSettingsSection(sectionId);
    go('settings');
    setTimeout(() => document.getElementById(sectionId)?.scrollIntoView({ behavior: 'smooth' }), 250);
  }

  const [q, setQ] = useRemembered('fam.q', '');
  // ⚡ מהירות (VISION-LIGHT ‏#4): ההקלדה מיידית; החיפוש-החכם רץ בעדיפות-נדחית.
  const dq = useDeferredValue(q);
  const [status, setStatus] = useRemembered('fam.status', 'all');
  const [city, setCity] = useRemembered('fam.city', 'all');
  const [comm, setComm] = useRemembered('fam.comm', 'all');
  const [sort, setSort] = useRemembered<{ key: SortKey; dir: 1 | -1 } | null>('fam.sort', null);
  const [colFOn, setColFOn] = useRemembered('fam.colFOn', false);
  const [colF, setColF] = useRemembered('fam.colF', EMPTY_COLF);
  const [advOn, setAdvOn] = useRemembered('fam.advOn', false);
  const [adv, setAdv] = useRemembered('fam.adv', EMPTY_ADV);
  const [commMulti, setCommMulti] = useRemembered<string[]>('fam.commMulti', []);
  const [finderOpen, setFinderOpen] = useState(false);
  const [fwLocks, setFwLocks] = useState<Record<string, string>>({});
  const [fwRot, setFwRot] = useState(0);
  const [formOpen, setFormOpen] = useState(false);
  // ⚡ ציור-מדורג (VISION-LIGHT ‏#15) — חלון-שגדל-בגלילה; הלוגיקה על הרשימה המלאה.
  const inc = useIncCap(JSON.stringify([dq, status, city, comm, commMulti, colF, adv, sort, fwLocks, finderOpen]));

  // בקשת "משפחה חדשה" מהכרום (כותרת צֹהַר / פעולות מהירות) — אותו טופס בדיוק
  const famFormReq = useApp((s) => s.famFormReq);
  const ackFamilyForm = useApp((s) => s.ackFamilyForm);
  // שער-הצטרפות · פאזה 3: טיוטת-שיבוץ מפנייה — נצרכת ע"י FamilyForm (טלפון+הערה ממולאים)
  const enrollDraft = useApp((s) => s.enrollDraft);
  const ackEnrollDraft = useApp((s) => s.ackEnrollDraft);
  useEffect(() => {
    if (famFormReq) {
      setFormOpen(true);
      ackFamilyForm();
    }
  }, [famFormReq, ackFamilyForm]);

  // אריחי הדרגות במדדי הבית (P2 פער 20) — כניסה עם סינון דרגת אמינות מוכן
  const famTierReq = useApp((s) => s.famTierReq);
  const ackFamiliesTier = useApp((s) => s.ackFamiliesTier);
  useEffect(() => {
    if (famTierReq) {
      setAdv({ ...EMPTY_ADV, tier: famTierReq });
      setAdvOn(true);
      ackFamiliesTier();
    }
  }, [famTierReq, ackFamiliesTier]);

  // ספירת שיבוצים לכל משפחה — נבנית פעם אחת לכל שינוי db במקום סריקת
  // db.enrollments המלאה בכל קריאה של famEnrollments (סינון 116/123 + מיון 147
  // + כל שורה מוצגת 455/506) — מונע O(F×E) בכל הקשה על שדה חיפוש/סינון.
  const enrollCount = useMemo(() => {
    const m2f = new Map<string, string>();
    for (const f of db.families) for (const m of f.members) m2f.set(m.id, f.id);
    const cnt = new Map<string, number>();
    for (const e of db.enrollments) {
      // עמודת/סינון/מיון "חוגים" = השתתפות חיה בלבד (active+paused) — 'ended' כבר
      // לא משתתף ו-'wait' עדיין לא; ספירתם ניפחה את המונה (כמו famLiveEnrollments).
      if (e.status === 'ended' || e.status === 'wait') continue;
      const fid = m2f.get(e.memberId);
      if (fid) cnt.set(fid, (cnt.get(fid) || 0) + 1);
    }
    return cnt;
  }, [db]);

  const selected = db.families.find((f) => f.id === selFamilyId);
  // ⚠️ hooks לפני ה-return המוקדם (React #300 — נחיל ב׳: ה-useMemo ישב אחרי `if (selected) return` והקריס פתיחת-כרטיס)
  // צ'יפים של חיזוי — השלמת המילה האחרונה משמות/ערים/קהילות קיימים
  // ⚡ swarm-b P6: ממואיז על q (לא dq — הצ׳יפים עוקבים אחר ההקלדה במכוון) + db.families;
  // הדגל כבוי ⇒ ריק בלי סריקת-משפחות בכל הקשה.
  const suggests = useMemo(() => {
    if (!suggestOn) return [];
    const lastTok = normSearch(q.trim().split(/\s+/).pop() ?? '');
    const out: string[] = [];
    if (lastTok) {
      const seen = new Set<string>();
      outer: for (const f of db.families) {
        for (const t of [f.name, f.father, f.mother, f.city, f.community, ...f.members.map((m) => m.first)]) {
          if (!t) continue;
          const nt = normSearch(t);
          if (!nt || nt === lastTok || seen.has(nt)) continue;
          if (nt.startsWith(lastTok) || (lastTok.length >= 3 && levenshtein(lastTok, nt) <= 1)) {
            seen.add(nt);
            out.push(t);
            if (out.length >= 7) break outer;
          }
        }
      }
    }
    return out;
  }, [q, db.families, suggestOn]);
  if (selected) return <FamilyDetail family={selected} />;

  const famView = db.ui.famView;
  const toggleView = () =>
    setDb((d) => ({ ui: { ...d.ui, famView: d.ui.famView === 'grid' ? 'list' : 'grid' } }));

  const prefiltered = db.families.filter((f) => {
    if (status !== 'all' && f.status !== status) return false;
    if (city !== 'all' && f.city !== city) return false;
    if (comm !== 'all' && f.community !== comm) return false;
    if (commMulti.length && !commMulti.includes(f.community)) return false;
    // גלגל המאתר פתוח — נעילותיו מסננות את הטבלה חי
    if (finderOpen && !Object.entries(fwLocks).every(([k, v]) => finderAxisValue(db, f, k) === v)) return false;
    // שורת סינון-עמודות
    if (colF.name.trim() && !normSearch([f.name, f.father, f.mother].join(' ')).includes(normSearch(colF.name))) return false;
    if (colF.phone.trim()) {
      const pd = colF.phone.replace(/\D/g, '');
      if (!pd || !((f.phone || '') + (f.phone2 || '')).replace(/\D/g, '').includes(pd)) return false;
    }
    if (!numMatch(colF.kids, kidsOf(f).length)) return false;
    if (!numMatch(colF.courses, enrollCount.get(f.id) || 0)) return false;
    if (colF.status !== 'all' && f.status !== colF.status) return false;
    if (colF.marital !== 'all' && (f.maritalStatus || '') !== colF.marital) return false;
    // הפאנל המורחב
    if (adv.mar !== 'all' && (f.maritalStatus || '') !== adv.mar) return false;
    if (adv.lang !== 'all' && (f.language || '') !== adv.lang) return false;
    if (adv.sefach !== 'all' && f.fullSefach !== (adv.sefach === 'yes')) return false;
    if (adv.kids !== 'all' && kidsOf(f).length > 0 !== (adv.kids === 'yes')) return false;
    if (adv.enrolled !== 'all' && (enrollCount.get(f.id) || 0) > 0 !== (adv.enrolled === 'yes')) return false;
    if (adv.tier !== 'all' && tierOf(f.cred?.score ?? 700).key !== adv.tier) return false;
    return true;
  });
  // חיפוש חכם — סבלני לשגיאות הקלדה ולתעתיק עברית/לועזית
  const idSearch = tuitionDemoOn(config);
  const searched = dq.trim()
    ? smartFilter(dq, prefiltered, (f) =>
        [
          f.name,
          f.father,
          f.mother,
          f.city,
          f.community,
          (f.phone || '').replace(/\D/g, ''),
          (f.phone2 || '').replace(/\D/g, ''),
          ...f.members.map((m) => m.first),
          // חיפוש לפי ת״ז — הדמיה בלבד (דמו-מולבש); אצל לקוח אמיתי ביט-זהה
          ...(idSearch ? [f.fatherId, f.motherId] : []),
        ].filter(Boolean),
      )
    : prefiltered;

  const sortVal = (f: Family, key: SortKey): string | number =>
    key === 'name' ? f.name
    : key === 'phone' ? f.phone || ''
    : key === 'kids' ? kidsOf(f).length
    : key === 'courses' ? enrollCount.get(f.id) || 0
    : { active: 0, pending: 1, inactive: 2 }[f.status] ?? 3;
  const filtered = sort
    ? [...searched].sort((a, b) => {
        const va = sortVal(a, sort.key);
        const vb = sortVal(b, sort.key);
        const c = typeof va === 'string' ? va.localeCompare(String(vb), 'he') : va - (vb as number);
        return c * sort.dir;
      })
    : searched;

  // ⚡ ‏#15: החלון-לציור — הסיכומים/הבחירה נשארים על `filtered` המלאה
  const shownFams = incSlice(filtered, inc.cap);

  const clickSort = (key: SortKey) =>
    setSort((s) => (s?.key === key ? { key, dir: s.dir === 1 ? -1 : 1 } : { key, dir: 1 }));

  const applySuggest = (t: string) => {
    const parts = q.trim().split(/\s+/);
    parts[parts.length - 1] = t;
    setQ(parts.join(' ') + ' ');
  };

  const cityOptions = [...new Set(db.families.map((f) => f.city).filter(Boolean))];
  const commOptions = [...new Set(db.families.map((f) => f.community).filter(Boolean))];
  const marOptions = [...new Set(db.families.map((f) => f.maritalStatus).filter(Boolean))];
  const langOptions = [...new Set(db.families.map((f) => f.language).filter(Boolean))];
  const totalKids = filtered.reduce((a, f) => a + kidsOf(f).length, 0);

  const colFActive = colF.name.trim() !== '' || colF.phone.trim() !== '' || colF.kids.trim() !== '' || colF.courses.trim() !== '' || colF.status !== 'all' || colF.marital !== 'all';
  const advCount =
    Object.values(adv).filter((v) => v !== 'all').length + (commMulti.length ? 1 : 0);

  const clearAll = () => {
    setQ('');
    setStatus('all');
    setCity('all');
    setComm('all');
    setColF(EMPTY_COLF);
    setAdv(EMPTY_ADV);
    setCommMulti([]);
    setSort(null);
  };

  /** החלת נעילות הגלגל על המסננים הרגילים — כמו fwApply במקור. */
  const applyFinder = () => {
    const l = fwLocks;
    const stRev: Record<string, string> = { פעילה: 'active', ממתינה: 'pending', 'לא פעילה': 'inactive' };
    const tierRev: Record<string, string> = { טיטאן: 'titan', לביאה: 'lion', 'טעון שיפור': 'pale', 'סיכון נטישה': 'red' };
    if (l.city) setCity(l.city);
    if (l.comm) setComm(l.comm);
    if (l.status) setStatus(stRev[l.status] ?? 'all');
    setAdv({
      mar: l.marital && l.marital !== 'לא ידוע' ? l.marital : 'all',
      lang: l.lang ?? 'all',
      sefach: l.sefach ? (l.sefach === 'קיים' ? 'yes' : 'no') : 'all',
      kids: l.kids ? (l.kids === 'עם ילדים' ? 'yes' : 'no') : 'all',
      enrolled: l.enrolled ? (l.enrolled === 'משתתפות בחוגים' ? 'yes' : 'no') : 'all',
      tier: l.cred ? (tierRev[l.cred] ?? 'all') : 'all',
    });
    setAdvOn(true);
    setFinderOpen(false);
    setFwLocks({});
  };

  const openRowKey = (id: string) => (e: KeyboardEvent<HTMLElement>) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      selectFamily(id);
    }
  };

  // families.sort כבוי ⇒ כותרת סטטית (בלי קליק-מיון ובלי חצים)
  const thSort = (key: SortKey, label: string) =>
    sortOn ? (
      <th
        onClick={() => clickSort(key)}
        title="מיון לפי העמודה — לחיצה נוספת הופכת כיוון"
        style={{ cursor: 'pointer', userSelect: 'none', whiteSpace: 'nowrap' }}
      >
        {label}{' '}
        <span style={{ fontSize: 10, opacity: sort?.key === key ? 1 : 0.35 }}>
          {sort?.key === key ? (sort.dir === 1 ? '▲' : '▼') : '↕'}
        </span>
      </th>
    ) : (
      <th style={{ whiteSpace: 'nowrap' }}>{label}</th>
    );

  const colInput = (field: 'name' | 'phone' | 'kids' | 'courses', placeholder: string) => (
    <th style={{ padding: '4px 8px' }}>
      <input
        value={colF[field]}
        onChange={(e) => setColF({ ...colF, [field]: e.target.value })}
        placeholder={placeholder}
        style={{ width: '100%', minWidth: 64, padding: '5px 8px', fontSize: 12 }}
      />
    </th>
  );

  return (
    <div>
      <PageHead
        title={termOf(config, 'nav.families', 'משפחות')}
        sub={filtered.length + ' ' + termOf(config, 'nav.families', 'משפחות') + ' · ' + totalKids + ' ילדים'}
        actions={
          <>
            {viewtoggleOn && (
              <Btn onClick={toggleView} title="החלפת תצוגה: רשימה / גריד">
                {famView === 'grid' ? '☰ רשימה' : '▦ גריד'}
              </Btn>
            )}
            {/* UX סבב-ד׳: הפעולות האדמיניסטרטיביות הנדירות בתפריט ⋯ — אפס אובדן-יכולת */}
            <ActionsMenu
              title={'עוד פעולות — ' + termOf(config, 'nav.families', 'משפחות')}
              items={[
                featureOn(config, 'settings.dedup') && {
                  label: '🔀 זיהוי ומיזוג כפולות',
                  onClick: () => { window.location.hash = '#dedup'; },
                },
                featureOn(config, 'families.shortcuts') && featureOn(config, 'settings.import') && {
                  label: '⬆ ייבוא נתונים (בהגדרות)',
                  onClick: () => goSettingsSection('sec-import'),
                },
                featureOn(config, 'families.shortcuts') && featureOn(config, 'settings.audit') && {
                  label: '✓ בדיקת תקינות נתונים (בהגדרות)',
                  onClick: () => goSettingsSection('sec-audit'),
                },
              ]}
            />
            <Btn kind="primary" onClick={() => setFormOpen(true)}>
              ➕ הוספת {termOf(config, 'entity.family', 'משפחה')}
            </Btn>
          </>
        }
      />

      <div style={{ display: 'flex', gap: 10, marginBottom: 14, flexWrap: 'wrap' }}>
        <div style={{ flex: '1 1 260px', minWidth: 220 }}>
          <TextInput
            value={q}
            onChange={setQ}
            placeholder={'חיפוש לפי שם ' + termOf(config, 'entity.family', 'משפחה') + ', הורה, ילד או טלפון…'}
            ariaLabel="חיפוש"
          />
        </div>
        <Select
          value={status}
          onChange={setStatus}
          ariaLabel="סטטוס"
          options={[
            { value: 'all', label: 'כל הסטטוסים' },
            { value: 'active', label: 'פעילה' },
            { value: 'pending', label: 'ממתינה' },
            { value: 'inactive', label: 'לא פעילה' },
          ]}
        />
        <Select
          value={city}
          onChange={setCity}
          ariaLabel="עיר"
          options={[{ value: 'all', label: 'כל הערים' }, ...cityOptions.map((c) => ({ value: c, label: c }))]}
        />
        <Select
          value={comm}
          onChange={setComm}
          ariaLabel="קהילה"
          options={[{ value: 'all', label: 'כל הקהילות' }, ...commOptions.map((c) => ({ value: c, label: c }))]}
        />
        {famView === 'list' && colfilterOn && (
          <Btn
            onClick={() => setColFOn(!colFOn)}
            title={'שורת סינון מתחת לכל עמודה: שם, טלפון, ילדים (3 / 3+ / 2-4), ' + termOf(config, 'nav.courses', 'חוגים') + ' וסטטוס'}
            kind={colFOn || colFActive ? 'primary' : undefined}
          >
            ⏷ סינון עמודות
          </Btn>
        )}
        {featureOn(config, 'families.filter') && (
          <Btn
            onClick={() => setAdvOn(!advOn)}
            title={'מסננים מתקדמים: מצב משפחתי, שפה, ספח, ילדים, ' + termOf(config, 'nav.courses', 'חוגים') + ' ומדד אמינות'}
            kind={advOn || advCount > 0 ? 'primary' : undefined}
          >
            ✦ סינון מורחב{advCount > 0 ? ' · ' + advCount : ''}
          </Btn>
        )}
        {finderOn && (
          <Btn
            onClick={() => {
              setFinderOpen(!finderOpen);
              if (finderOpen) setFwLocks({});
            }}
            title={'מאתר ה' + termOf(config, 'nav.families', 'משפחות') + ' — הגלגל נפתח כאן בדף והטבלה מסתננת חי'}
            kind={finderOpen ? 'primary' : undefined}
          >
            🎡 מאתר ה{termOf(config, 'nav.families', 'משפחות')}
          </Btn>
        )}
      </div>

      {suggestOn && suggests.length > 0 && (
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', margin: '-6px 0 12px', alignItems: 'center' }}>
          <span style={{ fontSize: 10.5, fontWeight: 800, color: 'var(--ink-faint)' }}>חיזוי:</span>
          {suggests.map((t) => (
            <button key={t} type="button" className="chip" onClick={() => applySuggest(t)}>
              {t}
            </button>
          ))}
        </div>
      )}

      {advOn && (
        <div
          className="card"
          style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'flex-end', marginBottom: 14, padding: '12px 14px' }}
        >
          <div className="field" style={{ margin: 0 }}>
            <label>מצב משפחתי</label>
            <Select
              value={adv.mar}
              onChange={(v) => setAdv({ ...adv, mar: v })}
              options={[{ value: 'all', label: 'הכל' }, ...marOptions.map((m) => ({ value: m, label: m }))]}
            />
          </div>
          <div className="field" style={{ margin: 0 }}>
            <label>שפה מדוברת</label>
            <Select
              value={adv.lang}
              onChange={(v) => setAdv({ ...adv, lang: v })}
              options={[{ value: 'all', label: 'הכל' }, ...langOptions.map((l) => ({ value: l, label: l }))]}
            />
          </div>
          <div className="field" style={{ margin: 0 }}>
            <label>ספח מלא</label>
            <Select value={adv.sefach} onChange={(v) => setAdv({ ...adv, sefach: v })} options={YES_NO('קיים ✓', 'חסר')} />
          </div>
          <div className="field" style={{ margin: 0 }}>
            <label>ילדים רשומים</label>
            <Select value={adv.kids} onChange={(v) => setAdv({ ...adv, kids: v })} options={YES_NO('עם ילדים', 'בלי ילדים')} />
          </div>
          <div className="field" style={{ margin: 0 }}>
            <label>השתתפות ב{termOf(config, 'nav.courses', 'חוגים')}</label>
            <Select
              value={adv.enrolled}
              onChange={(v) => setAdv({ ...adv, enrolled: v })}
              options={YES_NO('משתתפות', 'לא משתתפות')}
            />
          </div>
          {credOn && (
            <div className="field" style={{ margin: 0 }}>
              <label>מדד אמינות</label>
              <Select value={adv.tier} onChange={(v) => setAdv({ ...adv, tier: v })} options={TIER_OPTIONS} />
            </div>
          )}
          {commOptions.length > 1 && (
            <div style={{ flexBasis: '100%', display: 'flex', flexWrap: 'wrap', gap: 6, alignItems: 'center' }}>
              <span style={{ fontSize: 11, fontWeight: 800, color: 'var(--ink-faint)' }}>תת-קהילות (בחירה מרובה):</span>
              {commOptions.map((c) => {
                const on = commMulti.includes(c);
                return (
                  <button
                    key={c}
                    type="button"
                    className={'chip' + (on ? ' on' : '')}
                    onClick={() => setCommMulti(on ? commMulti.filter((x) => x !== c) : [...commMulti, c])}
                  >
                    {on ? '✓ ' : ''}
                    {c}
                  </button>
                );
              })}
            </div>
          )}
          <Btn onClick={clearAll} kind="danger" sm>
            נקה הכל
          </Btn>
        </div>
      )}

      {finderOn && finderOpen && (
        <FamilyFinder
          db={db}
          locks={fwLocks}
          rot={fwRot}
          onLocks={(locks, spin) => {
            setFwLocks(locks);
            setFwRot((r) => r + spin);
          }}
          onApply={applyFinder}
          onClose={() => {
            setFinderOpen(false);
            setFwLocks({});
          }}
          onOpenFamily={selectFamily}
        />
      )}

      {db.families.length === 0 ? (
        <Empty>
          עדיין אין {termOf(config, 'nav.families', 'משפחות')} במערכת — הוסיפו עם "➕ הוספת{' '}
          {termOf(config, 'entity.family', 'משפחה')}"
        </Empty>
      ) : filtered.length === 0 ? (
        <Empty>לא נמצאו {termOf(config, 'nav.families', 'משפחות')} התואמות את החיפוש והסינון</Empty>
      ) : famView === 'grid' ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: 12 }}>
          {shownFams.map((f) => {
            const st = STATUS_META[f.status] ?? STATUS_META.active; // סטטוס לא-מוכר ⇒ לא קורסים
            const kids = kidsOf(f);
            const parents = [f.father, f.mother].filter(Boolean).join(' ו');
            return (
              <div
                key={f.id}
                className="card"
                role="button"
                tabIndex={0}
                onClick={() => selectFamily(f.id)}
                onKeyDown={openRowKey(f.id)}
                style={{ cursor: 'pointer' }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
                  {credOn && <TierDot f={f} />}
                  <span style={{ fontWeight: 700, fontSize: 15, flex: 1 }}>
                    {termOf(config, 'entity.familyOf', 'משפחת')} {f.name}
                  </span>
                  <span style={chipStyle(st.bg, st.c)}>{st.label}</span>
                </div>
                <div style={{ fontSize: 13, color: 'var(--ink-soft)', display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                  <span>{[parents, f.city].filter(Boolean).join(' · ') || '—'}</span>
                  {maritalOn && f.maritalStatus && <span style={maritalChipStyle(f.maritalStatus)}>{f.maritalStatus}</span>}
                </div>
                <div style={{ fontSize: 12, color: 'var(--ink-faint)', marginTop: 4 }}>
                  {kids.length} ילדים · {enrollCount.get(f.id) || 0} {termOf(config, 'nav.courses', 'חוגים')}
                  {f.createdAt ? ' · נרשמה ' + hebDateFull(f.createdAt) : ''}
                </div>
              </div>
            );
          })}
          <IncMoreCard shown={shownFams.length} total={filtered.length} refCb={inc.ref} />
        </div>
      ) : (
        <div className="card" style={{ padding: 0, overflowX: 'auto', overflowY: 'hidden' }}>
          <table className="table">
            <thead>
              <tr>
                {thSort('name', termOf(config, 'entity.family', 'משפחה'))}
                <th>מצב משפחתי</th>
                <th>הורים</th>
                {thSort('phone', 'טלפון')}
                {thSort('kids', 'ילדים')}
                {thSort('courses', termOf(config, 'nav.courses', 'חוגים'))}
                {thSort('status', 'סטטוס')}
              </tr>
              {colfilterOn && colFOn && (
                <tr>
                  {colInput('name', 'שם/הורה…')}
                  <th style={{ padding: '4px 8px' }}>
                    <select
                      value={colF.marital ?? 'all'}
                      onChange={(e) => setColF({ ...colF, marital: e.target.value })}
                      style={{ width: '100%', padding: '5px 6px', fontSize: 12 }}
                    >
                      <option value="all">הכל</option>
                      {marOptions.map((m) => (
                        <option key={m} value={m}>{m}</option>
                      ))}
                    </select>
                  </th>
                  <th />
                  {colInput('phone', 'טלפון…')}
                  {colInput('kids', '3 / 3+ / 2-4')}
                  {colInput('courses', '1 / 1+')}
                  <th style={{ padding: '4px 8px' }}>
                    <select
                      value={colF.status}
                      onChange={(e) => setColF({ ...colF, status: e.target.value })}
                      style={{ width: '100%', padding: '5px 6px', fontSize: 12 }}
                    >
                      <option value="all">הכל</option>
                      <option value="active">פעילה</option>
                      <option value="pending">ממתינה</option>
                      <option value="inactive">לא פעילה</option>
                    </select>
                  </th>
                </tr>
              )}
            </thead>
            <tbody>
              {shownFams.map((f) => {
                const st = STATUS_META[f.status] ?? STATUS_META.active; // סטטוס לא-מוכר ⇒ לא קורסים
                const kids = kidsOf(f);
                const kidsLine = kids.length
                  ? kids
                      .slice(0, 3)
                      .map((m) => m.first)
                      .join(', ') + (kids.length > 3 ? ' +' + (kids.length - 3) : '')
                  : '—';
                const enrolls = enrollCount.get(f.id) || 0;
                return (
                  <tr
                    key={f.id}
                    onClick={() => selectFamily(f.id)}
                    onKeyDown={openRowKey(f.id)}
                    tabIndex={0}
                    style={{ cursor: 'pointer' }}
                  >
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
                        {credOn && <TierDot f={f} />}
                        <span style={{ fontWeight: 700 }}>
                          {termOf(config, 'entity.familyOf', 'משפחת')} {f.name}
                        </span>
                      </div>
                      <div style={{ fontSize: 12, color: 'var(--ink-faint)' }}>{kidsLine}</div>
                    </td>
                    <td>{maritalOn && f.maritalStatus ? <span style={maritalChipStyle(f.maritalStatus)}>{f.maritalStatus}</span> : '—'}</td>
                    <td>{[f.father, f.mother].filter(Boolean).join(' ו') || '—'}</td>
                    <td style={{ direction: 'ltr', textAlign: 'right' }}>
                      {telephonyOn(config) && f.phone ? <><CallBtn phone={f.phone} title={'חיוג ל' + f.name} />{' '}</> : null}
                      {f.phone || '—'}
                    </td>
                    <td>{kids.length}</td>
                    <td>{enrolls || '—'}</td>
                    <td>
                      <span style={chipStyle(st.bg, st.c)}>{st.label}</span>
                    </td>
                  </tr>
                );
              })}
              <IncMoreRow shown={shownFams.length} total={filtered.length} refCb={inc.ref} colSpan={8} />
            </tbody>
          </table>
        </div>
      )}

      {formOpen && <FamilyForm family={null} draft={enrollDraft} onClose={() => { setFormOpen(false); ackEnrollDraft(); }} />}
    </div>
  );
}
