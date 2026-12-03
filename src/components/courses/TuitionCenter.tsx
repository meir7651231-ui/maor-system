/**
 * 🏦 מרכז שכר-לימוד — **הדמיה בלבד** (3.12.2026, דמו-מולבש ‎?org=demo-tt‎ לתלמוד-תורה).
 * מציג איך ייראו חיוב-חודשי / הוראות-קבע+מס״ב / צ׳קים / אשראי / הודעות-להורים. הכפתורים
 * קיימים אך **אינם מבצעים פעולה** — רק הודעה. אפס כתיבה ל-store, אפס כסף/קבלות.
 * מגודר בקורא ב-tuitionDemoOn(config) — רק בדמו-המולבש ‎?org=demo-tt‎;
 * לעולם לא נראה אצל לקוח אמיתי.
 */
import { useMemo, useState } from 'react';
import { useApp } from '../../store/useApp';
import { Btn, Modal } from '../ui';

type Method = 'הוראת קבע' | 'אשראי' | 'צ׳ק' | 'מזומן';
const METHODS: Method[] = ['הוראת קבע', 'אשראי', 'צ׳ק', 'מזומן'];
const BANKS = ['פאג״י', 'מרכנתיל', 'הפועלים', 'לאומי', 'דיסקונט', 'מזרחי טפחות'];
const TABS = ['חיוב חודשי', 'הוראות קבע ומס״ב', 'צ׳קים', 'אשראי', 'הודעות להורים'] as const;
const nis = (n: number) => '₪' + Math.round(n).toLocaleString('en-US');
/** גיבוב דטרמיניסטי קטן — נתוני-הדמיה יציבים בין רינדורים (בלי Math.random). */
const hash = (s: string) => {
  let h = 7;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 1000003;
  return h;
};

export function TuitionCenter(props: { onClose: () => void }) {
  const families = useApp((s) => s.db.families);
  const enrollments = useApp((s) => s.db.enrollments);
  const toast = useApp((s) => s.toast);
  const [tab, setTab] = useState<(typeof TABS)[number]>('חיוב חודשי');
  const demo = (what: string) => toast('🧪 הדמיה — ' + what);

  const rows = useMemo(() => {
    return families
      .map((f) => {
        const ens = enrollments.filter((e) => f.members.some((m) => m.id === e.memberId));
        const due = ens.reduce((a, e) => a + (e.totalDue || 0), 0);
        const paid = ens.reduce((a, e) => a + (e.payments || []).reduce((x, p) => x + p.amount, 0), 0);
        const h = hash(f.id);
        const method = ((ens[0]?.payments?.[0]?.method as Method) || METHODS[h % 4]) as Method;
        return {
          id: f.id,
          name: `${f.name} · ${f.father || ''}`,
          kids: ens.length,
          monthly: Math.round(due / 4),
          debt: Math.max(0, due - paid),
          method: METHODS.includes(method) ? method : 'מזומן',
          bank: BANKS[h % BANKS.length],
          card: String(1000 + (h % 9000)),
          exp: ['12/26', '01/27', '08/27', '05/28', '02/29'][h % 5],
          chk: 100200 + (h % 800000),
        };
      })
      .filter((r) => r.kids > 0);
  }, [families, enrollments]);
  const by = (m: Method) => rows.filter((r) => r.method === m);
  const sum = (l: { monthly: number }[]) => l.reduce((a, r) => a + r.monthly, 0);
  const hok = by('הוראת קבע');
  const cc = by('אשראי');
  const chk = by('צ׳ק');

  const kpi = (v: string | number, label: string, bad?: boolean) => (
    <div className="card" style={{ padding: '10px 14px', minWidth: 130, flex: '1 1 130px' }}>
      <div style={{ fontSize: 22, fontWeight: 800, color: bad ? 'var(--danger, #c0392b)' : undefined }}>{v}</div>
      <div style={{ fontSize: 12.5, opacity: 0.7 }}>{label}</div>
    </div>
  );
  const kpis = (...k: React.ReactNode[]) => <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, margin: '10px 0' }}>{k}</div>;
  const tbl = (head: string[], body: React.ReactNode) => (
    <div className="card" style={{ padding: 0, overflowX: 'auto' }}>
      <table className="table">
        <thead>
          <tr>{head.map((h) => <th key={h}>{h}</th>)}</tr>
        </thead>
        <tbody>{body}</tbody>
      </table>
    </div>
  );
  const bar = (title: string, ...btns: React.ReactNode[]) => (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
      <b style={{ fontSize: 15, marginInlineEnd: 'auto' }}>{title}</b>
      {btns}
    </div>
  );

  return (
    <Modal title="🏦 שכר לימוד — חיוב וגבייה" onClose={props.onClose} wide>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 12 }} role="tablist">
        {TABS.map((t) => (
          <button key={t} type="button" role="tab" aria-selected={tab === t} className={'btn sm' + (tab === t ? ' primary' : '')} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>

      {tab === 'חיוב חודשי' && (
        <>
          {bar('חיובי טבת תשפ״ז', <Btn key="a" kind="primary" onClick={() => demo('כאן יופקו חיובי החודש לכל התלמידים')}>▶ הפקת חיובי החודש</Btn>)}
          <div style={{ fontSize: 13.5, opacity: 0.75, marginTop: 4 }}>
            פעם בחודש נוצר לכל תלמיד החיוב שלו — מחיר מלא, אחים או מלגה — ומתחלק לפי אמצעי התשלום של המשפחה.
          </div>
          {kpis(...METHODS.map((m) => <span key={m} style={{ display: 'contents' }}>{kpi(nis(sum(by(m))), `${m} · ${by(m).length} משפחות`)}</span>))}
          {tbl(
            ['חודש', 'הופק', 'חיובים', 'סכום', 'נגבה', ''],
            ['כסלו', 'חשוון', 'תשרי'].map((mn, i) => (
              <tr key={mn}>
                <td><b>{mn} תשפ״ז</b></td>
                <td>10/{11 - i}/2026</td>
                <td>{rows.reduce((a, r) => a + r.kids, 0)}</td>
                <td>{nis(sum(rows))}</td>
                <td>{[94, 97, 99][i]}%</td>
                <td><Btn sm onClick={() => demo('כאן ייפתח פירוט ההרצה')}>פירוט</Btn></td>
              </tr>
            )),
          )}
        </>
      )}

      {tab === 'הוראות קבע ומס״ב' && (
        <>
          {bar(
            'הוראות קבע',
            <Btn key="a" kind="primary" onClick={() => demo('כאן יופק קובץ מס״ב פתוח לעריכה')}>📄 הפקת קובץ מס״ב</Btn>,
            <Btn key="b" onClick={() => demo('כאן ייקלט קובץ החזרות מהבנק')}>⬆ קליטת חזרות</Btn>,
          )}
          {kpis(kpi(hok.length, 'הרשאות פעילות'), kpi(nis(sum(hok)), 'לחיוב ב-10 בחודש'), kpi(hok.filter((r) => r.debt > 0).length, 'חזרו מהבנק', true))}
          {tbl(
            ['משפחה', 'בנק', 'סכום חודשי', 'מצב', ''],
            hok.slice(0, 40).map((r) => (
              <tr key={r.id}>
                <td><b>{r.name}</b></td>
                <td>{r.bank}</td>
                <td>{nis(r.monthly)}</td>
                <td>{r.debt > 0 ? '⚠ חזר — אין כיסוי' : '✓ הרשאה בתוקף'}</td>
                <td>{r.debt > 0 && <Btn sm onClick={() => demo('כאן יתווסף חיוב חוזר לקובץ הבא')}>חיוב חוזר</Btn>}</td>
              </tr>
            )),
          )}
        </>
      )}

      {tab === 'צ׳קים' && (
        <>
          {bar(
            'צ׳קים דחויים',
            <Btn key="a" onClick={() => demo('כאן ייפתח מסך קליטת צ׳קים')}>➕ קליטת צ׳קים</Btn>,
            <Btn key="b" kind="primary" onClick={() => demo('כאן יופק טופס הפקדה לבנק')}>🏦 טופס הפקדה</Btn>,
          )}
          {kpis(kpi(chk.length * 3, 'צ׳קים בכספת'), kpi(nis(sum(chk)), 'לפירעון החודש'), kpi(chk.filter((r) => r.debt > 0).length, 'צ׳קים שחזרו', true))}
          {tbl(
            ['תאריך פירעון', 'משפחה', 'מס׳ צ׳ק', 'בנק', 'סכום', 'מצב', ''],
            chk.slice(0, 40).map((r) => (
              <tr key={r.id}>
                <td><b>10/01/2027</b></td>
                <td>{r.name}</td>
                <td>{r.chk}</td>
                <td>{r.bank}</td>
                <td>{nis(r.monthly)}</td>
                <td>{r.debt > 0 ? '⚠ צ׳ק קודם חזר' : 'בכספת'}</td>
                <td><Btn sm onClick={() => demo('כאן יסומן הצ׳ק כהופקד')}>סימון כהופקד</Btn></td>
              </tr>
            )),
          )}
        </>
      )}

      {tab === 'אשראי' && (
        <>
          {bar('כרטיסי אשראי', <Btn key="a" kind="primary" onClick={() => demo('כאן יחויבו כל הכרטיסים מול חברת הסליקה')}>💳 חיוב כל הכרטיסים</Btn>)}
          {kpis(kpi(cc.length, 'כרטיסים שמורים'), kpi(nis(sum(cc)), 'לחיוב החודש'), kpi(cc.filter((r) => r.exp === '12/26' || r.exp === '01/27').length, 'תוקף פג בקרוב', true))}
          {tbl(
            ['משפחה', 'כרטיס', 'תוקף', 'סכום חודשי', 'חיוב אחרון', ''],
            cc.slice(0, 40).map((r) => (
              <tr key={r.id}>
                <td><b>{r.name}</b></td>
                <td dir="ltr">•••• {r.card}</td>
                <td>{r.exp}</td>
                <td>{nis(r.monthly)}</td>
                <td>{r.debt > 0 ? '⚠ נדחה' : '✓ אושר'}</td>
                <td>{r.debt > 0 && <Btn sm onClick={() => demo('כאן יישלח להורים קישור לעדכון כרטיס')}>קישור לעדכון כרטיס</Btn>}</td>
              </tr>
            )),
          )}
        </>
      )}

      {tab === 'הודעות להורים' && (
        <>
          {bar('מייל אוטומטי להורים', <Btn key="a" onClick={() => demo('כאן ייפתח עורך נוסח ההודעה')}>✎ עריכת נוסח</Btn>)}
          {tbl(
            ['מתי נשלח', 'מה נשלח', ''],
            [
              ['חיוב בוצע', 'אישור תשלום להורים'],
              ['הוראת קבע חזרה מהבנק', 'הודעה להורים ולמזכירות'],
              ['חוב מעל 30 יום', 'תזכורת עם הסכום וקישור לתשלום'],
              ['נשארו 2 צ׳קים אחרונים', 'בקשה לחידוש צ׳קים'],
              ['כרטיס אשראי עומד לפוג', 'קישור לעדכון כרטיס'],
            ].map(([a, b]) => (
              <tr key={a}>
                <td><b>{a}</b></td>
                <td>{b}</td>
                <td><Btn sm onClick={() => demo('כאן מפעילים או מכבים את ההודעה')}>הפעלה / כיבוי</Btn></td>
              </tr>
            )),
          )}
        </>
      )}
    </Modal>
  );
}
