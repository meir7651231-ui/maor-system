// גבי עיצוב 25.12 (Grok · H10 R5; שרת: חיבורים §37 `33af809a`): תגית מצב אימות שם השולח ב-SMS בהגדרות (/app/#/settings).
// שרת DEMO=1 אמיתי, בלי יירוט. השרת מחזיר `sms.sender_verified`; מאומת ⇔ השם הנוכחי הוא השם שאומת (בדמו: StudioDemo).
//  (1) טעינה ⇒ «✅ שם השולח אומת»; (2) עריכת השם בלי שמירה ⇒ «✏️ שם שולח חדש… אחרי השמירה»;
//  (3) שמירה ⇒ השרת מחזיר false (החלפת שם מבטלת אימות) ⇒ «⏳ ממתין לאימות… מייל במקום SMS; בלי מייל — ממתינות»;
//  (4) החזרה לשם שאומת ושמירה ⇒ «✅» שוב (השרת). 390 במצב בהיר ובמצב כהה (ל-/app אין ערכה כהה — Grok 21.12 —
//  מוודאים שהוא נשאר קריא), AA, ≥44px, בלי גלישה, אפס יציאות ללקוחות (רק התראת-אבטחה לבעלים על כל שמירה), 0 שגיאות. הרצה: node e2e/app-sender-verified.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, clickSave } from './lib.mjs';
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
ok(s0.sms?.sender_verified === true && s0.sms?.sender === 'StudioDemo', 'הדמו לא מתחיל משם מאומת: ' + JSON.stringify(s0.sms));
const ob0 = (await get('/outbox')).messages.length;
const errors = [];
const b = await launchChromium(chromium);
const WANT = { verified: ['✅ שם השולח אומת', /יוצאות בשם הזה/], changed: ['✏️ שם שולח חדש', /אחרי השמירה ספק ה-SMS יצטרך לאשר/],
  pending: ['⏳ שם השולח ממתין לאימות', /במייל במקום ב-SMS\. ללקוחות בלי כתובת מייל הן ממתינות/] };
try {
  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
    await p.goto(`${base}/app/#/settings`);
    const field = p.getByLabel('שם השולח ב-SMS');
    await field.waitFor();
    const st = p.getByTestId('sender-status');
    const expect = async (state, step) => {
      const tag = `${scheme}/${step}`;
      await p.locator(`[data-testid="sender-status"][data-state="${state}"]`).waitFor();
      ok((await p.getByTestId('sender-status-label').innerText()).trim() === WANT[state][0], `${tag}: תווית`);
      ok(WANT[state][1].test(await st.innerText()), `${tag}: «${await st.innerText()}»`);
      await field.evaluate(e => e.scrollIntoView({ block: 'center' }));
      const m = await p.evaluate(measure390);
      ok(m.pageScroll <= 0 && !m.overflow.length, `${tag}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
      ok(!m.clipped.length, `${tag}: חיתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
      ok(!m.small.length, `${tag}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
      const { fails } = await scan(p);
      ok(!fails.length, `${tag}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
      if (out) await field.locator('xpath=ancestor::*[contains(@class,"p-5")][1]')
        .screenshot({ path: `${out}/design-sender-verified-${state}-390-${scheme}.png` });
    };
    const save = async stage => {
      const r = p.waitForResponse(x => /\/settings$/.test(x.url()) && x.request().method() !== 'GET');
      await clickSave(p, `${scheme}: ${stage}`);
      ok((await r).ok(), `שמירה נכשלה (${stage})`);
    };
    await expect('verified', '1-load');
    await field.fill('NewName1');
    await expect('changed', '2-edited');
    await save('שם חדש');
    await expect('pending', '3-saved');
    ok((await get('/settings')).sms?.sender_verified === false, `${scheme}: השרת לא ביטל אימות אחרי החלפת שם`);
    await field.fill('StudioDemo');
    await expect('changed', '4-revert-edited');
    await save('חזרה לשם שאומת');
    await expect('verified', '5-revert-saved');
    ok((await get('/settings')).sms?.sender_verified === true, `${scheme}: חזרה לשם שאומת לא החזירה אימות`);
    await ctx.close();
  }
  // כל שמירה של שם השולח ⇒ התראת אבטחה לבעל העסק («שונו הגדרות רגישות») — צפוי. ללקוחות: אפס.
  { const ob = (await get('/outbox')).messages.slice(ob0);
    ok(!ob.some(m => m.audience !== 'owner'), 'משהו יצא ללקוח: ' + JSON.stringify(ob.filter(m => m.audience !== 'owner').map(m => m.to)));
    ok(ob.length === 4 && ob.every(m => /שם השולח ב-SMS/.test(m.body)), 'התראות לבעלים: ' + ob.length); }
  ok((await get('/settings')).sms?.sender === 'StudioDemo', 'השם לא חזר ל-StudioDemo');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-sender-verified: מול השרת האמיתי — ✅ אומת · ✏️ שם נערך · שמירת שם חדש ⇒ ⏳ ממתין (מייל במקום SMS) · חזרה לשם שאומת ⇒ ✅; 390 בהיר+כהה, AA, ≥44px, אפס יציאות ללקוחות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
