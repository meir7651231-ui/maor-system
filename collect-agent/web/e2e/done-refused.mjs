// מנהל 755: «טופל» שהשרת סירב לו (200 + done:false + reason — עצירת שחזור 177א, מייל חוזר 192, בדיקת זיכוי 754)
// הוצג בשני הממשקים כ«סומן כטופל»; ב-/ui הכרטיס גם נעלם מהמסך עד הרענון הבא. כאן מול שרת DEMO=1 אמיתי (dry-run):
// כרטיס סוף-ניסיון אמיתי; רק תשובת ה-POST /owner/inbox/{id}/done מיורטת ומוחלפת בסירוב (נוסח השרת של 754).
// ⇒ בשני הממשקים: הסיבה מוצגת, אין «סומן כטופל», הכרטיס נשאר. בקרה: בלי היירוט «טופל» מוריד את הכרטיס.
// דרישה: npm run build. הרצה: node e2e/done-refused.mjs
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const PORT = 8167, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
const REASON = 'התזכורות ללקוח עדיין עצורות בגלל הקבלה/הזיכוי. בדקו במערכת החשבוניות, ואז «חידוש» בכרטיס הלקוח.';
const ok = (c, m) => { if (!c) throw new Error(m); };
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN, PORT: String(PORT), DEMO_TRIAL_START: '2026-10-28' }, stdio: srvStdio('server-done-refused') });
await waitHealthy(base, srv);
const inbox = async () => (await (await fetch(`${base}/owner/inbox`, { headers: { Authorization: `Bearer ${TOKEN}` } })).json())
  .filter(r => r.intent === 'trial_ending').length;
const errors = [];
const b = await launchChromium(chromium);
try {
  ok(await inbox() === 1, 'הדמו לא פתח כרטיס סוף ניסיון');
  const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  let refuse = true, hits = 0;
  await ctx.route(/\/owner\/inbox\/\d+\/done$/, async route => {
    if (!refuse) return route.continue();
    hits++;
    const id = Number(route.request().url().match(/inbox\/(\d+)\/done/)[1]);
    await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id, done: false, credit_review: true, reason: REASON }) });
  });
  const page = async url => {
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error' && !/fonts\.g/.test(m.text())) errors.push(`console: ${m.text()}`); });
    await p.goto(url);
    return p;
  };

  // ── /ui ──
  const u = await page(`${base}/ui`);
  const uCard = u.locator('[data-testid="ui-notice"][data-intent="trial_ending"]');
  await uCard.waitFor();
  const uBtn = uCard.getByTestId('ui-notice-done');
  await uBtn.click(); await uCard.getByTestId('ui-notice-done').click();
  await u.locator('#niErr').filter({ hasText: 'לא בוצע' }).waitFor();
  ok((await u.locator('#niErr').textContent()).includes(REASON), '/ui: סיבת הסירוב לא מוצגת');
  ok(await u.locator('#niDone').isHidden(), '/ui: «סומן כטופל» הוצג על סירוב');
  ok(await uCard.count() === 1, '/ui: הכרטיס נעלם אחרי סירוב');
  ok(await uCard.getByTestId('ui-notice-done').isEnabled(), '/ui: כפתור «טופל» נשאר נעול אחרי סירוב');

  // ── /app ──
  const a = await page(`${base}/app/#/dashboard?token=${TOKEN}`);
  const aCard = a.locator('[data-testid="notice"][data-intent="trial_ending"]');
  await aCard.waitFor();
  await aCard.getByTestId('notice-done').click(); await aCard.getByTestId('notice-done').click();
  const toast = a.getByTestId('toast');
  await toast.filter({ hasText: 'לא בוצע' }).waitFor();
  const tt = await toast.textContent();
  ok(tt.includes(REASON), `/app: סיבת הסירוב לא מוצגת: ${tt}`);
  ok(!tt.includes('סומן כטופל'), '/app: «סומן כטופל» הוצג על סירוב');
  ok(await aCard.count() === 1, '/app: הכרטיס נעלם אחרי סירוב');
  ok(hits === 2, `ציפינו ל-2 בקשות «טופל» מיורטות, היו ${hits}`);
  ok(await inbox() === 1, 'הכרטיס ירד בשרת למרות היירוט');

  // ── בקרה: בלי יירוט «טופל» עובד כרגיל ──
  refuse = false;
  await u.reload(); await uCard.waitFor();
  await uCard.getByTestId('ui-notice-done').click(); await uCard.getByTestId('ui-notice-done').click();
  await u.locator('#niDone').filter({ hasText: 'סומן כטופל' }).waitFor();
  ok(await uCard.count() === 0, '/ui (בקרה): הכרטיס לא ירד');
  ok(await inbox() === 0, 'בקרה: הכרטיס לא ירד בשרת');
} finally { await b.close(); srv.kill(); }
ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
console.log('✓ «טופל» שסורב: הסיבה מוצגת ב-/ui וב-/app, בלי «סומן כטופל», הכרטיס נשאר · בקרה: «טופל» רגיל מוריד את הכרטיס · 0 שגיאות');
