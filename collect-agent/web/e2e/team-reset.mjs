// גבי עיצוב (Grok 8.12, המשך מבקר 382): «איפוס כניסה» בכרטיס «צוות ותפקידים» מול שרת גבי אמיתי (DEMO=1, dry-run).
// 390px ודסקטופ: הכפתור בשורת העובדת, אישור בלחיצה שנייה (השרת לא נוגע בלחיצה הראשונה), פאנל «פרטי כניסה חדשים»
// מקבל פוקוס, ובאמת עובד: כניסה ב-/auth/login עם הסיסמה הזמנית + קוד TOTP שמחושב מהמפתח המוצג ⇒ 200; הסיסמה
// הישנה ⇒ נכשלת. אחרי «הסתרה» / טעינה מחדש הפרטים לא חוזרים. 0 גלישה, יעדים ≥44px, ניגודיות AA, אפס שגיאות.
// דרישה: npm run build. הרצה: node e2e/team-reset.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { createHmac, randomBytes } from 'node:crypto';
import { srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, assertPortFree, runPy } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = new URL('../..', import.meta.url).pathname;
const out = process.argv[2];
const ok = (c, m) => { if (!c) throw new Error(m); };
const PORT = 8419, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const STAFF = 'demo-staff@biz.example', OLD_PW = 'demo-staff-password-1';
// RFC 6238 — אותו חישוב כמו app/totp.py, כדי להוכיח שהמפתח שעל המסך הוא המפתח שהשרת מצפה לו
const totpCode = (secret, t = Date.now() / 1000) => {
  const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567', clean = secret.replace(/[\s=]/g, '').toUpperCase();
  let bits = ''; for (const c of clean) bits += A.indexOf(c).toString(2).padStart(5, '0');
  const key = Buffer.from(bits.match(/.{8}/g).map(x => parseInt(x, 2)));
  const ctr = Buffer.alloc(8); ctr.writeBigUInt64BE(BigInt(Math.floor(t / 30)));
  const h = createHmac('sha1', key).update(ctr).digest(), o = h[19] & 15;
  return String(((h.readUInt32BE(o) & 0x7fffffff) % 1e6)).padStart(6, '0');
};
// שרת הדמו רץ על שעון קבוע (app/demo.py → DEMO_NOW) — הקוד מחושב לזמן של השרת, לא לזמן של המחשב
const SERVER_NOW = Number(await runPy('from app.demo import DEMO_NOW; print(DEMO_NOW.timestamp())', [], { cwd: root }));
const login = (password, code) => fetch(`${base}/auth/login`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ email: STAFF, password, code }) });
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: root, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN, PORT: String(PORT),
    DEMO_USER_EMAIL: 'demo-team@biz.example', DEMO_USER_PASSWORD: 'demo-team-password-1',
    DEMO_STAFF_EMAIL: STAFF, DEMO_STAFF_PASSWORD: OLD_PW }, stdio: srvStdio('server-team-reset') });
const H = { Authorization: `Bearer ${TOKEN}` };
const b = await launchChromium(chromium); const errors = [];
try {
  await waitHealthy(base, srv);
  const t0 = (await (await fetch(`${base}/team`, { headers: H })).json()).users;
  const sid = t0.find(u => u.email === STAFF)?.id;
  ok(sid, 'עובדת הדמו לא נוצרה: ' + JSON.stringify(t0));
  const audits = async () => JSON.stringify(await (await fetch(`${base}/audit`, { headers: H })).json()).split('team_credentials_reset').length - 1;
  let resets = 0;
  for (const [name, vp] of [['mobile', { width: 390, height: 844 }], ['desktop', { width: 1366, height: 900 }]]) {
    const ctx = await b.newContext({ viewport: vp });
    await ctx.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: base });
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(String(e)));
    p.on('console', m => m.type() === 'error' && !/fonts\.g|401/.test(m.text()) && errors.push(m.text()));
    await p.goto(`${base}/app/#/settings?token=${TOKEN}`);
    await p.getByTestId('settings-live').waitFor();
    const btn = p.getByTestId(`team-reset-${sid}`);
    await btn.waitFor();
    ok((await btn.textContent()) === 'איפוס כניסה', `${name}: תווית הכפתור`);
    await btn.scrollIntoViewIfNeeded();
    await btn.click();
    ok((await btn.textContent()) === 'לחצו שוב לאישור', `${name}: אין אישור בלחיצה שנייה`);
    ok(/יפסיקו לעבוד/.test(await p.getByTestId(`team-confirm-${sid}`).textContent()), `${name}: אין הסבר מה יקרה`);
    ok(await audits() === resets, `${name}: השרת איפס כבר בלחיצה הראשונה`);
    if (out && name === 'mobile') await p.getByTestId(`team-row-${sid}`).screenshot({ path: `${out}/design-team-reset-confirm-390.png` });
    await btn.click();
    const panel = p.getByTestId('team-creds');
    await panel.waitFor();
    resets++;
    ok(await audits() === resets, `${name}: אין audit לאיפוס`);
    ok(await p.evaluate(() => document.activeElement?.getAttribute('data-testid')) === 'team-creds', `${name}: הפוקוס לא עבר לפאנל הפרטים`);
    const pw = (await p.getByTestId('team-creds-pw').textContent()).trim();
    const key = (await p.getByTestId('team-creds-key').textContent()).replace(/\s/g, '');
    ok(/^[a-z2-9]{5}-[a-z2-9]{5}-[a-z2-9]{5}$/.test(pw), `${name}: סיסמה זמנית בצורה לא צפויה: ${pw}`);
    ok((await p.getByTestId('team-creds-email').textContent()) === STAFF, `${name}: המייל בפאנל`);
    ok((await p.getByTestId('team-creds-otpauth').getAttribute('href')).startsWith('otpauth://totp/'), `${name}: קישור האימות`);
    if (out) {   // המסך כפי שבעל העסק רואה: הפאנל בראש, אחרי שהטוסט ירד
      await panel.evaluate(e => e.scrollIntoView({ block: 'start' }));
      await p.getByTestId('toast').waitFor({ state: 'detached', timeout: 15000 });
      await p.screenshot({ path: `${out}/design-team-reset-creds-${name === 'mobile' ? '390' : 'desktop'}.png` });
    }
    // העתקה ⇒ הלוח מכיל בדיוק את הסיסמה / המפתח (בלי רווחי הקבוצות)
    await p.getByTestId('team-creds-copy-pw').click();
    ok(await p.evaluate(() => navigator.clipboard.readText()) === pw, `${name}: העתקת הסיסמה`);
    await p.getByTestId('team-creds-copy-key').click();
    ok(await p.evaluate(() => navigator.clipboard.readText()) === key, `${name}: העתקת המפתח`);
    // ההוכחה: הפרטים שעל המסך באמת מכניסים, והישנים לא
    ok((await login(OLD_PW, totpCode(key, SERVER_NOW))).status !== 200, `${name}: הסיסמה הישנה עדיין עובדת`);
    const r = await login(pw, totpCode(key, SERVER_NOW));
    ok(r.status === 200 && (await r.json()).token, `${name}: כניסה עם הפרטים החדשים נכשלה (${r.status})`);
    const m = await p.evaluate(measure390);
    ok(m.pageScroll <= 0 && !m.overflow.length, `${name}: גלישה אופקית ${JSON.stringify(m.overflow.slice(0, 3))}`);
    ok(!m.clipped.length, `${name}: טקסט חתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
    if (name === 'mobile') ok(!m.small.length, `${name}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
    const { fails } = await scan(p);
    ok(!fails.length, `${name}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
    await p.getByTestId('team-creds-hide').click();
    ok(await panel.count() === 0, `${name}: «הסתרה» לא הסתירה`);
    await p.reload(); await p.getByTestId(`team-reset-${sid}`).waitFor();
    ok(await p.getByTestId('team-creds').count() === 0 && !(await p.content()).includes(pw), `${name}: הפרטים חזרו אחרי טעינה`);
    await ctx.close();
  }
  const inbox = JSON.stringify(await (await fetch(`${base}/owner/inbox`, { headers: H })).json());
  ok(inbox.split('אופסו').length - 1 >= 2, 'אין התראת «פרטי הכניסה אופסו» לבעל העסק');
  ok(!errors.length, 'שגיאות בדפדפן: ' + errors.join(' | '));
  console.log('✓ team-reset: «איפוס כניסה» — אישור כפול, פאנל פעם-אחת עם פוקוס, העתקה, הפרטים החדשים מכניסים והישנים לא, התראה+audit, 390px/44px/AA, אפס שגיאות');
} finally { await b.close(); srv.kill(); }
