/**
 * 🩺 מסך אבחון-ענן (13.12.2026) — נפתח בקישור ‎#diag‎ לכל משתמש מחובר, **לפני** שער-החברות,
 * כדי שגם מי שתקוע (0 בכל המסך / מסך-המתנה) יראה מה הענן מחזיר ולמה. קריאה-בלבד.
 */
import { useEffect, useState } from 'react';
import { useApp } from '../../store/useApp';
import { Btn } from '../ui';
import type { CloudProbe } from '../../lib/cloud';
import { diagReport, diagVerdict, type DiagVerdict } from '../../lib/cloudDiag';
import { guardDemo } from '../../lib/exportGate';
import { compatModeOn, setCompatMode } from '../../lib/fsCompat';

export default function CloudDiagPage({ onClose }: { onClose: () => void }) {
  const config = useApp((s) => s.config);
  const cloud = useApp((s) => s.cloud);
  const families = useApp((s) => s.db.families.length);
  const supporters = useApp((s) => s.db.supporters.length);
  const [probe, setProbe] = useState<CloudProbe | null>(null);
  const [err, setErr] = useState('');
  const [run, setRun] = useState(0);
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    let live = true;
    setProbe(null); setErr('');
    void import('../../lib/cloud')
      .then((m) => m.probeCloud(config.firebase?.projectId ?? ''))
      .then((p) => { if (live) setProbe(p); })
      .catch((e: unknown) => { if (live) setErr(e instanceof Error ? e.message : String(e)); });
    return () => { live = false; };
  }, [run, config.firebase?.projectId]);
  const extra: Record<string, string> = {
    'כתובת': location.host,
    'גרסה': String(__BUILD_ID__).slice(0, 16),
    'מצב-חברות במערכת': String(cloud.membership) + (cloud.isManager ? ' · מנהל' : ''),
    'סנכרון': String(cloud.status) + (cloud.lastSyncError ? ' · ' + cloud.lastSyncError : ''),
    'נטען במכשיר': 'משפחות ' + families + ' · תורמים ' + supporters,
    'אינטרנט': navigator.onLine ? 'מחובר' : 'מנותק',
  };
  const verdict: DiagVerdict | null = probe ? diagVerdict(probe, { families, supporters }) : null;
  const report = probe && verdict ? diagReport(probe, verdict, extra) : '';
  const compat = compatModeOn();
  // החלפת-המצב נכנסת לתוקף רק באתחול-Firestore ⇒ טעינה-מחדש (נשארים על ‎#diag‎ לבדיקה חוזרת)
  const toggleCompat = () => { setCompatMode(!compat); location.reload(); };
  const color = verdict?.kind === 'ok' ? 'var(--green, #15803d)' : 'var(--danger, #c0392b)';
  return (
    <div style={{ maxWidth: 720, margin: '24px auto', padding: '0 16px' }}>
      <h2 style={{ marginBottom: 4 }}>🩺 אבחון חיבור לענן</h2>
      <div style={{ color: 'var(--ink-soft)', fontSize: 13.5, marginBottom: 14 }}>
        בודק מול השרת עצמו (לא מהזיכרון של המחשב) האם הנתונים מגיעים, ולמה לא. הבדיקה קוראת בלבד ולא משנה נתונים.
      </div>
      {!probe && !err && <div className="empty">בודק… (עד חצי דקה)</div>}
      {err && <div style={{ color: 'var(--danger, #c0392b)', fontWeight: 700 }}>הבדיקה נכשלה: {err}</div>}
      {verdict && (
        <div style={{ border: '2px solid ' + color, borderRadius: 12, padding: '12px 14px', marginBottom: 14 }}>
          <div style={{ fontWeight: 800, fontSize: 17, color }}>{verdict.title}</div>
          <div style={{ fontSize: 14, marginTop: 4, lineHeight: 1.6 }}>{verdict.detail}</div>
        </div>
      )}
      {report && (
        <pre dir="rtl" style={{ fontSize: 12.5, lineHeight: 1.55, whiteSpace: 'pre-wrap', background: 'var(--surface-2, #fafaf7)', border: '1px solid var(--line)', borderRadius: 8, padding: '10px 12px' }}>{report}</pre>
      )}
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 12 }}>
        {report && (
          <Btn onClick={() => { if (!guardDemo()) return; void navigator.clipboard?.writeText(report).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1800); }).catch(() => undefined); }}>
            {copied ? 'הועתק ✓' : '📋 העתקת הדוח'}
          </Btn>
        )}
        <Btn onClick={() => setRun((n) => n + 1)}>🔄 בדיקה חוזרת</Btn>
        <Btn kind={verdict?.kind === 'stream' && !compat ? 'primary' : 'plain'} onClick={toggleCompat}>
          {compat ? '↩ כיבוי מצב תאימות' : '🛜 הפעלת מצב תאימות לאינטרנט מסונן'}
        </Btn>
        <Btn kind="plain" onClick={onClose}>חזרה למערכת</Btn>
      </div>
    </div>
  );
}
