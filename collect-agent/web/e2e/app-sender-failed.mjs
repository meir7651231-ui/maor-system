// גבי עיצוב 28.12 (הכרעת Grok: מאומת / ממתין / נכשל): מצב «❌ אימות שם השולח נכשל» — חוזה מוצע לחיבורים `sms.sender_status:"failed"`.
// השרת עוד לא מחזיר את השדה ⇒ שרת DEMO=1 אמיתי + יירוט GET /settings בלבד (inject מ-lib — בקרה: בלי יירוט ⇒ «✅ אומת»).
//  /app/#/settings + /ui (שורה מעל הלוח): תווית, הסבר «בחרו שם אחר ושמרו», «🚫 העלייה לאוויר חסומה», 390 בהיר+כהה, AA, ≥44px,
//  בלי גלישה, 0 שגיאות. הרצה: node e2e/app-sender-failed.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, makeInject } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8473, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-sender-failed') });
const ok = (c, m) => { if (!c) throw new Error(m); };
await waitHealthy(base, srv);
const errors = [], routeErrors = [];
const inject = makeInject(routeErrors);
const b = await launchChromium(chromium);
const LABEL = '❌ אימות שם השולח נכשל';
try {
  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    let mode = 'real';
    const hook = async pg => inject(pg, '**/settings', async route => {
      if (route.request().method() !== 'GET' || mode === 'real') return route.continue();
      const r = await route.fetch(); const j = await r.json();
      j.sms = { ...j.sms, sender_verified: false, sender_status: 'failed' };
      await route.fulfill({ response: r, json: j });
    });
    const watch = (pg, pre) => {
      pg.on('pageerror', e => errors.push(`${pre} pageerror: ${e.message}`));
      pg.on('console', m => { if (m.type() === 'error') errors.push(`${pre} console: ${m.text()}`); });
      pg.on('response', x => { if (x.status() >= 400) errors.push(`${pre} ${x.status()} ${x.url()}`); });
    };
    // /app — בקרה (אמיתי) ואז נכשל
    for (const m of ['real', 'failed']) {
      mode = m;
      const p = await ctx.newPage(); watch(p, `${scheme}/${m}`); await hook(p);
      await p.goto(`${base}/app/#/settings`);
      const want = m === 'real' ? 'verified' : 'failed';
      await p.locator(`[data-testid="sender-status"][data-state="${want}"]`).waitFor();
      const st = p.getByTestId('sender-status');
      if (m === 'failed') {
        ok((await p.getByTestId('sender-status-label').innerText()).trim() === LABEL, `${scheme}: תווית`);
        ok(/ספק ה-SMS לא אישר את השם/.test(await st.innerText()) && /בחרו שם אחר ושמרו/.test(await st.innerText()), `${scheme}: «${await st.innerText()}»`);
        ok(/^🚫 העלייה לאוויר חסומה עד האימות/.test((await p.getByTestId('sender-golive-block').innerText()).trim()), `${scheme}: חסימת עלייה`);
        ok(!/019|InforU/.test(await st.innerText()), `${scheme}: שם ספק בטקסט`);
        await st.evaluate(e => e.scrollIntoView({ block: 'center' }));
        const mm = await p.evaluate(measure390);
        ok(mm.pageScroll <= 0 && !mm.overflow.length && !mm.clipped.length && !mm.small.length, `${scheme}: 390 ${JSON.stringify(mm).slice(0, 300)}`);
        const { fails } = await scan(p);
        ok(!fails.length, `${scheme}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
        if (out) await p.getByLabel('שם השולח ב-SMS').locator('xpath=ancestor::*[contains(@class,"p-5")][1]')
          .screenshot({ path: `${out}/design-sender-failed-app-390-${scheme}.png` });
      } else ok(await p.getByTestId('sender-golive-block').count() === 0, `${scheme}: בקרה — חסימה במצב מאומת`);
      await p.close();
    }
    // /ui — שורה מעל הלוח
    mode = 'failed';
    const u = await ctx.newPage(); watch(u, `ui/${scheme}`); await hook(u);
    await u.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    await u.locator('[data-testid="ui-sender-status"][data-state="failed"]').waitFor();
    const us = u.getByTestId('ui-sender-status'), ut = await us.innerText();
    ok(ut.includes(LABEL) && /בחרו שם אחר ושמרו/.test(ut) && /להגדרות/.test(ut) && /העלייה לאוויר חסומה עד האימות/.test(ut), `/ui ${scheme}: «${ut}»`);
    await us.scrollIntoViewIfNeeded();
    const um = await u.evaluate(measure390);
    ok(um.pageScroll <= 0 && !um.overflow.length, `/ui ${scheme}: גלישה ${JSON.stringify(um.overflow.slice(0, 3))}`);
    const { fails: uf } = await scan(u);
    ok(!uf.length, `/ui ${scheme}: ניגודיות < AA: ` + JSON.stringify(uf.slice(0, 3)));
    if (out) await us.screenshot({ path: `${out}/design-sender-failed-ui-390-${scheme}.png` });
    await ctx.close();
  }
  ok(!routeErrors.length, 'יירוט:\n' + routeErrors.join('\n'));
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-sender-failed: «❌ אימות שם השולח נכשל» (sender_status:"failed") ב-/app וב-/ui — הסבר + «🚫 העלייה לאוויר חסומה»; בקרה בלי השדה ⇒ ✅; 390 בהיר + כהה, AA, ≥44px, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
