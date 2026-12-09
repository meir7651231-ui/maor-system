// גבי עיצוב 8.12 (Grok): /ui — (2) «הצגת עוד» ברשימות במקום כל השורות; (3) כרטיסי «דורש טיפול שלך» כמו /app/,
// וכרטיס תקלת SMS בלי שמות ספקים («ספק ה-SMS» בלבד). השרת האמיתי (DEMO=1); /owner/inbox, /open-list, /auth/me
// מוזרקים (makeInject) כדי לייצר 60 התראות ו-130 ממתינות. 390px+דסקטופ · בהיר+כהה · AA · יעד 40px · 0 שגיאות.
// הרצה: node e2e/ui-notices-lists.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, makeInject, runPy } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8413, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-ui-notices-lists') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const SMS_STORED = 'ה-SMS לא יוצאים: שני ספקי ה-SMS (019 והגיבוי InforU) נכשלים מאז 05.12 18:40 (7 ניסיונות). התזכורות שאישרתם לא נשלחות ב-SMS וממתינות — הן ייצאו לבד כשהספקים יחזרו. מיילים ממשיכים לצאת כרגיל. אם זה נמשך — בדקו את חשבון ה-SMS (יתרה/הרשאה) או פנו לספק.';
// מנהל 713: ה-/owner/inbox כאן מוזרק, אז הניקוי של השרת (owner_safe_card — מאז גבי עיצוב 9.12 הממשק כבר לא מחזיק
// טבלת שמות ספקים) לא רץ מעצמו. הנוסח הישן מהמאגר עובר דרך הפונקציה האמיתית של השרת ⇒ הכרטיס שנבדק = מה שבעל העסק רואה.
const SMS_BODY = await runPy('import sys; from app.channels import owner_safe_card; print(owner_safe_card(sys.argv[1]))', [SMS_STORED], { cwd: ROOT });
ok(SMS_BODY && SMS_BODY !== SMS_STORED && !/019|InforU/i.test(SMS_BODY), `השרת לא ניקה את הנוסח הישן: ${SMS_BODY}`);
const sys = (id, intent, body, cid = null) => ({ id, customer_id: cid, direction: 'system', channel: 'owner', body, intent, created_at: '2026-12-08T08:00:00+00:00', payload: null, message_id: null });
const baseInbox = () => [
  sys(9001, 'sms_outage', SMS_BODY),
  sys(9002, 'plan_corrupt', 'נתוני הסדר התשלומים של דנה לוי נפגמו, וההסדר בוטל. התזכורות חוזרות לאישורכם.', 1),
  sys(9003, 'settings_changed', 'קישור התשלום שונה ע״י עובד/ת. ודאו שזה אתם.'),
  sys(9004, 'email_bounce_review', 'המייל של לקוח חזר. המיילים אליו מושהים עד שתכריעו.', 2),
  sys(9005, 'trial_ending', 'נותרו 3 ימים לתקופת הניסיון.'),
  ...Array.from({ length: 55 }, (_, i) => sys(8000 + i, 'max_reminders', `נשלחו 3 תזכורות ללקוח ${i + 1} — מומלץ קשר אישי.`)),
];
const pending = Array.from({ length: 130 }, (_, i) => ({ id: 70000 + i, customer: `לקוח בדיקה ${i + 1}`, number: String(5000 + i), amount_agorot: 10000 + i * 100, currency: 'ILS', due: '2026-12-20', source: 'csv' }));
await waitHealthy(base, srv);
const errors = [], routeErrors = [];
const inject = makeInject(routeErrors);
const b = await launchChromium(chromium);
try {
  let inbox = baseInbox(), staff = false;
  const page = async (vw, scheme) => {
    const ctx = await b.newContext({ viewport: vw, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    p.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
    await inject(p, /\/owner\/inbox$/, route => route.fulfill({ json: inbox }));
    await inject(p, /\/owner\/inbox\/\d+\/done$/, route => {
      const id = +/inbox\/(\d+)\/done/.exec(route.request().url())[1]; inbox = inbox.filter(r => r.id !== id);
      return route.fulfill({ json: { ok: true } });
    });
    await inject(p, /\/open-list$/, route => route.fulfill({ json: { enabled: true, pending } }));
    await inject(p, /\/dashboard(\?|$)/, async route => {
      const r = await route.fetch(); const j = await r.json(); j.totals.open_unreviewed = pending.length; j.totals.owner_inbox = inbox.length;
      await route.fulfill({ response: r, json: j });
    });
    await inject(p, /\/auth\/me$/, async route => staff ? route.fulfill({ json: { actor: 'user:2', kind: 'user', name: 'עובדת', owner: false } }) : route.continue());
    return { ctx, p };
  };
  const aa = async (pg, where) => { const { fails } = await scan(pg); ok(!fails.length, `ניגודיות < AA ב-${where}: ` + JSON.stringify(fails.slice(0, 3))); };
  const noH = async (pg, where) => ok(await pg.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `גלילה רוחבית: ${where}`);
  const minH = async (loc, h, where) => { for (const bx of await loc.evaluateAll(es => es.map(e => e.getBoundingClientRect().height))) ok(bx >= h - 0.5, `${where}: יעד ${bx}px < ${h}`); };
  for (const [vw, tag] of [[{ width: 390, height: 844 }, 'mobile'], [{ width: 1366, height: 900 }, 'desktop']]) {
    for (const scheme of ['light', 'dark']) {
      inbox = baseInbox(); staff = false;
      const { ctx, p } = await page(vw, scheme);
      await p.goto(`${base}/ui`);
      const ni = p.locator('#ni:not([hidden])'); await ni.waitFor();
      // (3) כרטיסים: 50 ראשונים + «הצגת עוד 10 (נותרו 10)»
      await p.waitForFunction(() => document.querySelectorAll('#niList [data-testid="ui-notice"]').length === 50);
      const more = p.getByTestId('ui-more-ni');
      ok((await more.textContent()).trim() === 'הצגת עוד 10 (נותרו 10)', `${tag}: ni more: ${await more.textContent()}`);
      ok((await p.locator('#niH').textContent()) === 'דורש טיפול שלך (60)', 'כותרת עם מונה');
      // תקלת SMS: כותרת ייעודית, בלי שמות ספקים
      const sms = p.locator('[data-testid="ui-notice"][data-intent="sms_outage"]');
      const st = await sms.textContent();
      ok(st.includes('שליחת SMS לא זמינה כרגע — התזכורות ממתינות') && st.includes('ספק ה-SMS וגם ערוץ הגיבוי נכשלים מאז 05.12 18:40'), `sms: ${st}`);
      ok(!/019|InforU|ספקי|הספקים|הודעה מגבי/.test(st), `שם ספק / כותרת כללית: ${st}`);
      ok(await sms.evaluate(e => e.classList.contains('warn')), 'פס טון אזהרה');
      // 🧩 plan_corrupt ⇒ גלולת יומן הלקוח
      const pc = p.locator('[data-intent="plan_corrupt"] [data-testid="ui-notice-audit"]');
      ok((await pc.getAttribute('href')) === '/app/#/audit?c=1', 'יומן הלקוח');
      // 📭 bounce ⇒ להכרעה במסך הניהול, בלי «טופל»
      ok(await p.locator('[data-intent="email_bounce_review"] [data-testid="ui-notice-decide"]').count() === 1, 'bounce: קישור הכרעה');
      ok(await p.locator('[data-intent="email_bounce_review"] [data-testid="ui-notice-done"]').count() === 0, 'bounce: בלי טופל');
      // סדר: trial_ending ראשון
      ok((await p.locator('#niList > li').first().getAttribute('data-intent')) === 'trial_ending', 'trial_ending ראשון');
      await minH(p.locator('#ni .pill, #ni .acts button, .lmore button'), 40, `${tag} יעדי מגע`);
      await noH(p, `/ui ${tag}`); await aa(p, `/ui ${tag} ${scheme}`);
      if (out) await p.locator('#ni').screenshot({ path: `${out}/design-ui-notices-${tag}-${scheme}.png` });
      if (out && tag === 'mobile') await sms.screenshot({ path: `${out}/design-ui-sms-card-${scheme}.png` });
      // «הצגת עוד» ⇒ 60, הכפתור יורד, הפוקוס על הכרטיס הראשון שנוסף
      await more.click();
      await p.waitForFunction(() => document.querySelectorAll('#niList [data-testid="ui-notice"]').length === 60);
      ok(await p.getByTestId('ui-more-ni').count() === 0, 'more נשאר');
      ok(await p.evaluate(() => document.activeElement === document.querySelectorAll('#niList > li')[50]), 'פוקוס על הכרטיס ה-51');
      // «✓ טופל» בשתי לחיצות ⇒ הכרטיס יורד
      const done = p.locator('[data-intent="trial_ending"] [data-testid="ui-notice-done"]');
      await done.click(); ok((await done.textContent()) === 'בטוח? לחצו שוב', 'לחיצה ראשונה = חימוש');
      ok(await p.locator('[data-intent="trial_ending"]').count() === 1, 'נסגר בלחיצה אחת');
      await done.click();
      await p.waitForFunction(() => !document.querySelector('[data-intent="trial_ending"]'));
      await p.locator('#niDone:not([hidden])').waitFor();
      ok(await p.evaluate(() => document.activeElement?.id === 'niH'), 'פוקוס חזר לכותרת');
      // (2) ממתינות לאישור: 50 מתוך 130 + «הצגת עוד 50 (נותרו 80)»
      await p.waitForFunction(() => document.querySelectorAll('#olList > li').length === 50);
      const om = p.getByTestId('ui-more-ol');
      ok((await om.textContent()).trim() === 'הצגת עוד 50 (נותרו 80)', `ol more: ${await om.textContent()}`);
      await om.click();
      await p.waitForFunction(() => document.querySelectorAll('#olList > li').length === 100);
      ok((await p.getByTestId('ui-more-ol').textContent()).trim() === 'הצגת עוד 30 (נותרו 30)', 'ol more 2');
      ok(await p.evaluate(() => document.activeElement === document.querySelectorAll('#olList > li')[50]), 'פוקוס על שורה 51');
      await p.locator('#olAll').click();
      ok((await p.locator('#olOk').textContent()) === 'אישור (130)', 'הכול סומן');
      ok((await p.getByTestId('ui-ol-hidden-marked').textContent()) === 'כולל 30 שסומנו ולא מוצגות כרגע ברשימה', 'סומנו ומוסתרות');
      await noH(p, `/ui ol ${tag}`); await aa(p, `/ui ol ${tag} ${scheme}`);
      if (out && scheme === 'light') await p.locator('#ol').screenshot({ path: `${out}/design-ui-open-list-more-${tag}.png` });
      await ctx.close();
      // עובד/ת: התראת-ביטחון נעולה עם תג «בעל העסק בלבד»
      inbox = baseInbox(); staff = true;
      const s = await page(vw, scheme);
      await s.p.goto(`${base}/ui`); await s.p.locator('#ni:not([hidden])').waitFor();
      const sc = s.p.locator('[data-intent="settings_changed"]'); await sc.waitFor();
      ok(await sc.locator('button[disabled]').count() === 1 && (await sc.textContent()).includes('🔒 בעל העסק בלבד'), 'staff: נעול');
      ok(await sc.locator('[data-testid="ui-notice-done"]').count() === 0, 'staff: בלי טופל פעיל');
      await aa(s.p, `/ui staff ${tag} ${scheme}`);
      if (out && scheme === 'light') await sc.screenshot({ path: `${out}/design-ui-notice-staff-${tag}.png` });
      await s.ctx.close();
    }
  }
  ok(!errors.length && !routeErrors.length, 'שגיאות: ' + [...errors, ...routeErrors].join(' | '));
  console.log('✓ /ui: כרטיסי «דורש טיפול שלך» (60 ⇒ 50+«הצגת עוד», 📵 בלי שמות ספקים, 🧩 יומן הלקוח, 📭 להכרעה, ✓ טופל בשתי לחיצות, 🔒 לעובד/ת) · ממתינות 130 ⇒ 50/100/130 + «כולל 30 שסומנו» · פוקוס · 390px+דסקטופ · בהיר+כהה · AA · יעד 40px · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
