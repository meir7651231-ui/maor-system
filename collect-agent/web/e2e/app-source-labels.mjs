// גבי עיצוב 20.12 (ממצא שיווק edcae939 · market.md §2.6–§2.7): תוויות המקורות בהגדרות. מול שרת DEMO=1 אמיתי, בלי שמירה:
//  בחירת «רווחית» ⇒ title «…בתשלום נוסף לרווחית, או ייבוא קובץ» + הסבר גלוי (₪199 + מע״מ, CSV) · «EZcount» ⇒ «ייבוא קובץ בלבד»
//  + «אין סנכרון אוטומטי», בלי «בבדיקה». 390 בהיר+כהה + דסקטופ: בלי גלישה/חיתוך, ≥44px, AA, 0 שגיאות, אפס יציאות.
// הרצה: node e2e/app-source-labels.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8449, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-source-labels') });
const ok = (c, m) => { if (!c) throw new Error(m); };
await waitHealthy(base, srv);
const H = { Authorization: `Bearer ${TOKEN}` };
const ob = async () => (await (await fetch(base + '/outbox', { headers: H })).json()).messages.length;
const src0 = (await (await fetch(base + '/settings', { headers: H })).json()).source?.system;
const ob0 = await ob();
const errors = [];
const b = await launchChromium(chromium);
try {
  for (const [w, h, scheme, tag] of [[390, 844, 'light', '390-light'], [390, 844, 'dark', '390-dark'], [1366, 900, 'light', 'desktop']]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
    await p.goto(`${base}/app/#/settings`);
    for (const [key, title, re] of [
      ['rivhit', 'סנכרון אוטומטי בתשלום נוסף לרווחית, או ייבוא קובץ', /תוסף בתשלום לספק.*₪199 \+ מע״מ לחודש.*CSV/s],
      ['ezcount', 'ייבוא קובץ בלבד', /אין סנכרון אוטומטי.*CSV/s]]) {
      const chip = p.getByTestId(`source-${key}`);
      await chip.waitFor();
      ok(await chip.getAttribute('title') === title, `${tag}/${key}: title «${await chip.getAttribute('title')}»`);
      await chip.click();
      const ex = p.getByTestId(`source-explain-${key}`);
      await ex.waitFor();
      const t = await ex.innerText();
      ok(re.test(t) && !/בבדיקה/.test(t), `${tag}/${key}: «${t}»`);
      // גבי עיצוב 21.12 (גבי בדיקות 20.12 🟠): EZcount = מסלול CSV נקי — בלי סטטוס חיבור ובלי הבטחת מפתח עתידית
      const st = await p.getByTestId('source-status').innerText();
      if (key === 'ezcount') {
        ok(await p.getByTestId('source-file-only').isVisible(), `${tag}/ezcount: אין מסלול קובץ`);
        for (const bad of ['🔌', 'לא מחובר', 'יתעדכן אחרי שמירה', 'בגרסה הבאה', 'חיבור מפתח'])
          ok(!st.includes(bad), `${tag}/ezcount: «${bad}» עדיין בקופסה: «${st}»`);
        ok(/ייבוא קובץ CSV בלבד/.test(st) && /לאשר שהסכום עדיין פתוח/.test(st), `${tag}/ezcount: «${st}»`);
      } else ok(await p.getByTestId('source-file-only').count() === 0, `${tag}/${key}: מסלול קובץ במקור עם API`);
      await p.getByTestId('source-status').evaluate(e => e.scrollIntoView({ block: 'center' }));
      if (w === 390) {
        const m = await p.evaluate(measure390);
        ok(m.pageScroll <= 0 && !m.overflow.length, `${tag}/${key}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
        ok(!m.clipped.length, `${tag}/${key}: חיתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
        ok(!m.small.length, `${tag}/${key}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
      } else ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${tag}: גלילה רוחבית`);
      const { fails } = await scan(p);
      ok(!fails.length, `${tag}/${key}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
      if (out) await p.getByTestId('source-status').screenshot({ path: `${out}/design-source-labels-${key}-${tag}.png` });
    }
    ok(!(await p.locator('body').innerText()).includes('בבדיקה מול הספק'), `${tag}: «בבדיקה מול הספק» עדיין במסך`);
    await ctx.close();
  }
  ok((await (await fetch(base + '/settings', { headers: H })).json()).source?.system === src0, 'המקור נשמר בשרת (אמור להיות בלי שמירה)');
  ok(await ob() === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-source-labels: רווחית = בתשלום נוסף אצלם או קובץ (₪199 + מע״מ), EZcount = ייבוא קובץ בלבד, בלי «בבדיקה»; 390 בהיר+כהה + דסקטופ, AA, ≥44px, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
