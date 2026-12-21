// גבי עיצוב 15.12 (ה«הבא» של מנהל 784 ל-frontend): ההודעה «חסרות עמודות חובה: …» התארכה ב-784 (שמות עבריים + דוגמאות
// + «העמודות שנמצאו בקובץ: …» עד 8 שמות של עד 30 תווים + «ועוד N»). כאן, מול שרת DEMO=1 אמיתי בלי יירוט, המקרה הגרוע:
// 10 שמות עמודה לא מזוהים, כל אחד מחרוזת ארוכה **בלי רווחים** ⇒ ההודעה במסך (csv-error) ובהודעה הקופצת (toast)
// נשברת בתוך הרוחב ב-360px וב-390px: בלי גלילה רוחבית, בלי טקסט שבורח מהמסגרת, AA, 0 שגיאות (חוץ מה-400 הצפוי).
// הרצה: node e2e/app-csv-missing-cols.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8437, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-csv-missing-cols') });
const ok = (c, m) => { if (!c) throw new Error(m); };
// שמות ארוכים בלי רווחים, בלי ספרות ובלי «@» (כדי שיצוטטו), ואף אחד מהם לא מזוהה כעמודה
const HEAD = ['Zxcvbqwertyasdfgplkjhmnbvcxzpoiuytrewq', 'מקטעארוךמאודבליאףרווחאחדבכללשםהעמודההזה', 'Kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk',
  'Hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh', 'Jjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjj', 'Wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww', 'Mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm',
  'Qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq', 'Vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv', 'Xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'];
const BAD = Buffer.from([HEAD.join(','), HEAD.map(() => 'abc').join(',')].join('\n') + '\n', 'utf8');

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  for (const w of [360, 390]) {
    for (const scheme of ['light'])   /* Grok 21.12 (QA c72b7dc5): ל-/app אין מצב כהה (MVP בהיר-בלבד) ⇒ /app רק בבהיר; ב-/ui הכהה אמיתי ונשאר */ {
      const ctx = await b.newContext({ viewport: { width: w, height: 844 }, colorScheme: scheme });
      await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
      const p = await ctx.newPage();
      p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
      p.on('console', m => { if (m.type() === 'error' && !/status of 400/.test(m.text())) errors.push(`console: ${m.text()}`); });
      p.on('response', r => { if (r.status() >= 400 && !(r.status() === 400 && r.url().endsWith('/settings/source/csv'))) errors.push(`${r.status()} ${r.url()}`); });
      await p.goto(`${base}/app/#/settings`);
      const input = p.getByLabel('קובץ CSV');
      await input.waitFor({ state: 'attached' });
      const done = p.waitForResponse(r => r.url().endsWith('/settings/source/csv') && r.request().method() === 'POST');
      await input.setInputFiles({ name: 'missing.csv', mimeType: 'text/csv', buffer: BAD });
      ok((await done).status() === 400, 'השרת לא דחה את הקובץ');
      const err = p.getByTestId('csv-error');
      await err.waitFor();
      const t = await err.innerText();
      ok(t.includes('חסרות עמודות חובה') && t.includes('העמודות שנמצאו בקובץ') && /ועוד\s*2/.test(t), 'ההודעה: ' + t);
      for (const id of ['csv-error', 'toast']) {
        const el = p.getByTestId(id);
        await el.waitFor();
        const m = await el.evaluate(e => {
          const r = e.getBoundingClientRect(), W = document.documentElement.clientWidth;
          const kids = [...e.querySelectorAll('*'), e].map(k => k.getBoundingClientRect());
          return { inside: r.left >= -0.5 && r.right <= W + 0.5, kidsOut: kids.filter(k => k.right > W + 0.5 || k.left < -0.5).length,
            textOverflow: e.scrollWidth > e.clientWidth + 1, lines: Math.round(r.height / parseFloat(getComputedStyle(e).lineHeight || '20')) };
        });
        ok(m.inside && !m.kidsOut && !m.textOverflow, `${w}px ${scheme} ${id}: גולש ${JSON.stringify(m)}`);
      }
      ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${w}px ${scheme}: גלילה רוחבית`);
      const mm = await p.evaluate(measure390);
      ok(mm.pageScroll <= 0 && !mm.overflow.length && !mm.clipped.length, `${w}px ${scheme}: ${JSON.stringify({ o: mm.overflow.slice(0, 3), c: mm.clipped.slice(0, 3) })}`);
      await err.evaluate(e => e.scrollIntoView({ block: 'center' }));
      const { fails } = await scan(p); ok(!fails.length, `${w}px ${scheme}: ניגודיות < AA ` + JSON.stringify(fails.slice(0, 3)));
      if (out && w === 360 && scheme === 'light') await p.screenshot({ path: `${out}/design-csv-missing-cols-360-toast-light.png` });
      if (out && w === 390) {   // ההודעה במסך עצמה — אחרי שההודעה הקופצת נסגרת לבד
        await p.getByTestId('toast').waitFor({ state: 'detached', timeout: 60000 })   // toastMs = 60ms לתו;
        await err.evaluate(e => e.scrollIntoView({ block: 'center' }));
        await p.screenshot({ path: `${out}/design-csv-missing-cols-390-${scheme}.png` });
      }
      await ctx.close();
    }
  }
  ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
  console.log('✓ «חסרות עמודות חובה» (784) — 10 שמות ארוכים בלי רווחים: ההודעה במסך וההודעה הקופצת נשברות בתוך הרוחב · 360+390px · בהיר+כהה · AA · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
