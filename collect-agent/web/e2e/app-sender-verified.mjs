// גבי עיצוב 25.12 (Grok · H10 R5, צד אינטגרציות): תגית מצב אימות שם השולח ב-SMS בהגדרות (/app/#/settings).
// שרת DEMO=1 אמיתי. השרת עוד לא מחזיר `sms.sender_verified` (integrations §36ב), לכן:
//  (0) בלי שינוי: השרת של היום ⇒ אין תגית (לא מנחשים);
//  (1–3) התשובה האמיתית של GET /settings + השדה בלבד (route.fetch ⇒ json ⇒ sms.sender_verified) — true ⇒ «✅ אומת»,
//      false ⇒ «⏳ ממתין לאימות… במייל במקום ב-SMS»; עריכת השם בלי שמירה ⇒ «✏️ שם שולח חדש… אחרי השמירה».
//  390 במצב בהיר ובמצב כהה (ל-/app אין ערכה כהה — Grok 21.12 — מוודאים שהוא נשאר קריא), AA, ≥44px, בלי גלישה,
//  בלי שמירה ובלי יציאות, 0 שגיאות. הרצה: node e2e/app-sender-verified.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8464, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-sender-verified') });
const ok = (c, m) => { if (!c) throw new Error(m); };
await waitHealthy(base, srv);
const H = { Authorization: `Bearer ${TOKEN}` };
const get = async p => (await fetch(base + p, { headers: H })).json();
const s0 = await get('/settings');
ok(!('sender_verified' in (s0.sms || {})), 'השרת כבר מחזיר sender_verified — לעדכן את הבדיקה להריץ בלי הזרקה');
const ob0 = (await get('/outbox')).messages.length;
const errors = [];
const b = await launchChromium(chromium);
try {
  for (const scheme of ['light', 'dark']) {
    for (const v of [undefined, true, false, 'changed']) {
      const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
      await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
      const p = await ctx.newPage();
      p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
      p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
      p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
      p.on('request', r => { if (r.method() !== 'GET' && /\/settings/.test(r.url())) errors.push(`שמירה: ${r.method()} ${r.url()}`); });
      if (v !== undefined) await p.route(/\/settings$/, async route => {
        if (route.request().method() !== 'GET') return route.continue();
        const res = await route.fetch();
        const j = await res.json();
        j.sms = { ...j.sms, sender_verified: v === 'changed' ? true : v };
        await route.fulfill({ response: res, json: j });
      });
      await p.goto(`${base}/app/#/settings`);
      const field = p.getByLabel('שם השולח ב-SMS');
      await field.waitFor();
      await p.getByTestId('source-status').waitFor();
      const tag = `${scheme}/${v === undefined ? 'server-today' : v}`;
      const st = p.getByTestId('sender-status');
      if (v === undefined) {
        await p.waitForTimeout(300);
        ok(await st.count() === 0, `${tag}: תגית בלי שדה מהשרת`);
      } else {
        if (v === 'changed') await field.fill('NewName1');
        await st.waitFor();
        const want = { true: ['verified', '✅ שם השולח אומת', /יוצאות בשם הזה/], false: ['pending', '⏳ שם השולח ממתין לאימות', /במייל במקום ב-SMS/],
          changed: ['changed', '✏️ שם שולח חדש', /אחרי השמירה/] }[String(v)];
        ok(await st.getAttribute('data-state') === want[0], `${tag}: מצב ${await st.getAttribute('data-state')}`);
        ok((await p.getByTestId('sender-status-label').innerText()).trim() === want[1], `${tag}: תווית`);
        ok(want[2].test(await st.innerText()), `${tag}: «${await st.innerText()}»`);
      }
      await field.evaluate(e => e.scrollIntoView({ block: 'center' }));
      const m = await p.evaluate(measure390);
      ok(m.pageScroll <= 0 && !m.overflow.length, `${tag}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
      ok(!m.clipped.length, `${tag}: חיתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
      ok(!m.small.length, `${tag}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
      const { fails } = await scan(p);
      ok(!fails.length, `${tag}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
      if (out) await field.locator('xpath=ancestor::*[contains(@class,"p-5")][1]')
        .screenshot({ path: `${out}/design-sender-verified-${v === undefined ? 'none' : v}-390-${scheme}.png` });
      await ctx.close();
    }
  }
  ok((await get('/outbox')).messages.length === ob0, 'משהו יצא');
  ok((await get('/settings')).sms?.sender === s0.sms?.sender, 'שם השולח נשמר בשרת (אמור להיות בלי שמירה)');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-sender-verified: שרת היום ⇒ אין תגית; sender_verified=true ⇒ ✅ אומת · false ⇒ ⏳ ממתין, מייל במקום SMS · שם נערך ⇒ ✏️ יתעדכן אחרי השמירה; 390 בהיר+כהה, AA, ≥44px, בלי שמירה, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
