// מנהל 634: «יומן פעולות» — מי עשה מה ומתי (GET /audit). קריאה בלבד: אין כאן שום פעולה על לקוח.
// 200 האחרונות לכל הצוות (כמו השרת); «טעינת היומן המלא» — בעל העסק בלבד (?all=1, נרשם ב-audit; לעובד/ת נעול מראש).
import { useEffect, useMemo, useState } from 'react';
import { useApp } from '../store.tsx';
import { api } from '../api.ts';
import { Button, Card } from '../components/ui.tsx';
import { isStaff, OWNER_ONLY_TEXT } from '../lib/roles.ts';
import { AUDIT_GROUP_HE, AUDIT_GROUPS, auditCounts, auditView, filterAudit, type AuditGroup, type AuditRow } from '../lib/auditLog.ts';

export function AuditLog() {
  const { mode, me, dataSeq, showFail } = useApp();
  const live = mode === 'live';
  const [rows, setRows] = useState<AuditRow[] | null>(null);
  const [full, setFull] = useState(false);
  const [busy, setBusy] = useState(false);
  const [group, setGroup] = useState<AuditGroup | 'all'>('all');
  const [attentionOnly, setAttentionOnly] = useState(false);
  const [q, setQ] = useState('');
  const staff = isStaff(me);

  useEffect(() => {
    if (!live || full) return;
    let off = false;
    api.audit().then(r => { if (!off) setRows(r); }).catch(() => { if (!off) setRows(null); });
    return () => { off = true; };
  }, [live, dataSeq, full]);

  const views = useMemo(() => (rows ?? []).map(auditView), [rows]);
  const counts = useMemo(() => auditCounts(views), [views]);
  const shown = useMemo(() => filterAudit(views, { group, attentionOnly, q }), [views, group, attentionOnly, q]);

  const loadFull = () => {
    setBusy(true);
    api.audit(true).then(r => { setRows(r); setFull(true); })
      .catch((e: unknown) => showFail(e instanceof Error ? e.message : 'טעינת היומן המלא נכשלה'))
      .finally(() => setBusy(false));
  };

  const chip = (on: boolean) => `h-10 sm:h-9 rounded-full px-3 text-sm font-bold cursor-pointer border ${on ? 'bg-ink-900 text-white border-ink-900' : 'bg-white text-ink-700 border-ink-200 hover:bg-ink-50'}`;
  return (
    <div className="space-y-5 max-w-4xl">
      <div>
        <h1 className="text-3xl font-extrabold">יומן פעולות</h1>
        <p className="text-ink-500 mt-1">כל מה שנעשה במערכת — מי אישר, מי נחסם/ה, מה יצא ומה הסתנכרן. קריאה בלבד.</p>
      </div>
      {!live ? (
        <Card className="p-8 text-center text-ink-500" data-testid="audit-offline">היומן זמין בחיבור לשרת גבי (<span className="num">./demo.sh</span> ⇒ /app/).</Card>
      ) : rows === null ? (
        <Card className="p-8 text-center text-ink-500" data-testid="audit-loading">טוען את היומן…</Card>
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="סינון לפי סוג פעולה">
            <button type="button" className={chip(group === 'all')} aria-pressed={group === 'all'} onClick={() => setGroup('all')}>הכול <span className="num">{counts.all}</span></button>
            {AUDIT_GROUPS.filter(g => counts[g] > 0).map(g => (
              <button key={g} type="button" className={chip(group === g)} aria-pressed={group === g} data-testid={`audit-group-${g}`} onClick={() => setGroup(g)}>
                {AUDIT_GROUP_HE[g]} <span className="num">{counts[g]}</span>
              </button>
            ))}
            <button type="button" className={chip(attentionOnly)} aria-pressed={attentionOnly} data-testid="audit-attention" onClick={() => setAttentionOnly(v => !v)}>
              ⚠ דורש תשומת לב <span className="num">{counts.attention}</span>
            </button>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <label className="flex-1 min-w-48">
              <span className="sr-only">חיפוש ביומן</span>
              <input type="search" value={q} onChange={e => setQ(e.target.value)} placeholder="חיפוש: פעולה, משתמש/ת, פרט…" data-testid="audit-search"
                className="h-11 w-full rounded-xl border border-ink-200 bg-white px-4" />
            </label>
            {!full && (staff
              ? <span className="text-sm text-ink-500" data-testid="audit-full-locked">היומן המלא: {OWNER_ONLY_TEXT}</span>
              : <Button variant="outline" size="sm" disabled={busy} data-testid="audit-full" onClick={loadFull}>{busy ? 'טוען…' : 'טעינת היומן המלא'}</Button>)}
            <span className="text-sm text-ink-500" data-testid="audit-scope">{full ? `היומן המלא · ${rows.length} רשומות` : `${rows.length} הפעולות האחרונות`}</span>
          </div>
          {shown.length === 0 ? (
            <Card className="p-8 text-center text-ink-500" data-testid="audit-empty">{views.length === 0 ? 'היומן ריק.' : 'אין פעולות שמתאימות לסינון.'}</Card>
          ) : (
            <Card className="divide-y divide-ink-100">
              <ul data-testid="audit-rows" className="divide-y divide-ink-100">
                {shown.map(v => (
                  <li key={v.id} data-testid="audit-row" data-action={v.action} data-attention={v.attention || undefined}
                    className={`px-4 py-3 ${v.attention ? 'bg-amber-50' : ''}`}>
                    <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                      <span className="num text-sm text-ink-500 shrink-0" dir="ltr">{v.when}</span>
                      <b className="text-ink-900">{v.attention && <span aria-hidden>⚠ </span>}{v.label}</b>
                      <span className="text-sm text-ink-500">{AUDIT_GROUP_HE[v.group]}</span>
                      <span className="ms-auto text-sm text-ink-700 truncate max-w-full" dir="auto">{v.actor}</span>
                    </div>
                    {v.overrides.length > 0 && (
                      <div className="mt-1 text-sm font-bold text-amber-900" data-testid="audit-overrides">אושר בעקיפה: {v.overrides.join(' · ')}</div>
                    )}
                    {v.summary && <div className="mt-1 text-xs text-ink-500 break-words" dir="auto">{v.summary}</div>}
                    {v.label !== v.action && <div className="mt-0.5 text-xs text-ink-500 num" dir="ltr">{v.action}</div>}
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
