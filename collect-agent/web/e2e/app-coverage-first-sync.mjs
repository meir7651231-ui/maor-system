// גבי עיצוב 21.12 (Grok · H10 R4, «להציג אחרי הסנכרון/הייבוא הראשון», a9fa8f7f): כיסוי פרטי הקשר **בסנכרון הראשון**,
// «לפני המעבר על הרשימה». שרת דמו אמיתי **לפני** הסנכרון הראשון (0 חשבוניות), בלי יירוט:
//  (1) לפני: אין קופסה — לא בבית ולא בהגדרות (אין מה לספור).
//  (2) הסנכרון הראשון (POST /sync, כמו המתזמן) ⇒ בלי רענון דף, ניווט בתוך האפליקציה: במסך הבית קופסת 📇 עם
//      «מתוך N… Z בלי פרטי קשר» + רמז «לא תצא תזכורת» + קישור להגדרות; בהגדרות אותה ספירה. זהה ל-GET /contact-coverage.
//  (3) ייבוא CSV מההגדרות ⇒ חזרה לבית: הספירה התעדכנה למספרים החדשים של השרת.
//  390 בהיר + דסקטופ: בלי גלישה/חיתוך, ≥44px, AA, 0 שגיאות, אפס יציאות.
// דרישה: npm run build. הרצה: node e2e/app-coverage-first-sync.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8453, base = `http://127.0.0.1:${PORT}`;
const ROOT = new URL('../..', import.meta.url).pathname;
const PY = `
import sys, uvicorn
from app.demo import build_demo_service
from app.main import create_app
svc, fake, clock = build_demo_service()   # בלי run_scenario ⇒ לפני הסנכרון הראשון
uvicorn.run(create_app(svc), host="127.0.0.1", port=int(sys.argv[1]), log_level=sys.argv[2])
`;
const ok = (c, m) => { if (!c) throw new Error(m); };
const line = c => `מתוך ${c.invoices === 1 ? 'חשבונית פתוחה אחת' : `${c.invoices} חשבוניות פתוחות`}: ${c.sms} עם נייד · ${c.email_only} מייל בלבד · ${c.none} בלי פרטי קשר`;
const CSV = n => Buffer.from(['מספר חשבונית,שם לקוח,טלפון,מייל,סכום,תאריך לתשלום',
  `98${n}1,מייל בלבד,,c98${n}1@example.com,300,2026-12-01`, `98${n}2,עם נייד,050-00008${n}2,,250,2026-12-03`].join('\n') + '\n', 'utf8');
const errors = [];
const check = async (p, tag, mobile) => {
  if (mobile) {
    const m = await p.evaluate(measure390);
    ok(m.pageScroll <= 0 && !m.overflow.length, `${tag}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
    ok(!m.clipped.length, `${tag}: חיתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
    ok(!m.small.length, `${tag}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
  } else ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${tag}: גלילה רוחבית`);
  const { fails } = await scan(p);
  ok(!fails.length, `${tag}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
};
const b = await launchChromium(chromium);
try {
  let i = 0;
  // Grok 21.12 (QA c72b7dc5): ל-/app אין מצב כהה (MVP בהיר-בלבד) ⇒ /app רק בבהיר; ב-/ui הכהה אמיתי ונשאר
  for (const [w, h, scheme, tag] of [[390, 844, 'light', '390-light'], [1366, 900, 'light', 'desktop']]) {
    i++;
    // שרת חדש לכל תצורה — כל אחת מתחילה **לפני** הסנכרון הראשון
    const TOKEN = randomBytes(32).toString('base64url'), H = { Authorization: `Bearer ${TOKEN}` };
    const api = async (pth, o = {}) => { const r = await fetch(base + pth, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${pth}: ${r.status}`); return r.json(); };
    await assertPortFree(PORT);
    const srv = spawnServer('python3', ['-c', PY, String(PORT), srvLogLevel()],
      { cwd: ROOT, env: { ...process.env, OWNER_API_TOKEN: TOKEN }, stdio: srvStdio(`server-app-coverage-first-sync-${tag}`) });
    const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: scheme });
    try {
      await waitHealthy(base, srv);
      const ob0 = (await api('/outbox')).messages.length;
      await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
      const p = await ctx.newPage();
      p.on('pageerror', e => errors.push(`${tag} pageerror: ${e.message}`));
      p.on('console', m => { if (m.type() === 'error') errors.push(`${tag} console: ${m.text()}`); });
      p.on('response', x => { if (x.status() >= 400) errors.push(`${tag} ${x.status()} ${x.url()}`); });
      const home = p.getByTestId('home-contacts');

      // (1) לפני הסנכרון הראשון
      ok((await api('/contact-coverage')).invoices === 0, 'השרת כבר מסונכרן — הבדיקה לא מוכיחה «ראשון»');
      let cov = p.waitForResponse(r => r.url().endsWith('/contact-coverage'));
      await p.goto(`${base}/app/#/dashboard`);
      await cov;
      ok(await home.count() === 0, `${tag}: קופסה בבית לפני שיש חשבוניות`);
      cov = p.waitForResponse(r => r.url().endsWith('/contact-coverage'));
      await p.evaluate(() => { location.hash = '#/settings'; });
      await cov;
      ok(await p.getByTestId('source-contacts').count() === 0, `${tag}: קופסה בהגדרות לפני שיש חשבוניות`);

      // (2) הסנכרון הראשון — בצד השרת, כמו המתזמן. בלי רענון דף: ניווט פנימי לבית
      const s = await api('/sync', { method: 'POST' });
      const first = await api('/contact-coverage');
      ok(first.invoices > 0 && first.none >= 1, 'הסנכרון הראשון: ' + JSON.stringify([s, first]));
      await p.evaluate(() => { location.hash = '#/dashboard'; });
      await home.waitFor();
      const t1 = await home.innerText();
      ok(t1.includes(line(first)), `${tag}: בית «${t1}» מול השרת «${line(first)}»`);
      ok(/לא תצא תזכורת/.test(t1) && await home.getAttribute('data-tone') === 'warn', `${tag}: רמז/טון «${t1}»`);
      const link = home.getByRole('link', { name: 'למקור החשבוניות בהגדרות ←' });
      ok(await link.getAttribute('href') === '#/settings', `${tag}: קישור`);
      await home.evaluate(e => e.scrollIntoView({ block: 'center' }));
      await check(p, `${tag} בית`, w === 390);
      if (out) await home.screenshot({ path: `${out}/design-coverage-first-sync-home-${tag}.png` });
      await link.click();
      const src = p.getByTestId('source-contacts');
      await src.waitFor();
      ok((await src.innerText()).includes(line(first)), `${tag}: הגדרות «${await src.innerText()}»`);

      // (3) ייבוא CSV ⇒ חזרה לבית ⇒ מספרים חדשים
      const done = p.waitForResponse(r => r.url().endsWith('/settings/source/csv') && r.request().method() === 'POST');
      await p.getByLabel('קובץ CSV').setInputFiles({ name: 'first.csv', mimeType: 'text/csv', buffer: CSV(i) });
      ok((await done).ok(), `${tag}: הייבוא נכשל`);
      await p.getByTestId('csv-contacts').waitFor();
      const after = await api('/contact-coverage');
      ok(after.invoices > first.invoices, 'הייבוא לא הוסיף חשבוניות: ' + JSON.stringify([first, after]));
      await p.evaluate(() => { location.hash = '#/dashboard'; });
      await p.waitForFunction(want => document.querySelector('[data-testid="home-contacts"]')?.textContent?.includes(want), line(after));
      ok(await home.count() === 1, `${tag}: יותר מקופסה אחת בבית`);
      ok((await api('/outbox')).messages.length === ob0, `${tag}: משהו יצא ללקוח`);
    } finally { await ctx.close(); srv.kill(); await new Promise(r => srv.once('exit', r)); }
  }
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log(`✓ app-coverage-first-sync: H10·R4 — לפני הסנכרון הראשון אין קופסה; אחריו (בלי רענון דף) 📇 בבית ובהגדרות זהה לשרת + רמז + קישור; אחרי ייבוא הבית מתעדכן; ${i} תצורות (390 בהיר, דסקטופ), AA, ≥44px, אפס יציאות, 0 שגיאות`);
} finally { await b.close(); }
