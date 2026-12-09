// מנהל 706: אישור-מחדש (סיסמה + קוד אימות) לפעולות צוות רגישות — בכרטיס «צוות ותפקידים» מול שרת גבי אמיתי (DEMO=1,
// dry-run), כבעל עסק **מחובר** (סשן אישי, לא הטוקן המשותף — שפטור). שעון הדמו קבוע ⇒ חלון הכניסה לא פג לבד, ולכן
// הסירוב הראשון (403 + X-Gabi-Reauth, בדיוק כמו שהשרת עונה אחרי החלון — tests/test_mgr706_team_reauth.py) מוזרק
// פעם אחת; כל השאר אמיתי: POST /auth/reauth עם קוד שגוי ⇒ שגיאה בטופס והשרת לא השתנה; סיסמה + קוד נכונים ⇒
// הפעולה שהמתינה מתבצעת לבד (בלי לחיצה נוספת) והשרת התעדכן; «ביטול» ⇒ כלום לא קרה. 390px + דסקטופ: 0 גלישה,
// יעדים ≥44px, ניגודיות AA, אפס שגיאות. דרישה: npm run build. הרצה: node e2e/team-reauth.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { join } from 'node:path';
import { srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, assertPortFree, tempDir, runPy } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = new URL('../..', import.meta.url).pathname;
const out = process.argv[2];
const ok = (c, m) => { if (!c) throw new Error(m); };
const PORT = 8431, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const USER = { email: 'demo-reauth@biz.example', password: 'demo-reauth-password-1', secretFile: join(tempDir('gabi-e2e-'), 'totp') };
const STAFF = 'demo-staff3@biz.example';
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: root, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN, PORT: String(PORT),
    DEMO_USER_EMAIL: USER.email, DEMO_USER_PASSWORD: USER.password, DEMO_USER_SECRET_FILE: USER.secretFile,
    DEMO_STAFF_EMAIL: STAFF, DEMO_STAFF_PASSWORD: 'demo-staff3-password-1' }, stdio: srvStdio('server-team-reauth') });
const H = { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' };
// קוד TOTP לשעון הקבוע של הדמו, בהיסט של צעדים (30 ש׳): קוד חד-פעמי ⇒ כל שימוש צריך counter גדול מהקודם (חלון ±1)
const totpCodes = async () => (await runPy(
  'import sys; from app import totp; from app.demo import DEMO_NOW\n'
  + 's = open(sys.argv[1]).read().strip()\n'
  + 'print(",".join(totp.code_at(s, DEMO_NOW.timestamp() + 30 * k) for k in (-1, 0, 1)))',
  [USER.secretFile], { cwd: root })).split(',');
const b = await launchChromium(chromium); const errors = [];
try {
  await waitHealthy(base, srv);
  const [cLogin, cA, cB] = await totpCodes();
  const team = async () => (await (await fetch(`${base}/team`, { headers: H })).json()).users;
  const sid = (await team()).find(u => u.email === STAFF)?.id;
  ok(sid, 'עובדת הדמו לא נוצרה');
  const role = async () => (await team()).find(u => u.id === sid).role;
  const audits = async what => JSON.stringify(await (await fetch(`${base}/audit`, { headers: H })).json()).split(`"${what}"`).length - 1;
  const lr = await fetch(`${base}/auth/login`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: USER.email, password: USER.password, code: cLogin }) });
  ok(lr.ok, `כניסת בעל העסק: ${lr.status} ${await lr.clone().text()}`);
  const tok = (await lr.json()).token;
  let failed = 0;
  for (const [name, vp, to, want, good] of [['mobile', { width: 390, height: 844 }, 'owner', 'בעל העסק', cA],
    ['desktop', { width: 1366, height: 900 }, 'staff', 'עובד', cB]]) {
    const p = await b.newPage({ viewport: vp });
    p.on('pageerror', e => errors.push(String(e)));
    // 403 הוא חלק מהמסע (הסירוב שמבקש אישור, והקוד השגוי) — הדפדפן רושם אותו לקונסול
    p.on('console', m => m.type() === 'error' && !/fonts\.g|403/.test(m.text()) && errors.push(m.text()));
    let injected = 0;
    await p.route(`**/team/${sid}/role`, route => injected++ ? route.continue() : route.fulfill({
      status: 403, contentType: 'application/json', headers: { 'X-Gabi-Reauth': 'required' },
      body: JSON.stringify({ detail: 'לפעולה הזאת צריך לאשר שוב סיסמה וקוד אימות' }) }));
    await p.goto(`${base}/app/#/settings?token=${tok}`);
    await p.getByTestId('settings-live').waitFor();
    const btn = p.getByTestId(`team-toggle-${sid}`);
    await btn.waitFor();
    await btn.scrollIntoViewIfNeeded();
    const before = await role();
    await btn.click(); await btn.click();
    const form = p.getByTestId('team-reauth');
    await form.waitFor();
    ok(await p.getByTestId('toast').count() === 0 || !/לא עודכן/.test(await p.getByTestId('toast').textContent()), `${name}: הדרישה לאישור הוצגה ככשל`);
    ok(await p.evaluate(() => document.activeElement?.getAttribute('data-testid')) === 'team-reauth-pw', `${name}: הפוקוס לא עבר לשדה הסיסמה`);
    ok(/אישור נוסף/.test(await form.textContent()), `${name}: אין כותרת שמסבירה מה מאשרים`);
    ok(await p.getByTestId('team-reauth-ok').isDisabled(), `${name}: «אישור» פעיל בלי סיסמה וקוד`);
    ok(await role() === before, `${name}: השרת השתנה לפני האישור`);
    // ביטול ⇒ הטופס נסגר, כלום לא קרה; ואז שוב
    await p.getByTestId('team-reauth-cancel').click();
    await form.waitFor({ state: 'detached' });
    ok(await role() === before, `${name}: «ביטול» שינה את השרת`);
    injected = 0;
    await btn.click(); await btn.click();
    await form.waitFor();
    // קוד שגוי ⇒ שגיאה בטופס, השדות מתנקים, השרת לא השתנה, והמשתמש נשאר מחובר
    await p.getByTestId('team-reauth-pw').fill(USER.password);
    await p.getByTestId('team-reauth-code').fill('000 000');
    await p.getByTestId('team-reauth-ok').click();
    await p.getByTestId('team-reauth-error').filter({ hasText: 'שגויים' }).waitFor();
    failed++;
    ok(await p.getByTestId('team-reauth-pw').inputValue() === '' && await p.getByTestId('team-reauth-code').inputValue() === '', `${name}: הסיסמה / הקוד נשארו בשדות אחרי כשל`);
    ok(await role() === before && await audits('reauth_failed') === failed, `${name}: קוד שגוי — השרת השתנה או שאין audit`);
    ok(await p.getByTestId('settings-live').isVisible(), `${name}: קוד שגוי ניתק את המשתמש`);
    const m = await p.evaluate(measure390);
    ok(m.pageScroll <= 0 && !m.overflow.length, `${name}: גלישה אופקית ${JSON.stringify(m.overflow.slice(0, 3))}`);
    ok(!m.clipped.length, `${name}: טקסט חתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
    if (name === 'mobile') ok(!m.small.length, `${name}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
    const { fails } = await scan(p);
    ok(!fails.length, `${name}: ניגודיות < AA ${JSON.stringify(fails.slice(0, 3))}`);
    if (out) await form.screenshot({ path: `${out}/team-reauth-${name === 'mobile' ? '390' : 'desktop'}.png` });
    // סיסמה + קוד נכונים ⇒ הפעולה שהמתינה מתבצעת בלי לחיצה נוספת
    await p.getByTestId('team-reauth-pw').fill(USER.password);
    await p.getByTestId('team-reauth-code').fill(good);
    await p.getByTestId('team-reauth-ok').click();
    await p.waitForFunction(([id, w]) => document.querySelector(`[data-testid="team-role-${id}"]`)?.textContent === w, [sid, want]);
    ok(await p.getByTestId('team-reauth').count() === 0, `${name}: הטופס נשאר אחרי הצלחה`);
    ok(await role() === to, `${name}: השרת לא התעדכן (${await role()} ≠ ${to})`);
    await p.close();
  }
  ok(await audits('reauth') === 2, `audit: reauth ×${await audits('reauth')} (ציפינו 2)`);
  ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
  console.log('✓ team-reauth: סירוב ⇒ טופס אישור (פוקוס, ביטול), קוד שגוי ⇒ שגיאה בלי שינוי ובלי ניתוק, נכון ⇒ הפעולה מתבצעת; 390+דסקטופ, AA, אפס שגיאות');
} finally { await b.close(); srv.kill(); }
