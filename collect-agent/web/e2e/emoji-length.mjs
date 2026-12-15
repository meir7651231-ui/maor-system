// גבי עיצוב 15.12 (הכרעת Grok, המשך 785): אורך טקסט בממשק = code points, כמו השרת. היה: תיעוד «👍👍👍» במרשם הבקשות
// נספר 6 בדפדפן (≥5) ⇒ «סגירת הבקשה» נפתחה ⇒ השרת ספר 3 ⇒ 422. כאן, מול שרת DEMO=1 אמיתי בלי יירוט, ב-/ui וב-/app/:
//  • «👍👍👍» (3) ⇒ הכפתור כבוי, אין בקשה לשרת · «👍👍👍👍» (4) ⇒ כבוי · «👍👍👍👍👍» (5) ⇒ נפתח ⇒ השרת סוגר (200), התיעוד נשמר כמו שהוקלד.
//  • הדבקת 501 אימוג׳י ⇒ התיבה נחתכת ל-500 code points (היה maxlength=500 ב-UTF-16 ⇒ 250 אימוג׳י בלבד).
//  • 390px, 0 שגיאות, אפס 422. הרצה: node e2e/emoji-length.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8441, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-emoji-length') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: H }); ok(r.ok, `${p}: ${r.status}`); return r.json(); };
const E = n => '👍'.repeat(n);
const cps = s => [...s].length;
await waitHealthy(base, srv);
const errors = [];
let posts = 0;
const b = await launchChromium(chromium);
try {
  const [A] = (await api('/customers')).filter(c => c.name);
  const openDsr = async () => (await api(`/customers/${A.id}/dsr`, { method: 'POST', body: JSON.stringify({ kind: 'access', note: 'ביקש בטלפון' }) })).id;
  const surfaces = [
    { name: '/ui', url: '/ui', row: id => `#ds li[data-sid="${id}"]`, note: 'textarea', btn: 'button[data-a="done"]' },
    { name: '/app/', url: '/app/#/inbox', row: () => '[data-testid="dsr-row"]', note: '[data-testid="dsr-note"]', btn: '[data-testid="dsr-close"]' },
  ];
  for (const s of surfaces) {
    const id = await openDsr();
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`${s.name} pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`${s.name} console: ${m.text()}`); });
    p.on('response', r => { if (r.status() >= 400) errors.push(`${s.name} ${r.status()} ${r.url()}`); });
    p.on('request', r => { if (r.method() === 'POST' && /\/dsr\/\d+\/done$/.test(r.url())) posts++; });
    await p.goto(base + s.url);
    const row = p.locator(s.row(id)).last();
    await row.waitFor();
    const note = row.locator(s.note), btn = row.locator(s.btn);
    for (const n of [3, 4]) {
      await note.fill(E(n));
      ok(await btn.isDisabled(), `${s.name}: ${n} אימוג׳י (= ${n} תווים בשרת) — הכפתור נפתח`);
    }
    // 501 אימוג׳י ⇒ נחתך ל-500 code points (לא 250 כמו maxlength של UTF-16)
    await note.fill(E(501));
    const v = await note.inputValue();
    ok(cps(v) === 500 && v === E(500), `${s.name}: אחרי הדבקה ${cps(v)} תווים`);
    await note.fill(E(5));
    ok(!(await btn.isDisabled()), `${s.name}: 5 אימוג׳י — הכפתור כבוי`);
    if (out) await p.screenshot({ path: `${out}/design-emoji-length-${s.name === '/ui' ? 'ui' : 'app'}-390.png` });
    const before = posts;
    const resp = p.waitForResponse(r => /\/dsr\/\d+\/done$/.test(r.url()));
    await btn.click();
    ok((await resp).status() === 200, `${s.name}: השרת לא קיבל 5 אימוג׳י`);
    ok(posts === before + 1, `${s.name}: מספר בקשות ${posts - before}`);
    const srvRow = (await api('/dsr')).find(r => r.id === id);
    ok(srvRow.status === 'done' && srvRow.note === E(5), `${s.name}: השרת ${JSON.stringify(srvRow)}`);
    ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${s.name}: גלילה רוחבית`);
    await ctx.close();
  }
  ok(posts === 2, `בקשות סגירה: ${posts} (צפוי 2 — אף אחת על 3/4 אימוג׳י)`);
  ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
  console.log('✓ אורך = code points כמו בשרת: /ui + /app/ — 3/4 אימוג׳י ⇒ כבוי בלי בקשה, 5 ⇒ נסגר בשרת (200), 501 ⇒ נחתך ל-500 · 390px · 0 שגיאות · 0 ×422');
} finally { await b.close(); srv.kill(); }
