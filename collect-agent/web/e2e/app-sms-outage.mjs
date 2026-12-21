// גבי עיצוב (משימת מקשר על 2902654a, team/integrations §26): שני ספקי ה-SMS נכשלים מעל שעה ⇒ `/dashboard.sms_outage`
// ⇒ באנר בבית, ב-/app/ וב-/ui: «שליחת SMS לא זמינה כרגע — התזכורות ממתינות ויישלחו כשהשירות יחזור», בלי שמות ספקים
// ובלי מונחים טכניים; השדה מתרוקן ⇒ הבאנר יורד. השרת האמיתי (DEMO=1) מחזיר sms_outage=null — זה נבדק; ההשבתה עצמה
// מוזרקת לתשובת /dashboard (makeInject), כי בהדגמה אין ספק אמיתי שאפשר להפיל (ההוכחה בשרת: tests/test_integrations_422_sms_outage.py).
// דסקטופ+390px, בהיר+כהה, AA, בלי גלילה רוחבית, 0 שגיאות. הרצה: node e2e/app-sms-outage.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, makeInject } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8403, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
const TEXT = 'שליחת SMS לא זמינה כרגע — התזכורות ממתינות ויישלחו כשהשירות יחזור';
// מנהל 657 (HHHHHHH): חשבון ה-SMS נדחה (יתרה/הרשאה) ⇒ נוסח ייעודי
const ACCOUNT_TEXT = 'חשבון ה-SMS חסום — כנראה נגמרה היתרה או פגה ההרשאה. התזכורות ממתינות ויישלחו כשהחשבון יחזור לפעול';
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-sms-outage') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async p => { const r = await fetch(base + p, { headers: H }); ok(r.ok, `${p}: ${r.status}`); return r.json(); };
const OUTAGE = { since: '2026-12-05T16:40:00+00:00', last_failure: '2026-12-05T18:00:00+00:00', failures: 7, hours: 1.4, over_threshold: true, alerted: true };
await waitHealthy(base, srv);
const errors = [], routeErrors = [];
const inject = makeInject(routeErrors);
const b = await launchChromium(chromium);
try {
  const real = await api('/dashboard');
  ok('sms_outage' in real && real.sms_outage === null, 'השרת: sms_outage צריך להיות null בלי השבתה: ' + JSON.stringify(real.sms_outage));
  ok((await api('/dashboard?view=list')).sms_outage === null, 'השרת (view=list): sms_outage');
  let outage = true, account = false;
  const page = async (vw, scheme) => {
    const ctx = await b.newContext({ viewport: vw, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    p.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
    await inject(p, /\/dashboard(\?|$)/, async route => {
      const r = await route.fetch(); const j = await r.json();
      if (outage) j.sms_outage = account ? { ...OUTAGE, account: true } : OUTAGE;
      await route.fulfill({ response: r, json: j });
    });
    return { ctx, p };
  };
  const aa = async (pg, where) => { const { fails } = await scan(pg); ok(!fails.length, `ניגודיות < AA ב-${where}: ` + JSON.stringify(fails.slice(0, 3))); };
  const noH = async (pg, where) => ok(await pg.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `גלילה רוחבית: ${where}`);
  for (const [vw, tag] of [[{ width: 1366, height: 900 }, 'desktop'], [{ width: 390, height: 844 }, 'mobile']]) {
    for (const scheme of ['light', 'dark']) {
      outage = true;
      const { ctx, p } = await page(vw, scheme);
      const order = async (sinceSel, scope) => p.evaluate(([sel, root]) => {
        const r = document.querySelector(root), d = r.querySelector(sel), rg = document.createRange();
        const tw = document.createTreeWalker(r, NodeFilter.SHOW_TEXT); let n, at = null;
        while ((n = tw.nextNode())) { const i = n.data.indexOf('מאז'); if (i >= 0) { rg.setStart(n, i); rg.setEnd(n, i + 3); at = rg.getBoundingClientRect(); break; } }
        const db = d.getBoundingClientRect(), rects = d.getClientRects().length;
        return { rtl: at && at.left > db.left, oneLine: rects === 1 };
      }, [sinceSel, scope]);
      // Grok 21.12 (QA c72b7dc5): ל-/app אין מצב כהה (MVP בהיר-בלבד) ⇒ /app רק בבהיר; ב-/ui הכהה אמיתי ונשאר
      if (scheme === 'light') {
        // /app/
        await p.goto(`${base}/app/#/dashboard`);
        const banner = p.getByTestId('sms-outage-banner');
        await banner.waitFor();
        const txt = await banner.textContent();
        ok(txt.includes(TEXT), `${tag}/${scheme}: /app/ טקסט: ${txt}`);
        ok(!/019|InforU|ספק|API|provider/i.test(txt), `${tag}/${scheme}: מונח טכני/שם ספק בבאנר: ${txt}`);
        ok((await p.getByTestId('sms-outage-since').textContent()) === '05.12 18:40', `${tag}: «מאז» לא בשעון ישראל`);
        ok(await banner.getAttribute('role') === 'alert', 'role=alert');
        const oa = await order('[data-testid="sms-outage-since"]', '[data-testid="sms-outage-banner"]');
        ok(oa.rtl && oa.oneLine, `${tag}: /app/ «מאז» לפני התאריך (ימין) ובשורה אחת: ${JSON.stringify(oa)}`);
        await noH(p, `/app/ ${tag}`); await aa(p, `/app/ ${tag} ${scheme}`);
        if (out) await banner.screenshot({ path: `${out}/sms-outage-app-${tag}-${scheme}.png` });
      }
      // /ui
      await p.goto(`${base}/ui`);
      const w = p.locator('#smsWarn:not([hidden])');
      await w.waitFor();
      const ut = await w.textContent();
      ok(ut.includes(TEXT) && ut.includes('מאז 05.12 18:40'), `${tag}/${scheme}: /ui טקסט: ${ut}`);
      ok(!/019|InforU/.test(ut), '/ui: שם ספק');
      const ou = await order('#smsSince bdi', '#smsWarn');
      ok(ou.rtl && ou.oneLine, `${tag}: /ui «מאז» לפני התאריך ובשורה אחת: ${JSON.stringify(ou)}`);
      await noH(p, `/ui ${tag}`); await aa(p, `/ui ${tag} ${scheme}`);
      if (out) await w.screenshot({ path: `${out}/sms-outage-ui-${tag}-${scheme}.png` });
      // חשבון חסום ⇒ נוסח ייעודי בשני המסכים
      account = true;
      await p.reload(); await p.locator('#smsWarn:not([hidden])').waitFor();
      await p.waitForFunction(t => document.getElementById('smsWarn')?.textContent.includes(t), ACCOUNT_TEXT);
      await noH(p, `/ui חשבון ${tag}`); await aa(p, `/ui חשבון ${tag} ${scheme}`);
      await p.goto(`${base}/app/#/dashboard`);
      await p.getByTestId('sms-outage-banner').filter({ hasText: ACCOUNT_TEXT }).waitFor();
      await noH(p, `/app/ חשבון ${tag}`); await aa(p, `/app/ חשבון ${tag} ${scheme}`);
      if (out) await p.getByTestId('sms-outage-banner').screenshot({ path: `${out}/sms-account-app-${tag}-${scheme}.png` });
      account = false;
      await p.goto(`${base}/ui`); await p.locator('#smsWarn:not([hidden])').waitFor();
      // השדה מתרוקן ⇒ הבאנר יורד (שני המסכים)
      outage = false;
      await p.reload(); await p.locator('#dash').waitFor();
      await p.waitForFunction(() => document.getElementById('smsWarn')?.hidden === true);
      await p.goto(`${base}/app/#/dashboard`); await p.getByTestId('kpis').waitFor();
      ok(await p.getByTestId('sms-outage-banner').count() === 0, `${tag}/${scheme}: הבאנר נשאר אחרי שההשבתה הסתיימה`);
      await ctx.close();
    }
  }
  ok(!errors.length && !routeErrors.length, 'שגיאות: ' + [...errors, ...routeErrors].join(' | '));
  console.log('✓ השבתת SMS: באנר «שליחת SMS לא זמינה כרגע…» ב-/app/ וב-/ui (בלי שמות ספקים, «מאז» בשעון ישראל) · חשבון חסום ⇒ נוסח ייעודי · יורד כשהשדה מתרוקן · השרת האמיתי null · דסקטופ+390px · בהיר+כהה · AA · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
