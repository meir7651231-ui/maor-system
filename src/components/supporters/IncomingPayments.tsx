/**
 * 💰 תשלומים נכנסים (גל ד׳ "עד-השרת", הרחבת payments) — הרשומות ש-paymentsWebhook
 * כתב אחרי חיוב אצל חברת-הסליקה. המזכירה רואה, ו:
 *  · **🔗 מזג לכרטיס** (19.8) — משייך את העסקה ל-hist של כרטיס-תומך, **בסגנון בדיקת-
 *    הכפילויות** (מועמדים לפי מפתחות + השוואת-שדות תשלום↔כרטיס). לחיובים שהסנכרון
 *    האוטומטי לא התאים (שם שונה/חסר).
 *  · **נרשם ✓** — סימון-טופל בלבד (בלי שיוך), לזרימות הידניות.
 * בלי Functions פרוסות: הרשימה ריקה — המסך ישר אומר זאת.
 */
import { useEffect, useMemo, useState } from 'react';
import { allMembers, useApp } from '../../store/useApp';
import { Btn, Empty, Modal } from '../ui';
import type { IncomingPayment } from '../../store/cloudSync';
import { autoMatchCharges, candidateSupportersForCharge, chargeDedupKey, strongMatchForCharge } from '../../lib/nedarimSync';
import { normId, normPhone } from '../../lib/dedup';
import { normSearch } from '../../lib/validate';
import { integrationSetting, isSuperAdmin, termOf } from '../../lib/config';
import { fmtDate, supCount, totalLabel } from './lib';
import { LostChargesPanel } from './LostCharges';
import { chargesOnCards, withoutTwins } from '../../lib/liveCharges';
import { payBal } from '../courses/lib';
import { enrollPhoneDigits, supPhoneContains, supPhoneVsPay } from './incomingMatch';
import type { Supporter } from '../../types/domain';

const twinsNote = (n: number): string => (n ? ' · ' + n.toLocaleString('he-IL') + ' כנראה כבר נרשמו ביד, ומחכים לאישור בכרטיס' : '');

type CloudMod = typeof import('../../store/cloudSync');

export function IncomingPaymentsModal(props: { onClose: () => void }) {
  const toast = useApp((s) => s.toast);
  const supporters = useApp((s) => s.db.supporters);
  const attachBulk = useApp((s) => s.attachIncomingBulk);
  const config = useApp((s) => s.config);
  const cloudEmail = useApp((s) => s.cloud.user?.email);
  const isManager = useApp((s) => s.cloud.isManager);
  // 🔄 סולה · משיכה-בקליק (21.8, חיווט-כמו-נדרים) — מגודר כתובת-פונקציה (payments.solaPullUrl)
  // + מנהל/מייל-על; ה-xKey בכספת-הענן, הפונקציה קוראת אותו בעצמה (אפס-סוד בדפדפן).
  const solaPullUrl = integrationSetting(config, 'payments', 'solaPullUrl');
  const canPullSola = !!solaPullUrl && (isSuperAdmin(cloudEmail) || isManager);
  // הכרעת-בעלים 23.8: כפתורי-המשיכה מסולה עברו למסך-המנהל (הגדרות ← נתונים ←
  // 🔄 ייבוא תורמים ותורמות) — המסך הזה נשאר לצפייה ורישום בלבד.
  const [mod, setMod] = useState<CloudMod | null>(null);
  const [rows, setRows] = useState<IncomingPayment[]>([]);
  const [loading, setLoading] = useState(true);
  const [mergeFor, setMergeFor] = useState<IncomingPayment | null>(null);
  const [sel, setSel] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // חימוש-פוקע (3.5ש') לפעולות-אצווה ההמוניות (כותבות ל-hist של הרבה כרטיסים).
  const [armed, setArmed] = useState<string | null>(null);
  function armOr(action: string, run: () => void) {
    if (armed !== action) {
      setArmed(action);
      setTimeout(() => setArmed((a) => (a === action ? null : a)), 3500);
      return;
    }
    setArmed(null);
    run();
  }

  async function refresh(m: CloudMod) {
    setLoading(true);
    try {
      setRows(await m.fetchIncomingPayments());
      setError(null);
    } catch (e) {
      // כשל-קריאה אמיתי (הרשאה/רשת) — מבדילים מ"אין תשלומים" כדי לא להטעות.
      setError(String((e as Error)?.message || e));
    }
    setLoading(false);
  }

  const repairCards = useApp((s) => s.repairProviderCards);
  const auditNote = useApp((s) => s.auditNote); // 🐛 C9: פעולות-כסף עם עקבה בלוג
  useEffect(() => {
    let alive = true;
    void import('../../store/cloudSync').then((m) => {
      if (!alive) return;
      setMod(m);
      void refresh(m);
      // 🔧 ריפוי-כרטיסים (23.8, "זה לא נכנס במקום הנכון" + "שם יכנס לשם, טלפון
      // לטלפון"): בפתיחת-המסך — תיקון תווית-הסליקה של מיזוגי-סולה שנרשמו 'נדרים'
      // + מילוי-אם-ריק של פרטי-הקשר בכרטיסים מרשומות-העסקה (כל הסטטוסים, גם
      // handled). אידמפוטנטי ושקט כשאין מה לתקן; מגודר כמו כפתור-המשיכה.
      if (canPullSola) {
        void m.fetchProviderRows('sola').then((provRows) => {
          if (!alive || !provRows.length) return;
          const { relabeled, enriched } = repairCards(provRows, 'סולה');
          if (relabeled || enriched) {
            toast('🔧 ריפוי-סולה: ' + relabeled + ' תוויות-מקור תוקנו · ' + enriched + ' כרטיסים הושלמו פרטים');
          }
        }).catch(() => {});
      }
    });
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- ריצת-פתיחה חד-פעמית
  }, []);

  async function markDone(id: string) {
    if (!mod) return;
    const row = rows.find((r) => r.id === id);
    await mod.markIncomingPayment(id).catch(() => toast('⚠ הסימון נכשל — נסו שוב'));
    auditNote('✓ סימון תשלום-נכנס כטופל', row ? (row.currency || '₪') + row.amount + ' · ' + (row.name || row.reference || id) : id);
    await refresh(mod);
  }

  // אחרי שיוך-לכרטיס: מסמנים את התשלום כטופל (יוצא מהרשימה) ומרעננים.
  // תשלום-חוג יושב בשיבוץ ולא בכרטיס תורם ⇒ מסומן מיד, כמו תמיד (אחרת היה נשאר ברשימה ומזמין קבלה שנייה).
  async function afterMerge(p: IncomingPayment, onCard: boolean) {
    setMergeFor(null);
    if (!onCard) return markDone(p.id);
    await markAttached([p]);
    if (mod) await refresh(mod);
  }

  // ⚠️ תקרת-תצוגה: גיבוי-היסטורי גדול (אלפי ממתינים) ⇒ רינדור כולם מקפיא את
  // הדפדפן (תקרית 19.8). מציגים רק את ה-SHOWN הראשונים; לבּאלק — מסך 🔄 הסנכרון.
  const SHOWN = 300;
  const shown = rows.slice(0, SHOWN);

  const allSelected = shown.length > 0 && shown.every((p) => sel.has(p.id));
  function toggleAll() {
    setSel(allSelected ? new Set() : new Set(shown.map((p) => p.id)));
  }
  function toggle(id: string) {
    setSel((s) => {
      const n = new Set(s);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });
  }
  // 🐛 נחיל-סולה C8: כשלי-סימון נבלעו בשקט — עכשיו נספרים ומדווחים למסך.
  async function markMany(ids: string[]): Promise<number> {
    if (!mod) return ids.length;
    let failed = 0;
    for (let i = 0; i < ids.length; i += 300) {
      await Promise.all(ids.slice(i, i + 300).map((id) => mod.markIncomingPayment(id).catch(() => { failed++; })));
    }
    if (failed) toast('⚠ ' + failed + ' סימונים נכשלו — חלק מהעסקאות יופיעו שוב; נסו שוב');
    return failed;
  }
  /** אחרי שיוך לכרטיס: "טופל" רק כשהחיוב באמת בכרטיס **ובענן** (28.12.2026) — אחרת עדכון שמגיע לפני
   *  השמירה היה מוריד אותו מהכרטיס בזמן שהוא כבר לא ברשימה. לא הסתיים ⇒ נשאר ממתין, ו-App יסמן לבד. */
  async function markAttached(charges: IncomingPayment[]) {
    const instant = charges.filter((c) => !c.amount || !chargeDedupKey(c)); // ביטול / בלי מספר — אין לפי מה לבדוק אחר-כך
    await markMany(instant.map((c) => c.id));
    const rest = charges.filter((c) => !instant.includes(c));
    if (!rest.length) return;
    const until = Date.now() + 20_000;
    while (useApp.getState().cloud.status !== 'synced') {
      if (Date.now() > until) { toast('⏳ נרשם בכרטיס. יירד מהרשימה כשהסנכרון עם הענן יסתיים'); return; }
      await new Promise((r) => setTimeout(r, 250));
    }
    await markMany(chargesOnCards(useApp.getState().db.supporters, rest).map((c) => c.id));
  }
  // בחירה-מרובה → סימון-שנרשמו לכל המסומנים (בלי שיוך).
  async function bulkMark() {
    if (!mod) return;
    const ids = shown.filter((p) => sel.has(p.id)).map((p) => p.id);
    if (!ids.length) return;
    setBusy(true);
    await markMany(ids);
    setSel(new Set());
    await refresh(mod);
    setBusy(false);
    toast('✓ ' + ids.length + ' תשלומים סומנו כנרשמו');
  }
  // בחירה-מרובה → שיוך-אוטומטי-בטוח: כל מסומן שיש לו התאמה-ודאית (מזהה/ת"ז/טלפון/
  // אימייל) מחובר לכרטיס; שם-בלבד נשאר לשיוך-ידני (מונע התאמת-שווא).
  async function bulkAutoMerge() {
    if (!mod) return;
    const chosen = shown.filter((p) => sel.has(p.id));
    if (!chosen.length) return;
    setBusy(true);
    const matched: { supId: string; charge: IncomingPayment }[] = [];
    for (const p of chosen) {
      const m = strongMatchForCharge(p, supporters);
      if (m) matched.push({ supId: m.id, charge: p });
    }
    const items = withoutTwins(matched, supporters);
    const twins = matched.length - items.length;
    const added = items.length ? attachBulk(items) : 0;
    await markAttached(items.map((it) => it.charge)); // רק המחוברים מסומנים handled
    setSel(new Set());
    await refresh(mod);
    setBusy(false);
    const skipped = chosen.length - matched.length;
    toast('🔗 ' + added + ' חוברו אוטומטית' + (skipped ? ' · ' + skipped + ' ללא-התאמה-ודאית (לשיוך ידני)' : '') + twinsNote(twins));
  }

  // 🔗 מיזוג-כל-הממתינים: עובד על **כל** ה-rows (הערימה המלאה, לא רק 300 המוצגים).
  // כך לא-מתאימים בראש-הרשימה כבר לא חוסמים את השאר — כל בעל-התאמה-ודאית מחובר
  // בבת-אחת (autoMatchCharges O(S+M)), ורק נטולי-ההתאמה נשארים לשיוך-ידני.
  async function autoMergeAllPending() {
    if (!mod) return;
    setBusy(true);
    const matched = autoMatchCharges(rows, supporters);
    const items = withoutTwins(matched, supporters);
    const twins = matched.length - items.length;
    const added = items.length ? attachBulk(items) : 0;
    await markAttached(items.map((it) => it.charge as IncomingPayment));
    setSel(new Set());
    await refresh(mod);
    setBusy(false);
    const remaining = rows.length - items.length;
    toast('🔗 ' + added + ' חוברו · ' + (remaining ? remaining.toLocaleString('he-IL') + ' נותרו לשיוך ידני' : 'הרשימה רוקנה') + twinsNote(twins));
  }

  // ✓ סימון **כל** הנותרים כטופל (בלי שיוך) — עובד על כל rows (לא רק 300 המוצגים),
  // לניקוי-ערימה גדולה שאין-לה כרטיס-תואם. במנות markMany הקיים.
  async function markAllRemaining() {
    if (!mod) return;
    setBusy(true);
    const n = rows.length;
    await markMany(rows.map((p) => p.id));
    setSel(new Set());
    await refresh(mod);
    setBusy(false);
    toast('✓ ' + n.toLocaleString('he-IL') + ' תשלומים סומנו כטופלו');
  }

  if (mergeFor) {
    return <MergeView pay={mergeFor} onBack={() => setMergeFor(null)} onMerged={(onCard) => void afterMerge(mergeFor, onCard)} onClose={props.onClose} />;
  }

  return (
    <Modal title="💰 תשלומים נכנסים — ממתינים לרישום" onClose={props.onClose}>
      {loading && <div className="empty">טוען…</div>}
      {!loading && error && (
        <div style={{ border: '1px solid var(--danger, #e05252)', borderRadius: 10, padding: 10, marginBottom: 10, fontSize: 12.5 }}>
          ⚠ שגיאת-חיבור לענן — לא ניתן לטעון את התשלומים (זו <b>לא</b> "אין ממתינים").
          <div style={{ fontSize: 11, color: 'var(--ink-faint)', marginTop: 2 }} dir="ltr">{error}</div>
          <Btn sm onClick={() => mod && void refresh(mod)} disabled={!mod}>נסו שוב</Btn>
        </div>
      )}
      {!loading && !error && rows.length === 0 && (
        <Empty>
          אין תשלומים ממתינים. (הרשימה מתמלאת אוטומטית כשחברת-הסליקה מדווחת —
          דורש את שרת-ההרחבות; ראו RUNBOOK-FUNCTIONS.)
        </Empty>
      )}
      {/* 🔗 מיזוג-אוטומטי של כל הערימה — בקליק אחד, לא רק 300 המוצגים */}
      {!loading && rows.length > 0 && (
        <div style={{ border: '1px solid var(--accent)', borderRadius: 10, padding: 10, marginBottom: 10, display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', background: 'var(--accent-bg, #f0f6ff)' }}>
          <div style={{ flex: 1, minWidth: 180, fontSize: 12.5 }}>
            <b>{rows.length.toLocaleString('he-IL')}</b> תשלומים ממתינים.
            כפתור זה מחבר <b>את כל</b> בעלי-ההתאמה-הוודאית (מזהה/ת״ז/טלפון/אימייל) לכרטיסים בבת-אחת;
            רק נטולי-התאמה יישארו לשיוך ידני.
          </div>
          <Btn kind={armed === 'auto' ? 'danger' : 'primary'} disabled={busy} onClick={() => armOr('auto', () => void autoMergeAllPending())} title="שיוך-אוטומטי של כל הממתינים לכרטיסים לפי התאמה-ודאית">
            {armed === 'auto' ? 'לאשר מיזוג?' : '🔗 מזג אוטומטית את כל הממתינים (' + rows.length.toLocaleString('he-IL') + ')'}
          </Btn>
          <Btn sm kind={armed === 'markall' ? 'danger' : undefined} disabled={busy} onClick={() => armOr('markall', () => void markAllRemaining())} title="סימון כל הנותרים כטופל (בלי שיוך לכרטיס)">
            {armed === 'markall' ? 'לאשר סימון-הכל?' : '✓ סמן הכל כטופל'}
          </Btn>
          {busy && <span style={{ fontSize: 12, color: 'var(--accent)' }}>מעבד…</span>}
        </div>
      )}
      {!loading && !error && <LostChargesPanel />}
      {rows.length > SHOWN && (
        <div style={{ border: '1px solid var(--line)', borderRadius: 10, padding: 10, marginBottom: 10, fontSize: 12.5, color: 'var(--ink-faint)' }}>
          מוצגים {SHOWN} הראשונים בלבד (מתוך {rows.length.toLocaleString('he-IL')}). לשיוך-ידני פרטני —
          גללו ומזגו; לחיבור-המוני השתמשו בכפתור <b>🔗 מזג אוטומטית את כל הממתינים</b> למעלה.
        </div>
      )}
      {/* בחירה-מרובה: בחר-הכל + פעולות-אצווה */}
      {!loading && shown.length > 0 && (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', padding: '6px 0', marginBottom: 4, borderBottom: '2px solid var(--line)' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12.5, cursor: 'pointer', fontWeight: 700 }}>
            <input type="checkbox" checked={allSelected} onChange={toggleAll} style={{ width: 'auto' }} />
            בחר הכל ({shown.length})
          </label>
          {sel.size > 0 && (
            <>
              <span style={{ fontSize: 12, color: 'var(--ink-faint)' }}>· נבחרו {sel.size}</span>
              <Btn sm kind="primary" disabled={busy} onClick={() => void bulkAutoMerge()} title="שיוך-אוטומטי לכרטיסים לפי התאמה-ודאית (מזהה/ת״ז/טלפון/אימייל)">🔗 מזג אוטומטית ({sel.size})</Btn>
              <Btn sm disabled={busy} onClick={() => void bulkMark()} title="סימון-שנרשמו לכל המסומנים (בלי שיוך)">✓ סמן שנרשמו ({sel.size})</Btn>
              <Btn sm disabled={busy} onClick={() => setSel(new Set())}>נקה</Btn>
            </>
          )}
          {busy && <span style={{ fontSize: 12, color: 'var(--accent)' }}>מעבד…</span>}
        </div>
      )}
      {shown.map((p) => (
        <div key={p.id} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '7px 0', borderBottom: '1px solid var(--line)', background: sel.has(p.id) ? 'var(--ok-bg, #eaf6ec)' : 'transparent' }}>
          <input type="checkbox" checked={sel.has(p.id)} onChange={() => toggle(p.id)} style={{ width: 'auto', flexShrink: 0 }} aria-label="בחירת תשלום" />
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ fontWeight: 700 }}>
              {p.currency || '₪'}{Number(p.amount ?? 0).toLocaleString('he-IL')} · {p.name || 'ללא שם'}
              {p.kind === 'refund' ? <span style={{ fontSize: 11, color: 'var(--danger, #e05252)', marginInlineStart: 6 }}>↩️ זיכוי</span> : null}
              {p.kind === 'cancel' ? <span style={{ fontSize: 11, color: 'var(--ink-faint)', marginInlineStart: 6 }}>🚫 ביטול</span> : null}
              {p.kevaId ? <span style={{ fontSize: 11, color: 'var(--accent)', marginInlineStart: 6 }}>🔁 הו״ק</span> : null}
              {p.category ? <span style={{ fontSize: 11, color: 'var(--ink-faint)', marginInlineStart: 6 }}>· {p.category}</span> : null}
            </div>
            <div style={{ fontSize: 12, color: 'var(--ink-faint)' }} dir="ltr">
              {[p.phone, p.email, p.zeout && ('ת"ז ' + p.zeout)].filter(Boolean).join(' · ')}
              {/* 🐛 נחיל-סולה C4: תאריך-העסקה (d), לא תאריך-המשיכה (at) */}
              {p.reference ? ' · ' + p.reference : ''} · {p.d || p.at.slice(0, 10)}
            </div>
          </div>
          <Btn sm kind="primary" onClick={() => setMergeFor(p)} title="שיוך העסקה לכרטיס-תומך (בסגנון בדיקת-כפילויות)">
            🔗 מזג לכרטיס
          </Btn>
          <Btn sm onClick={() => void markDone(p.id)} title="סימון שטופל (בלי שיוך לכרטיס)">
            נרשם ✓
          </Btn>
        </div>
      ))}
      <div style={{ fontSize: 11.5, color: 'var(--ink-faint)', marginTop: 10 }}>
        <b>🔗 מזג לכרטיס</b> = משייך את העסקה להיסטוריית-החיוב של כרטיס-התומך (כמו הסנכרון, ידנית).
        <b> נרשם ✓</b> = רק סימון שטופל, לזרימות הידניות — כדי ששום תשלום לא ילך לאיבוד.
      </div>
    </Modal>
  );
}

/** מסך שיוך-ידני של תשלום לכרטיס — מועמדים לפי מפתחות + השוואת-שדות תשלום↔כרטיס. */
function MergeView(props: { pay: IncomingPayment; onBack: () => void; onMerged: (onCard: boolean) => void; onClose: () => void }) {
  const { pay } = props;
  const supporters = useApp((s) => s.db.supporters);
  const config = useApp((s) => s.config);
  const attach = useApp((s) => s.attachIncomingToSupporter);
  const toast = useApp((s) => s.toast);
  const [q, setQ] = useState('');
  const [armed, setArmed] = useState<string | null>(null);
  // 👪 ניתוב-חוגים (23.8, הכרעת-בעלים: "שהחיוב לא יכנס לתורמים אלא למשפחות
  // על חוגים"): נתיב-יעד שני — תשלום-חוג נרשם על השיבוץ של המשפחה דרך
  // addPayment הקיים (קבלת R- בסדרה הרציפה, כמו ＋קבלת-תשלום בניהול-השיבוץ),
  // ולא נוגע בכרטיסי-התורמים. זיכויים (סכום-שלילי) נשארים בנתיב-התורם.
  const db = useApp((s) => s.db);
  const addPayment = useApp((s) => s.addPayment);
  const [dest, setDest] = useState<'sup' | 'fam'>('sup');
  const payDigits = normPhone(pay.phone || '');
  const enrollRows = useMemo(() => {
    const members = allMembers(db);
    const byId = new Map(members.map((m) => [m.id, m]));
    const courseOf = new Map(db.courses.map((c) => [c.id, c.name]));
    const famOf = new Map(db.families.map((f) => [f.id, f]));
    const qn = normSearch(q);
    const qd = q.replace(/\D/g, '');
    const rows: { en: (typeof db.enrollments)[number]; label: string; sub: string; phoneHit: boolean }[] = [];
    for (const en of db.enrollments) {
      if (en.status === 'wait' || en.endedAt) continue;
      const m = byId.get(en.memberId);
      if (!m) continue;
      const fam = famOf.get(m.famId || '');
      const label = ((m.first || '') + ' ' + (m.famName || '')).trim() || fam?.name || '—';
      const course = courseOf.get(en.courseId) || '';
      const phones = enrollPhoneDigits(m, fam);
      const phoneHit = payDigits.length >= 7 && phones.some((x) => x === payDigits);
      const textHit =
        (qn.length >= 2 && (normSearch(label).includes(qn) || normSearch(course).includes(qn))) ||
        (qd.length >= 3 && phones.some((x) => x.includes(qd)));
      if (q.trim() ? textHit : phoneHit) {
        rows.push({ en, label, sub: course + ' · יתרה ₪' + payBal(en).toLocaleString('he-IL'), phoneHit });
      }
    }
    rows.sort((a, b) => Number(b.phoneHit) - Number(a.phoneHit));
    return rows.slice(0, 10);
  }, [db, q, payDigits]);

  function doPayEnrollment(enId: string, label: string) {
    if (armed !== 'en-' + enId) { setArmed('en-' + enId); return; }
    const res = addPayment(enId, {
      date: pay.d || pay.at.slice(0, 10),
      amount: pay.amount,
      method: 'אשראי · ' + (pay.provider === 'sola' ? 'סולה' : 'נדרים') + (pay.reference ? ' · ' + pay.reference : ''),
    });
    toast(res.ok ? '👪 נרשם תשלום-' + termOf(config, 'entity.course', 'חוג') + ' ל' + label + ' — קבלה ' + (res.rid || '') : 'הרישום נכשל');
    if (res.ok) props.onMerged(false);
  }

  const candidates = useMemo(() => candidateSupportersForCharge(pay, supporters), [pay, supporters]);
  const qn = normSearch(q);
  const qDigits = q.replace(/\D/g, '');
  const searchResults = useMemo(() => {
    if (qn.length < 2 && qDigits.length < 3) return [];
    return supporters
      .filter((s) => (qn.length >= 2 && normSearch(s.name).includes(qn)) || supPhoneContains(s, qDigits))
      .slice(0, 10);
  }, [qn, qDigits, supporters]);
  const list = q.trim() ? searchResults : candidates;

  function doMerge(sp: Supporter) {
    if (armed !== sp.id) { setArmed(sp.id); return; }
    const ok = attach(sp.id, pay);
    toast(ok ? '🔗 העסקה חוברה לכרטיס ' + sp.name : 'העסקה כבר קיימת בכרטיס זה');
    props.onMerged(true);
  }

  const nav = termOf(config, 'nav.supporters', 'תורם');
  const payDate = pay.d || pay.at.slice(0, 10);

  return (
    <Modal title={'🔗 שיוך תשלום ל' + nav} onClose={props.onClose} wide>
      {/* פרטי-העסקה */}
      <div style={{ border: '1px solid var(--accent)', borderRadius: 10, padding: 10, marginBottom: 12 }}>
        <div style={{ fontWeight: 800, fontSize: 15 }}>
          {pay.currency || '₪'}{pay.amount.toLocaleString('he-IL')} · {pay.name || 'ללא שם'}
          {pay.kevaId ? <span style={{ fontSize: 11, color: 'var(--accent)', marginInlineStart: 6 }}>🔁 הו״ק</span> : null}
        </div>
        <div style={{ fontSize: 12, color: 'var(--ink-faint)', marginTop: 2 }} dir="ltr">
          {[pay.phone, pay.email, pay.zeout && ('ת"ז ' + pay.zeout)].filter(Boolean).join(' · ')}
          {pay.reference ? ' · ' + pay.reference : ''} · {fmtDate(payDate)}
        </div>
      </div>

      {/* בורר-יעד (23.8): תרומה⇒כרטיס-תורם · תשלום-חוג⇒שיבוץ-המשפחה (קבלת R-) */}
      {pay.amount > 0 && (
        <div style={{ display: 'flex', gap: 6, marginBottom: 10 }}>
          <Btn sm kind={dest === 'sup' ? 'primary' : undefined} onClick={() => setDest('sup')}>
            {'🎗 תרומה — ל' + nav}
          </Btn>
          <Btn sm kind={dest === 'fam' ? 'primary' : undefined} onClick={() => setDest('fam')} title="רישום כתשלום-חוג על השיבוץ של המשפחה — קבלת R- בסדרה הרציפה, לא נוגע בתורמים">
            {'👪 תשלום ' + termOf(config, 'entity.course', 'חוג') + ' — ל' + termOf(config, 'entity.family', 'משפחה')}
          </Btn>
        </div>
      )}
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={dest === 'fam' ? '🔎 חיפוש ' + termOf(config, 'entity.family', 'משפחה') + '/' + termOf(config, 'entity.course', 'חוג') + ' (שם או טלפון)…' : '🔎 חיפוש ' + nav + ' (שם או טלפון)…'}
          style={{ flex: 1, fontSize: 13, padding: '5px 8px' }}
        />
        <Btn sm onClick={props.onBack}>← חזרה</Btn>
      </div>

      {/* ביקורת-עומק 2.9: תשלום-$ נותב כ-R- בערך-נקוב ב-₪ (Payment בלי cur) — מסלול-המשפחות רק ל-₪ */}
      {dest === 'fam' && pay.currency === '$' && <Empty>{'תשלום בדולר לא ניתן לניתוב כתשלום-' + termOf(config, 'entity.course', 'חוג') + ' בשקלים — רשמו דרך ה' + termOf(config, 'nav.supporters', 'תורמים') + ' (D-)'}</Empty>}
      {dest === 'fam' && pay.amount > 0 && pay.currency !== '$' && (
        <>
          {enrollRows.length === 0 ? (
            <Empty>{'לא נמצאו ' + termOf(config, 'entity.enrollments', 'שיבוצים') + ' תואמים — חפשו לפי שם-משפחה, שם-ילד/ה או טלפון'}</Empty>
          ) : (
            enrollRows.map((r) => (
              <div key={r.en.id} style={{ display: 'flex', alignItems: 'center', gap: 8, border: '1px solid var(--line)', borderRadius: 10, padding: '8px 10px', marginBottom: 6 }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontWeight: 700 }}>{r.label}{r.phoneHit ? <span style={{ fontSize: 11, color: 'var(--accent)', marginInlineStart: 6 }}>📞 טלפון תואם</span> : null}</div>
                  <div style={{ fontSize: 12, color: 'var(--ink-faint)' }}>{r.sub}</div>
                </div>
                <Btn sm kind={armed === 'en-' + r.en.id ? 'danger' : 'primary'} onClick={() => doPayEnrollment(r.en.id, r.label)}
                  title={'רישום ' + (pay.currency || '₪') + pay.amount.toLocaleString('he-IL') + ' כתשלום על השיבוץ — קבלת R- רציפה'}>
                  {armed === 'en-' + r.en.id ? 'לאשר רישום + קבלה?' : '＋ רשום תשלום'}
                </Btn>
              </div>
            ))
          )}
        </>
      )}
      {dest === 'fam' && pay.amount > 0 ? null : (
        <>

      {list.length === 0 ? (
        <Empty>
          {q.trim() ? 'לא נמצא כרטיס תואם לחיפוש.' : 'לא נמצאו מועמדים אוטומטיים — חפשו ' + nav + ' לפי שם/טלפון למעלה.'}
        </Empty>
      ) : (
        <>
          {!q.trim() && <div style={{ fontSize: 12, color: 'var(--ink-faint)', marginBottom: 6 }}>{'מועמדים (לפי מזהה-' + termOf(config, 'entity.supporter', 'תורם') + ' / ת"ז / טלפון / אימייל / שם):'}</div>}
          {list.map((sp) => (
            <div key={sp.id} style={{ border: '1px solid var(--line)', borderRadius: 10, padding: 10, marginBottom: 8 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
                <span style={{ fontWeight: 800, flex: 1 }}>{sp.name}</span>
                <span style={{ fontSize: 12, color: 'var(--ink-faint)' }}>{supCount(sp) + ' · ' + totalLabel(sp)}</span>
              </div>
              {/* השוואת-שדות תשלום↔כרטיס (בסגנון בדיקת-כפילויות) */}
              <CmpRow label="שם" a={pay.name} b={sp.name} match={!!pay.name && normSearch(pay.name) === normSearch(sp.name)} />
              <PhoneCmpRow pay={pay.phone} sp={sp} />
              <CmpRow label="אימייל" a={pay.email || ''} b={sp.email} match={!!pay.email && pay.email.toLowerCase() === (sp.email || '').toLowerCase()} />
              <CmpRow label={'ת"ז'} a={pay.zeout || ''} b={sp.idNum} match={!!normId(pay.zeout) && normId(pay.zeout) === normId(sp.idNum)} />
              <div style={{ marginTop: 8, display: 'flex', gap: 8 }}>
                <Btn sm kind={armed === sp.id ? 'danger' : 'primary'} onClick={() => doMerge(sp)}>
                  {armed === sp.id ? 'לאשר שיוך?' : '🔗 מזג לכאן'}
                </Btn>
                {armed === sp.id && <Btn sm onClick={() => setArmed(null)}>ביטול</Btn>}
              </div>
            </div>
          ))}
        </>
      )}
        </>
      )}

      <div className="modal-actions">
        <Btn onClick={props.onBack}>← חזרה לרשימה</Btn>
      </div>
    </Modal>
  );
}

/** שורת-השוואה: תווית · ערך-בתשלום · ערך-בכרטיס; רקע ירוק כשהם תואמים. */
/** שורת-השוואת-טלפון — מכירה גם את הטלפונים-הנוספים של הכרטיס (phones[]). */
function PhoneCmpRow(props: { pay: string; sp: Supporter }) {
  const r = supPhoneVsPay(props.sp, props.pay);
  return <CmpRow label="טלפון" a={props.pay} b={r.num} match={r.match} />;
}

function CmpRow(props: { label: string; a: string; b: string; match: boolean }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '2px 6px', fontSize: 12.5, borderRadius: 6, background: props.match ? 'var(--ok-bg, #eaf6ec)' : 'transparent' }}>
      <span style={{ width: 56, flexShrink: 0, color: 'var(--ink-faint)', fontWeight: 600 }}>{props.label}</span>
      <span style={{ flex: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} dir="auto">{props.a || '—'}</span>
      <span style={{ color: 'var(--ink-faint)' }}>↔</span>
      <span style={{ flex: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', fontWeight: props.match ? 700 : 400 }} dir="auto">{props.b || '—'}</span>
      {props.match && <span title="תואם" style={{ color: 'var(--ok, #2e7d32)' }}>✓</span>}
    </div>
  );
}
