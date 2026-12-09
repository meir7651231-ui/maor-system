import { useEffect, useRef, useState } from 'react';
import { useApp } from '../store.tsx';
import { api } from '../api.ts';
import { failPrefix } from '../lib/failure.ts';
import { codeDigits, confirmText, groupSecret, needsReauth, reauthReady, reauthTitle, ROLE_LABEL, roleButtonLabel, rowActions, teamVisible, type ResetCreds, type TeamAct, type Team, type TeamUser } from '../lib/team.ts';
import { Button, Card, inputCls } from './ui.tsx';

/** מנהל 328 (פתוח מ-327): ניהול תפקידים והשבתת עובדים — עד היום רק CLI. בעל העסק בלבד; כל שינוי נרשם ביומן
 *  ושולח לבעל העסק התראת «הגדרות רגישות שונו» שמי ששינה לא יכול לסגור בעצמו. אישור בלחיצה שנייה, בלי חלון דפדפן. */
export function TeamCard() {
  const { mode, me, showToast, showFail } = useApp();
  const [team, setTeam] = useState<Team | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [armed, setArmed] = useState<{ id: number; act: TeamAct } | null>(null);
  const [busy, setBusy] = useState(false);
  // Grok 8.12 (מבקר 382): הפרטים החדשים — בזיכרון הרכיב בלבד, עד «הסתרה». לא ב-store, לא ב-storage.
  const [creds, setCreds] = useState<ResetCreds | null>(null);
  const credsRef = useRef<HTMLDivElement>(null);
  useEffect(() => { if (creds) credsRef.current?.focus(); }, [creds]);
  // מנהל 706: השרת דורש סיסמה + קוד אימות טריים לפעולות צוות (סשן גנוב לבדו לא מספיק). הפעולה ממתינה כאן עד
  // האישור; הסיסמה והקוד בזיכרון הרכיב בלבד ומתנקים אחרי כל ניסיון.
  const [reauth, setReauth] = useState<{ u: TeamUser; act: TeamAct } | null>(null);
  const [pw, setPw] = useState('');
  const [code, setCode] = useState('');
  const [reErr, setReErr] = useState<string | null>(null);
  const pwRef = useRef<HTMLInputElement>(null);
  useEffect(() => { if (reauth) pwRef.current?.focus(); }, [reauth]);
  const show = mode === 'live' && teamVisible(me);
  useEffect(() => {
    if (!show) return;
    let on = true;
    api.team().then(t => { if (on) { setTeam(t); setErr(null); } })
      .catch(e => { if (on) setErr((e as Error).message); });
    return () => { on = false; };
  }, [show]);
  if (!show) return null;

  /** מבצע את הפעולה. true = בוצעה · false = נכשלה או ממתינה לאישור-מחדש (הטופס נפתח). */
  const exec = async (u: TeamUser, act: TeamAct): Promise<boolean> => {
    try {
      if (act === 'reset') {
        const r = await api.resetLogin(u.id);
        setTeam({ users: r.users, me: r.me }); setCreds(r.reset);
        showToast(`✓ הכניסה של ${u.name} אופסה`);
        return true;
      }
      setTeam(act === 'deactivate' ? await api.deactivate(u.id)
        : act === 'reactivate' ? await api.reactivate(u.id) : await api.setRole(u.id, act));
      showToast(act === 'deactivate' ? `✓ ${u.name} הושבת`
        : act === 'reactivate' ? `✓ ${u.name} הופעל מחדש כעובד` : `✓ ${u.name} עכשיו ${ROLE_LABEL[act]}`);
      return true;
    } catch (e) {
      if (needsReauth(e)) { setReErr(null); setReauth({ u, act }); return false; }
      showFail(failPrefix('לא עודכן', (e as Error).message));
      return false;
    }
  };

  const run = async (u: TeamUser, act: TeamAct) => {
    if (armed?.id !== u.id || armed.act !== act) { setArmed({ id: u.id, act }); return; }
    setBusy(true); setArmed(null);
    await exec(u, act);
    setBusy(false);
  };

  const closeReauth = () => { setReauth(null); setPw(''); setCode(''); setReErr(null); };
  const submitReauth = async () => {
    if (!reauth || !reauthReady(pw, code)) return;
    const { u, act } = reauth;
    setBusy(true); setReErr(null);
    try { await api.reauth(pw, codeDigits(code)); }
    catch (e) { setPw(''); setCode(''); setReErr((e as Error).message); setBusy(false); pwRef.current?.focus(); return; }
    closeReauth();
    await exec(u, act);
    setBusy(false);
  };

  const copy = async (what: string, text: string) => {
    try { await navigator.clipboard.writeText(text); showToast(`✓ ${what} הועתק/ה`); }
    catch { showFail(`לא הצלחנו להעתיק — סמנו את ${what} והעתיקו ידנית`); }
  };

  return (
    <Card className="p-5 space-y-3">
      <h2 className="text-lg font-extrabold" id="team-h">👥 צוות ותפקידים</h2>
      <p className="text-sm text-ink-500">בעל העסק יכול לחדש שליחה אחרי שחזור מגיבוי ולנהל את הצוות. עובד מאשר תזכורות ותשובות. כל שינוי נרשם ונשלחת עליו התראה.</p>
      {err && <p role="alert" className="text-sm text-critical-ink font-bold" data-testid="team-error">לא הצלחנו לטעון את הצוות: {err}</p>}
      {!team && !err && <p className="text-sm text-ink-500">טוען…</p>}
      {creds && (
        <div ref={credsRef} tabIndex={-1} role="region" aria-labelledby="team-creds-h" data-testid="team-creds"
          className="rounded-xl bg-amber-50 ring-1 ring-amber-300 p-4 space-y-3 outline-none focus-visible:ring-2 focus-visible:ring-brand">
          <h3 id="team-creds-h" className="font-extrabold text-amber-950">🔑 פרטי כניסה חדשים ל{creds.name}</h3>
          <p className="text-sm text-amber-950">מוצגים <b>פעם אחת בלבד</b> — העבירו אותם ל{creds.name} באופן אישי (פנים מול פנים או בטלפון), לא בהודעה בקבוצה. הסיסמה והאימות הקודמים כבר לא עובדים.</p>
          <dl className="space-y-2.5 text-sm">
            <div>
              <dt className="font-bold text-amber-950">מייל לכניסה</dt>
              <dd className="num break-all" dir="ltr" data-testid="team-creds-email">{creds.email}</dd>
            </div>
            <div>
              <dt className="font-bold text-amber-950">סיסמה זמנית</dt>
              <dd className="flex flex-wrap items-center gap-2">
                <code className="num text-base font-bold bg-white rounded px-2 py-1 ring-1 ring-amber-200 break-all" dir="ltr" data-testid="team-creds-pw">{creds.password}</code>
                <Button size="sm" variant="outline" onClick={() => void copy('הסיסמה', creds.password)} data-testid="team-creds-copy-pw">העתקה</Button>
              </dd>
            </div>
            <div>
              <dt className="font-bold text-amber-950">מפתח לאפליקציית האימות (הוספת חשבון ← הזנה ידנית)</dt>
              <dd className="flex flex-wrap items-center gap-2">
                <code className="num text-base font-bold bg-white rounded px-2 py-1 ring-1 ring-amber-200 break-words" dir="ltr" data-testid="team-creds-key">{groupSecret(creds.totp_secret)}</code>
                <Button size="sm" variant="outline" onClick={() => void copy('המפתח', creds.totp_secret)} data-testid="team-creds-copy-key">העתקה</Button>
              </dd>
            </div>
          </dl>
          <p className="text-sm text-amber-950">אם {creds.name} פותח/ת את המסך הזה בטלפון שלו/ה: <a href={creds.otpauth} className="underline font-bold inline-flex min-h-11 items-center" data-testid="team-creds-otpauth">הוספה ישירה לאפליקציית האימות</a></p>
          <Button size="sm" onClick={() => setCreds(null)} data-testid="team-creds-hide">✓ העברתי — הסתרה</Button>
        </div>
      )}
      {reauth && (
        <form role="group" aria-labelledby="team-reauth-h" data-testid="team-reauth" noValidate
          onSubmit={e => { e.preventDefault(); void submitReauth(); }}
          className="rounded-xl bg-brand-50 ring-1 ring-brand/40 p-4 space-y-3">
          <h3 id="team-reauth-h" className="font-extrabold text-ink-900">🔐 {reauthTitle(reauth.u, reauth.act)}</h3>
          <p className="text-sm text-ink-700">שינוי בצוות דורש את הסיסמה שלכם וקוד חדש מאפליקציית האימות — גם כשאתם כבר מחוברים. כך מי שהשיג גישה למחשב פתוח לא יכול לשנות את הצוות.</p>
          <label className="block">
            <span className="block text-sm font-bold text-ink-800 mb-1.5">הסיסמה שלכם</span>
            <input ref={pwRef} type="password" autoComplete="current-password" value={pw} disabled={busy}
              onChange={e => setPw(e.target.value)} className={inputCls} dir="ltr" data-testid="team-reauth-pw" />
          </label>
          <label className="block">
            <span className="block text-sm font-bold text-ink-800 mb-1.5">קוד מאפליקציית האימות (6 ספרות)</span>
            <input type="text" inputMode="numeric" autoComplete="one-time-code" maxLength={12} value={code} disabled={busy}
              onChange={e => setCode(e.target.value)} className={`${inputCls} num`} dir="ltr" data-testid="team-reauth-code" />
          </label>
          {reErr && <p role="alert" className="text-sm text-critical-ink font-bold" data-testid="team-reauth-error">{reErr}</p>}
          <div className="flex flex-wrap gap-2">
            <Button size="sm" type="submit" disabled={busy || !reauthReady(pw, code)} data-testid="team-reauth-ok">אישור והמשך</Button>
            <Button size="sm" type="button" variant="outline" disabled={busy} onClick={closeReauth} data-testid="team-reauth-cancel">ביטול</Button>
          </div>
        </form>
      )}
      {team && (
        <ul className="divide-y divide-ink-100" aria-labelledby="team-h" data-testid="team-list">
          {team.users.map(u => {
            const a = rowActions(team, u);
            const pending = armed?.id === u.id ? armed.act : null;
            return (
              <li key={u.id} className="py-2.5 flex flex-wrap items-center gap-2" data-testid={`team-row-${u.id}`}>
                <div className="min-w-[12rem] flex-1">
                  <p className={`font-bold ${u.active ? '' : 'text-ink-500 line-through'}`}>{u.name}{team.me === u.id && ' (אתם)'}</p>
                  <p className="text-xs text-ink-500 num break-all" dir="ltr">{u.email}</p>
                </div>
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ring-1 ${u.role === 'owner' ? 'bg-brand-50 text-brand-700 ring-brand/40' : 'bg-ink-50 text-ink-700 ring-ink-200'}`}
                  data-testid={`team-role-${u.id}`}>{u.active ? ROLE_LABEL[u.role] : 'מושבת'}</span>
                {a.toggleRole && (
                  <Button size="sm" variant="outline" disabled={busy} data-testid={`team-toggle-${u.id}`}
                    onClick={() => void run(u, a.toggleRole!)}>{pending === a.toggleRole ? 'לחצו שוב לאישור' : roleButtonLabel(a.toggleRole)}</Button>
                )}
                {a.deactivate && (
                  <Button size="sm" variant="danger" disabled={busy} data-testid={`team-off-${u.id}`}
                    onClick={() => void run(u, 'deactivate')}>{pending === 'deactivate' ? 'לחצו שוב לאישור' : 'השבתה'}</Button>
                )}
                {a.reactivate && (
                  <Button size="sm" variant="outline" disabled={busy} data-testid={`team-on-${u.id}`}
                    onClick={() => void run(u, 'reactivate')}>{pending === 'reactivate' ? 'לחצו שוב לאישור' : 'הפעלה מחדש'}</Button>
                )}
                {a.reset && (
                  <Button size="sm" variant="outline" disabled={busy} data-testid={`team-reset-${u.id}`}
                    onClick={() => void run(u, 'reset')}>{pending === 'reset' ? 'לחצו שוב לאישור' : 'איפוס כניסה'}</Button>
                )}
                {a.why && <span className="text-xs text-ink-500 w-full">{a.why}</span>}
                {pending && <p role="status" className="text-xs text-amber-900 w-full" data-testid={`team-confirm-${u.id}`}>{confirmText(u, pending)}</p>}
              </li>
            );
          })}
        </ul>
      )}
      <p className="text-xs text-ink-500">עובד ששכח סיסמה או איבד את הטלפון עם אפליקציית האימות — «איפוס כניסה» בשורה שלו. הוספת עובד חדש (עם אימות דו-שלבי) — עדיין דרך התמיכה הטכנית.</p>
    </Card>
  );
}
