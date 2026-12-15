// גבי עיצוב 15.12 (ה«הבא» של מנהל 785 ל-frontend): 422 של בדיקת הקלט בשרת מגיע כרשימה. /ui הציג «לא נסגרה: הבקשה
// נכשלה (שגיאה 422)» — בלי הסבר. עכשיו הסבר שדה-שדה, כמו /app/ (validationText). מול שרת DEMO=1 אמיתי, בלי יירוט:
// מרשם הבקשות ב-/ui · 15.12: הספירה בממשק יושרה לשרת (code points, e2e/emoji-length.mjs) ⇒ «👍👍👍» כבר לא פותח את הכפתור.
// ה-422 נשאר נתיב גיבוי (ממשק ישן / שדה שהממשק לא בודק) ⇒ נשלח «👍👍👍» דרך אותו api()+failed() שהכפתור מריץ ⇒ 422 אמיתי ⇒
// «לא נסגרה: ההערה: קצר מדי (לפחות 5 תווים)» — בלי «422», בלי אנגלית ובלי מה שהוקלד · הבקשה נשארת פתוחה בשרת ·
// תיעוד תקין ⇒ נסגרת. 390px בהיר+כהה, בלי גלישה, AA, 0 שגיאות (חוץ מה-422 הצפוי). הרצה: node e2e/ui-validation-422.mjs [צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8439, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-ui-validation-422') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: H }); ok(r.ok, `${p}: ${r.status}`); return r.json(); };
await waitHealthy(base, srv);
const errors = [];
let got422 = 0;
const b = await launchChromium(chromium);
try {
  const [A] = (await api('/customers')).filter(c => c.name);
  for (const scheme of ['light', 'dark']) {
    const id = (await api(`/customers/${A.id}/dsr`, { method: 'POST', body: JSON.stringify({ kind: 'access', note: 'ביקש בטלפון' }) })).id;
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error' && !/status of 422/.test(m.text())) errors.push(`console: ${m.text()}`); });
    p.on('response', r => { if (r.status() === 422 && r.url().endsWith(`/dsr/${id}/done`)) got422++; else if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
    await p.goto(base + '/ui');
    const row = p.locator(`#ds li[data-sid="${id}"]`);
    await row.waitFor();
    const btn = row.getByRole('button', { name: 'סגירת הבקשה' });
    await row.locator('textarea').fill('👍👍👍');
    ok(await btn.isDisabled(), 'הכפתור נפתח על 3 תווים (הספירה לא כמו בשרת)');
    const before = got422;
    // אותו קוד שהכפתור מריץ (ui.html: api(`/dsr/${id}/done`) ⇒ catch ⇒ failed(err, show)), בלי לעקוף את השרת
    await p.evaluate(async i => {
      const li = document.querySelector(`#ds li[data-sid="${i}"]`);
      try { await api(`/dsr/${i}/done`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ note: '👍👍👍' }) }); }
      catch (err) { failed(err, m => { li.querySelector('[data-e]').textContent = 'לא נסגרה: ' + m; }); }
    }, id);
    const err = row.locator('[data-e]');
    await p.waitForFunction(i => document.querySelector(`#ds li[data-sid="${i}"] [data-e]`)?.textContent, id);
    const t = (await err.textContent()).trim();
    ok(got422 === before + 1, 'השרת לא החזיר 422');
    ok(t === 'לא נסגרה: ההערה: קצר מדי (לפחות 5 תווים)', 'ההודעה: ' + t);
    ok(!/422|String|string_too_short|👍|\[|\{/.test(t), 'דליפה בהודעה: ' + t);
    ok((await api('/dsr')).find(r => r.id === id).status === 'open', 'הבקשה נסגרה למרות 422');
    const m = await p.evaluate(measure390);
    ok(m.pageScroll <= 0 && !m.overflow.length && !m.clipped.length, `גלישה/חיתוך: ${JSON.stringify({ o: m.overflow.slice(0, 3), c: m.clipped.slice(0, 3) })}`);
    await row.evaluate(e => e.scrollIntoView({ block: 'center' }));
    const { fails } = await scan(p); ok(!fails.length, `${scheme}: ניגודיות < AA ` + JSON.stringify(fails.slice(0, 3)));
    if (out) await p.screenshot({ path: `${out}/design-ui-validation-422-390-${scheme}.png` });
    await row.locator('textarea').fill('נשלח ללקוח קובץ הייצוא');
    await btn.click();
    await row.waitFor({ state: 'detached' });
    ok((await api('/dsr')).find(r => r.id === id).status === 'done', 'תיעוד תקין לא סגר');
    await ctx.close();
  }
  ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
  console.log('✓ /ui 422 (785): «לא נסגרה: ההערה: קצר מדי (לפחות 5 תווים)» במקום «שגיאה 422» — בלי אנגלית ובלי הקלט, הבקשה נשארת פתוחה, תיעוד תקין סוגר · 390px בהיר+כהה · AA · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
