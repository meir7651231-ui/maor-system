/**
 * 🏦 מרכז שכר-לימוד — **הדמיה בלבד** (3.12.2026, דמו-מולבש ‎?org=demo-tt‎ לתלמוד-תורה).
 * מראה איך ייראו חיוב-חודשי / הוראות-קבע+מס״ב / צ׳קים / אשראי / הודעות-להורים. הכפתורים
 * "רצים" ומציגים תוצאה, אבל הכול **מצב מקומי של הרכיב**: אפס כתיבה ל-store, אפס כסף/קבלות,
 * אפס רשת, אפס קובץ שיורד. נסגר החלון — הכול מתאפס.
 * מגודר בקורא ב-tuitionDemoOn(config) — רק בדמו-המולבש; לעולם לא נראה אצל לקוח אמיתי.
 */
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { useApp } from '../../store/useApp';
import { Btn, Modal } from '../ui';

type Method = 'הוראת קבע' | 'אשראי' | 'צ׳ק' | 'מזומן';
const METHODS: Method[] = ['הוראת קבע', 'אשראי', 'צ׳ק', 'מזומן'];
const BANKS = ['פאג״י', 'מרכנתיל', 'הפועלים', 'לאומי', 'דיסקונט', 'מזרחי טפחות'];
const TABS = ['חיוב חודשי', 'הוראות קבע ומס״ב', 'צ׳קים', 'אשראי', 'הודעות להורים'] as const;
const CHK_DATES = ['10/01/2027', '10/02/2027', '10/03/2027'];
const RULES: [string, string][] = [
  ['חיוב בוצע', 'אישור תשלום להורים'],
  ['הוראת קבע חזרה מהבנק', 'הודעה להורים ולמזכירות'],
  ['חוב מעל 30 יום', 'תזכורת עם הסכום וקישור לתשלום'],
  ['נשארו 2 צ׳קים אחרונים', 'בקשה לחידוש צ׳קים'],
  ['כרטיס אשראי עומד לפוג', 'קישור לעדכון כרטיס'],
];
const nis = (n: number) => '₪' + Math.round(n).toLocaleString('en-US');
const pad = (v: string | number, n: number) => String(v).padStart(n, '0').slice(-n);
/** גיבוב דטרמיניסטי קטן — נתוני-הדמיה יציבים בין רינדורים (בלי Math.random). */
const hash = (s: string) => {
  let h = 7;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 1000003;
  return h;
};

interface Row {
  id: string;
  last: string;
  name: string;
  kids: string[];
  monthly: number;
  debt: number;
  method: Method;
  bank: string;
  acc: string;
  idn: string;
  card: string;
  exp: string;
  chk: number;
  email: boolean;
  /** כמה שולם בכל אחד מחודשי-הדוגמה (לפי תאריך-התשלום) — לאחוז-הגבייה בהיסטוריה */
  paidBy: Record<string, number>;
}

export function TuitionCenter(props: { onClose: () => void }) {
  const families = useApp((s) => s.db.families);
  const enrollments = useApp((s) => s.db.enrollments);
  const toast = useApp((s) => s.toast);
  const [tab, setTab] = useState<(typeof TABS)[number]>('חיוב חודשי');
  const [busy, setBusy] = useState<{ title: string; step: string; pct: number } | null>(null);
  const [done, setDone] = useState<Record<string, boolean>>({});
  const [marks, setMarks] = useState<Record<string, string>>({});
  const [rules, setRules] = useState<boolean[]>([true, true, true, false, true]);
  const [editFile, setEditFile] = useState(false);
  const [fileText, setFileText] = useState('');
  const [newChk, setNewChk] = useState<{ fam: string; no: string; date: string; amt: string } | null>(null);
  const [addedChk, setAddedChk] = useState<{ fam: string; bank: string; no: string; date: string; amt: number }[]>([]);
  const timers = useRef<number[]>([]);
  useEffect(() => () => timers.current.forEach((t) => window.clearTimeout(t)), []);

  const rows = useMemo<Row[]>(() => {
    const byMember = new Map<string, (typeof enrollments)[number][]>();
    for (const e of enrollments) byMember.set(e.memberId, [...(byMember.get(e.memberId) || []), e]);
    return families
      .map((f) => {
        const kids = f.members.filter((m) => byMember.has(m.id));
        const ens = kids.flatMap((m) => byMember.get(m.id) || []);
        const due = ens.reduce((a, e) => a + (e.totalDue || 0), 0);
        const paid = ens.reduce((a, e) => a + (e.payments || []).reduce((x, p) => x + p.amount, 0), 0);
        const h = hash(f.id);
        const paidBy: Record<string, number> = {};
        for (const e of ens) for (const p of e.payments || []) paidBy[p.date.slice(0, 7)] = (paidBy[p.date.slice(0, 7)] || 0) + p.amount;
        const raw = (ens[0]?.payments?.[0]?.method || METHODS[h % 4]) as Method;
        return {
          id: f.id,
          last: f.name,
          name: `${f.name} · ${f.father || ''}`,
          kids: kids.map((m) => m.first),
          monthly: Math.round(due / 4),
          debt: Math.max(0, due - paid),
          method: METHODS.includes(raw) ? raw : ('מזומן' as Method),
          bank: BANKS[h % BANKS.length],
          acc: pad(100000 + (h % 899999), 6),
          idn: f.fatherId || pad(h, 9),
          card: String(1000 + ((h * 7919 + 13) % 9000)),
          exp: ['12/26', '01/27', '08/27', '05/28', '02/29'][h % 5],
          chk: 100200 + ((h * 31) % 800000),
          email: !!f.email,
          paidBy,
        };
      })
      .filter((r) => r.kids.length > 0);
  }, [families, enrollments]);
  const by = (m: Method) => rows.filter((r) => r.method === m);
  const sum = (l: { monthly: number }[]) => l.reduce((a, r) => a + r.monthly, 0);
  const hok = by('הוראת קבע');
  const cc = by('אשראי');
  const chk = by('צ׳ק');
  const debtors = rows.filter((r) => r.debt > 0);
  const mailable = debtors.filter((r) => r.email);
  const pctOf = (ym: string) => Math.round((rows.reduce((a, r) => a + (r.paidBy[ym] || 0), 0) / Math.max(1, sum(rows))) * 100);
  /** שורות-התנועה בקובץ כפי שהוא עכשיו (גם אחרי עריכה) — הכותרת נגזרת מהקובץ, לא מהרשימה */
  // שורת-תנועה תקינה בלבד: מתחילה ב-1 ושדה-הסכום 13 ספרות בטווח סביר — שורת-זבל/סכום-ענק לא נספרים
  const amtOf = (l: string) => (/^\d{13}$/.test(l.slice(35, 48)) ? Number(l.slice(35, 48)) / 100 : -1);
  const fileRows = fileText.split('\n').filter((l) => l.startsWith('1') && amtOf(l) > 0 && amtOf(l) < 100000);
  const fileSum = fileRows.reduce((a, l) => a + amtOf(l), 0);
  /** רשומת-הסיכום (5) נבנית מחדש מהשורות בסיום-עריכה — הכותרת, הקובץ והסיכום תמיד תואמים */
  const retail = (text: string) => {
    const ls = text.split('\n').filter((l) => l.trim() && !l.startsWith('5'));
    const ok = ls.filter((l) => l.startsWith('1') && amtOf(l) > 0 && amtOf(l) < 100000);
    return [...ls, `5123456780026121000001${pad(Math.round(ok.reduce((a, l) => a + amtOf(l), 0) * 100), 15)}${pad(ok.length, 7)}`].join('\n');
  };
  const hokBack = hok.filter((r) => r.debt > 0 && !marks['h' + r.id]).length;
  const toDeposit = chk.filter((r) => !marks['c' + r.id + '0']);
  const chkDeposited = chk.filter((r) => marks['c' + r.id + '0']).length;
  const students = rows.reduce((a, r) => a + r.kids.length, 0);
  const mark = (k: string, v: string) => setMarks((m) => ({ ...m, [k]: v }));

  /** "ריצה" מדומה — פס-התקדמות ואז תוצאה. מצב מקומי בלבד. */
  function run(key: string, title: string, steps: string[], after?: () => void) {
    if (busy) return;
    steps.forEach((step, i) => {
      timers.current.push(window.setTimeout(() => setBusy({ title, step, pct: Math.round(((i + 1) / steps.length) * 100) }), i * 600));
    });
    timers.current.push(
      window.setTimeout(() => {
        setBusy(null);
        setDone((d) => ({ ...d, [key]: true }));
        after?.();
      }, steps.length * 600 + 250),
    );
  }

  const masavText = useMemo(() => {
    const head = `K12345678002612100001${pad(0, 19)}TALMUD TORAH`;
    const lines = hok.map((r, i) => `1123456780${pad(10 + (hash(r.id) % 20), 2)}${pad(100 + (hash(r.id) % 800), 3)}0000${r.acc}0${pad(r.idn, 9)}${pad(r.monthly * 100, 13)}${pad(i + 1, 8)}  ${r.last}`);
    const tail = `5123456780026121000001${pad(sum(hok) * 100, 15)}${pad(hok.length, 7)}`;
    return [head, ...lines, tail].join('\n');
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [rows]);

  const kpi = (v: string | number, label: string, bad?: boolean) => (
    <div key={label} className="card" style={{ padding: '10px 14px', minWidth: 130, flex: '1 1 130px' }}>
      <div style={{ fontSize: 22, fontWeight: 800, color: bad ? 'var(--danger, #c0392b)' : undefined }}>{v}</div>
      <div style={{ fontSize: 12.5, opacity: 0.7 }}>{label}</div>
    </div>
  );
  const kpis = (...k: ReactNode[]) => <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, margin: '10px 0' }}>{k}</div>;
  const tbl = (head: string[], body: ReactNode) => (
    <div className="card tt-tbl" style={{ padding: 0, overflowX: 'auto', maxHeight: 340, overflowY: 'auto' }}>
      {/* כפתור-הפעולה נשאר גלוי גם בגלילה-אופקית בטלפון */}
      <style>{'.tt-tbl td:last-child{position:sticky;inset-inline-end:0;background:var(--surface,#fff)}'}</style>
      <table className="table">
        <thead>
          <tr>{head.map((h, i) => <th key={i}>{h}</th>)}</tr>
        </thead>
        <tbody>{body}</tbody>
      </table>
    </div>
  );
  const bar = (title: string, ...btns: ReactNode[]) => (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
      <b style={{ fontSize: 15, marginInlineEnd: 'auto' }}>{title}</b>
      {btns}
    </div>
  );
  const okBox = (children: ReactNode) => (
    <div className="card" style={{ padding: '12px 14px', margin: '10px 0', borderInlineStart: '4px solid var(--ok, #1a8a55)' }}>{children}</div>
  );
  const good = { color: 'var(--ok, #1a8a55)', fontWeight: 600 } as const;
  const bad = { color: 'var(--danger, #c0392b)', fontWeight: 600 } as const;

  const sampleDebtor = debtors[0] ?? rows[0];

  return (
    <Modal title="🏦 שכר לימוד — חיוב וגבייה" onClose={props.onClose} wide>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 12 }} role="tablist">
        {TABS.map((t) => (
          <button key={t} type="button" role="tab" aria-selected={tab === t} className={'btn sm' + (tab === t ? ' primary' : '')} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>

      {busy && (
        <div className="card" role="status" style={{ padding: '12px 14px', marginBottom: 12 }}>
          <b>{busy.title}</b>
          <div style={{ height: 8, borderRadius: 5, background: 'var(--line, #e2e8e4)', overflow: 'hidden', margin: '8px 0 6px' }}>
            <div style={{ height: '100%', width: busy.pct + '%', background: 'var(--accent, #14806f)', transition: 'width .5s' }} />
          </div>
          <div style={{ fontSize: 13, opacity: 0.75 }}>{busy.step}</div>
        </div>
      )}

      {tab === 'חיוב חודשי' && (
        <>
          {bar(
            'חיובי טבת תשפ״ז',
            <Btn key="a" kind="primary" disabled={!!busy || done.bill} onClick={() => run('bill', 'הפקת חיובי טבת תשפ״ז', [`קורא ${students} תלמידים…`, 'מחשב מחיר אחים ומלגות…', 'מחלק לפי אמצעי תשלום…', 'שומר חיובים…'])}>
              {done.bill ? '✓ חיובי החודש הופקו' : '▶ הפקת חיובי החודש'}
            </Btn>,
          )}
          <div style={{ fontSize: 13.5, opacity: 0.75, marginTop: 4 }}>
            פעם בחודש נוצר לכל תלמיד החיוב שלו — מחיר מלא, אחים או מלגה — ומתחלק לפי אמצעי התשלום של המשפחה.
          </div>
          {done.bill &&
            okBox(
              <>
                <b>✅ הופקו {students} חיובים · {nis(sum(rows))}</b>
                <div style={{ fontSize: 13.5, opacity: 0.8, margin: '4px 0 8px' }}>
                  {hok.length} משפחות בהוראת קבע עברו לקובץ מס״ב · {cc.length} בכרטיס אשראי ממתינות לחיוב · {chk.length} בצ׳קים, לפי תאריך הפירעון
                </div>
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  <Btn sm onClick={() => setTab('הוראות קבע ומס״ב')}>לקובץ מס״ב ←</Btn>
                  <Btn sm onClick={() => setTab('אשראי')}>לחיוב האשראי ←</Btn>
                </div>
              </>,
            )}
          {kpis(...METHODS.map((m) => kpi(nis(sum(by(m))), `${m} · ${by(m).length} משפחות`)))}
          {tbl(
            ['חודש', 'הופק', 'חיובים', 'סכום', 'נגבה'],
            <>
              {done.bill && (
                <tr>
                  <td><b>טבת תשפ״ז</b></td>
                  <td>היום</td>
                  <td>{students}</td>
                  <td>{nis(sum(rows))}</td>
                  <td>ממתין לגבייה</td>
                </tr>
              )}
              {['כסלו', 'חשוון', 'תשרי'].map((mn, i) => (
                <tr key={mn}>
                  <td><b>{mn} תשפ״ז</b></td>
                  <td>10/{pad(11 - i, 2)}/2026</td>
                  <td>{students}</td>
                  <td>{nis(sum(rows))}</td>
                  <td style={good}>{pctOf('2026-' + pad(11 - i, 2))}%</td>
                </tr>
              ))}
            </>,
          )}
        </>
      )}

      {tab === 'הוראות קבע ומס״ב' && (
        <>
          {bar(
            'הוראות קבע',
            <Btn key="a" kind="primary" disabled={!!busy} onClick={() => run('masav', 'הפקת קובץ מס״ב', ['אוסף הרשאות פעילות…', 'בודק פרטי חשבון…', 'בונה רשומות…'], () => { setFileText(masavText); setEditFile(false); })}>
              📄 הפקת קובץ מס״ב
            </Btn>,
          )}
          {kpis(kpi(hok.length, 'הרשאות פעילות'), kpi(nis(sum(hok)), 'לחיוב ב-10 בחודש'), kpi(hokBack, 'חזרו מהבנק — לטיפול', hokBack > 0))}
          {done.masav &&
            okBox(
              <>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center', marginBottom: 8 }}>
                  <b style={{ marginInlineEnd: 'auto' }}>
                    <span dir="ltr">MSV-1226.txt</span> · {fileRows.length} תנועות · {nis(fileSum)} · <span style={good}>פתוח לעריכה</span>
                  </b>
                  <Btn sm onClick={() => { if (editFile) setFileText(retail(fileText)); setEditFile((v) => !v); }}>{editFile ? '✓ סיום עריכה' : '✎ עריכת הקובץ'}</Btn>
                  <Btn sm kind="primary" onClick={() => toast('🔒 בדמו אי אפשר לשמור קבצים למחשב — במערכת שלכם הקובץ נשמר ומוכן לשידור לבנק')}>⬇ שמירה למחשב</Btn>
                </div>
                {editFile ? (
                  <textarea dir="ltr" aria-label="תוכן קובץ מס״ב" value={fileText} onChange={(e) => setFileText(e.target.value)} style={{ width: '100%', height: 170, fontFamily: 'monospace', fontSize: 12, textAlign: 'left' }} />
                ) : (
                  <pre dir="ltr" style={{ margin: 0, maxHeight: 170, overflow: 'auto', fontSize: 12, textAlign: 'left' }}>{fileText}</pre>
                )}
                <div style={{ fontSize: 13, opacity: 0.75, marginTop: 6 }}>הקובץ שלכם: אפשר לפתוח אותו, להוריד שורה או לתקן סכום — והסיכום למעלה מתעדכן. «הפקת קובץ מס״ב» בונה אותו מחדש מהרשימה.</div>
              </>,
            )}
          {tbl(
            ['משפחה', 'בנק', 'חשבון', 'סכום חודשי', 'מצב', ''],
            hok.map((r) => (
              <tr key={r.id}>
                <td><b>{r.name}</b></td>
                <td>{r.bank}</td>
                <td dir="ltr">•••{r.acc.slice(-3)}</td>
                <td>{nis(r.monthly)}</td>
                <td style={r.debt > 0 && !marks['h' + r.id] ? bad : good}>{marks['h' + r.id] || (r.debt > 0 ? '⚠ חזר — אין כיסוי' : '✓ הרשאה בתוקף')}</td>
                <td>{r.debt > 0 && !marks['h' + r.id] && <Btn sm onClick={() => mark('h' + r.id, '↻ נוסף לקובץ הבא')}>חיוב חוזר</Btn>}</td>
              </tr>
            )),
          )}
        </>
      )}

      {tab === 'צ׳קים' && (
        <>
          {bar(
            'צ׳קים דחויים',
            <Btn key="a" onClick={() => setNewChk({ fam: chk[0]?.id || '', no: '', date: '2027-04-10', amt: String(chk[0]?.monthly || 550) })}>➕ קליטת צ׳ק</Btn>,
            <Btn key="b" kind="primary" disabled={!!busy} onClick={() => run('dep', 'הפקת טופס הפקדה', ['אוסף צ׳קים לפירעון החודש…', 'מסכם לפי בנק…'])}>🏦 טופס הפקדה</Btn>,
          )}
          {kpis(kpi(chk.length * 3 + addedChk.length - chkDeposited, 'צ׳קים בכספת'), kpi(nis(sum(chk.filter((r) => !marks['c' + r.id + '0']))), 'לפירעון ב-10/01'), kpi(chk.filter((r) => r.debt > 0 && !marks['c' + r.id + '0']).length, 'צ׳קים שחזרו', true))}
          {newChk && (
            <div className="card" style={{ padding: '12px 14px', margin: '10px 0', display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'end' }}>
              <label style={{ display: 'grid', gap: 2, fontSize: 12.5 }}>משפחה
                <select value={newChk.fam} onChange={(e) => setNewChk({ ...newChk, fam: e.target.value })}>{chk.map((r) => <option key={r.id} value={r.id}>{r.name + ' (' + r.kids.join(', ') + ')'}</option>)}</select>
              </label>
              <label style={{ display: 'grid', gap: 2, fontSize: 12.5 }}>מס׳ צ׳ק
                <input inputMode="numeric" style={{ width: 110 }} value={newChk.no} onChange={(e) => setNewChk({ ...newChk, no: e.target.value })} />
              </label>
              <label style={{ display: 'grid', gap: 2, fontSize: 12.5 }}>תאריך פירעון
                <input type="date" value={newChk.date} onChange={(e) => setNewChk({ ...newChk, date: e.target.value })} />
              </label>
              <label style={{ display: 'grid', gap: 2, fontSize: 12.5 }}>סכום
                <input inputMode="numeric" style={{ width: 90 }} value={newChk.amt} onChange={(e) => setNewChk({ ...newChk, amt: e.target.value })} />
              </label>
              <Btn
                kind="primary"
                onClick={() => {
                  const amt = Number(newChk.amt);
                  if (!/^\d{4,9}$/.test(newChk.no.trim())) return toast('⚠ מספר צ׳ק — 4 עד 9 ספרות');
                  if (!/^\d{4}-\d{2}-\d{2}$/.test(newChk.date)) return toast('⚠ חסר תאריך פירעון');
                  if (newChk.date < '2026-12-03') return toast('⚠ תאריך הפירעון כבר עבר');
                  if (!/^\d{1,5}(\.\d{1,2})?$/.test(newChk.amt.trim()) || !(amt >= 1 && amt < 100000)) return toast('⚠ סכום לא תקין');
                  const no = newChk.no.trim();
                  if (addedChk.some((c) => c.no === no) || chk.some((r) => CHK_DATES.some((_, i) => String(r.chk + i) === no))) return toast('⚠ צ׳ק עם המספר הזה כבר קיים בכספת');
                  const fam = chk.find((r) => r.id === newChk.fam);
                  setAddedChk((l) => [{ fam: fam?.name || '—', bank: fam?.bank || '—', no: newChk.no.trim(), date: newChk.date.split('-').reverse().join('/'), amt }, ...l]);
                  setNewChk(null);
                  toast('✓ הצ׳ק נקלט לכספת');
                }}
              >
                שמירה
              </Btn>
              <Btn onClick={() => setNewChk(null)}>ביטול</Btn>
            </div>
          )}
          {done.dep &&
            okBox(
              <>
                <b>✅ טופס הפקדה ל-10/01/2027 · {toDeposit.length} צ׳קים · {nis(sum(toDeposit))}</b>
                <div style={{ fontSize: 13.5, opacity: 0.8, marginTop: 4 }}>
                  {BANKS.map((b) => [b, toDeposit.filter((r) => r.bank === b)] as const).filter(([, l]) => l.length).map(([b, l]) => `${b}: ${l.length} · ${nis(sum(l))}`).join('  |  ')}
                </div>
              </>,
            )}
          {tbl(
            ['תאריך פירעון', 'משפחה', 'מס׳ צ׳ק', 'בנק', 'סכום', 'מצב', ''],
            <>
              {addedChk.map((c, i) => (
                <tr key={'n' + i}>
                  <td><b>{c.date}</b></td>
                  <td>{c.fam}</td>
                  <td>{c.no}</td>
                  <td>{c.bank}</td>
                  <td>{nis(c.amt)}</td>
                  <td style={good}>נקלט עכשיו</td>
                  <td />
                </tr>
              ))}
              {chk.flatMap((r) =>
                CHK_DATES.map((d, i) => {
                  const k = 'c' + r.id + i;
                  const st = marks[k] || (i === 0 && r.debt > 0 ? '⚠ הצ׳ק הקודם חזר' : 'בכספת');
                  return (
                    <tr key={k}>
                      <td><b>{d}</b></td>
                      <td>{r.name}</td>
                      <td>{r.chk + i}</td>
                      <td>{r.bank}</td>
                      <td>{nis(r.monthly)}</td>
                      <td style={marks[k] ? good : st.startsWith('⚠') ? bad : undefined}>{st}</td>
                      <td>{!marks[k] && i === 0 && <Btn sm onClick={() => mark(k, '✓ הופקד')}>סימון כהופקד</Btn>}</td>
                    </tr>
                  );
                }),
              )}
            </>,
          )}
        </>
      )}

      {tab === 'אשראי' && (
        <>
          {bar(
            'כרטיסי אשראי',
            <Btn key="a" kind="primary" disabled={!!busy || done.cc} onClick={() => run('cc', 'חיוב כרטיסי אשראי', ['מתחבר לחברת הסליקה…', `שולח ${cc.length} חיובים…`, 'מקבל אישורים…'])}>
              {done.cc ? '✓ החיוב בוצע' : '💳 חיוב כל הכרטיסים'}
            </Btn>,
          )}
          {kpis(kpi(cc.length, 'כרטיסים שמורים'), kpi(nis(sum(cc)), 'לחיוב החודש'), kpi(cc.filter((r) => r.exp === '12/26' || r.exp === '01/27').length, 'תוקף פג בקרוב', true))}
          {done.cc &&
            okBox(
              <b>
                ✅ {cc.filter((r) => r.debt === 0).length} חיובים אושרו · {nis(sum(cc.filter((r) => r.debt === 0)))} &nbsp;|&nbsp; <span style={bad}>{cc.filter((r) => r.debt > 0).length} נדחו</span>
              </b>,
            )}
          {tbl(
            ['משפחה', 'כרטיס', 'תוקף', 'סכום חודשי', 'חיוב אחרון', ''],
            cc.map((r) => {
              const declined = r.debt > 0;
              const st = marks['k' + r.id] || (declined ? (done.cc ? '⚠ נדחה היום' : '⚠ נדחה 10/11') : done.cc ? '✓ אושר היום' : '✓ אושר 10/11');
              return (
                <tr key={r.id}>
                  <td><b>{r.name}</b></td>
                  <td dir="ltr">•••• {r.card}</td>
                  <td>{r.exp}</td>
                  <td>{nis(r.monthly)}</td>
                  <td style={declined && !marks['k' + r.id] ? bad : good}>{st}</td>
                  <td>{declined && !marks['k' + r.id] && <Btn sm onClick={() => mark('k' + r.id, '✉ נשלח קישור לעדכון')}>קישור לעדכון כרטיס</Btn>}</td>
                </tr>
              );
            }),
          )}
        </>
      )}

      {tab === 'הודעות להורים' && (
        <>
          {bar(
            'מייל אוטומטי להורים',
            <Btn key="a" kind="primary" disabled={!!busy || done.mail} onClick={() => run('mail', 'שליחת תזכורות חוב', ['בונה רשימת משפחות חייבות…', `שולח ${mailable.length} מיילים…`])}>
              {done.mail ? '✓ התזכורות נשלחו' : `✉ תזכורת ל-${mailable.length} משפחות חייבות`}
            </Btn>,
          )}
          {done.mail &&
            okBox(
              <>
                <b>✅ נשלחו {mailable.length} מיילים · סה״כ חוב {nis(mailable.reduce((a, r) => a + r.debt, 0))}</b>
                {debtors.length > mailable.length && (
                  <div style={{ fontSize: 13.5, opacity: 0.8, marginTop: 4 }}>ל-{debtors.length - mailable.length} משפחות חייבות אין כתובת מייל — הן ברשימה לטלפון מהמזכירות.</div>
                )}
              </>,
            )}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 12, marginTop: 10 }}>
            {tbl(
              ['מתי נשלח', 'מה נשלח', 'פעיל'],
              RULES.map(([a, b], i) => (
                <tr key={a}>
                  <td><b>{a}</b></td>
                  <td>{b}</td>
                  <td>
                    <button type="button" role="switch" aria-checked={rules[i]} aria-label={a} className={'btn sm' + (rules[i] ? ' primary' : '')} onClick={() => setRules((r) => r.map((v, j) => (j === i ? !v : v)))}>
                      {rules[i] ? 'פעיל' : 'כבוי'}
                    </button>
                  </td>
                </tr>
              )),
            )}
            {sampleDebtor && (
              <div className="card" style={{ padding: '12px 14px', fontSize: 14, lineHeight: 1.6 }}>
                <b>כך נראה המייל</b>
                <div style={{ borderTop: '1px solid var(--line, #e2e8e4)', marginTop: 6, paddingTop: 8 }}>
                  <b>נושא:</b> שכר לימוד — תזכורת
                  <br />
                  <br />
                  למשפחת {sampleDebtor.last} שלום,
                  <br />
                  נותרה יתרה של <b>{nis(sampleDebtor.debt)}</b> על שכר הלימוד של {sampleDebtor.kids.join(', ')}.
                  <br />
                  אפשר להסדיר במזכירות או בקישור המצורף.
                  <br />
                  <br />
                  בברכה, מזכירות תלמוד התורה
                </div>
              </div>
            )}
          </div>
        </>
      )}
      <div style={{ fontSize: 12, opacity: 0.6, marginTop: 12 }}>מסך הדגמה — הפעולות כאן אינן נשמרות ואינן מחייבות, שולחות או משדרות דבר.</div>
    </Modal>
  );
}
