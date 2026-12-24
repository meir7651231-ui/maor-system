// מנהל 756: «בדקתי — חדש תזכורות» ישירות על כרטיס בדיקת הזיכוי, בשני הממשקים — מול שרת DEMO=1 + mock של חשבונית
// ירוקה, **בלי יירוט**: זיכוי לא משויך אמיתי במקור ⇒ סנכרון ⇒ הלקוח מושהה (credit_review) + כרטיס 🧾.
//  1) /app/: «✓ טופל» על הכרטיס ⇒ סירוב אמיתי מהשרת (754) מוצג, הכרטיס נשאר (755 בדק את זה רק ביירוט).
//  2) /app/: «בדקתי — חדש תזכורות» (2 לחיצות) ⇒ טוסט «חודשו», הכרטיס יורד, הלקוח לא מושהה בשרת, audit credit_review_resumed.
//  3) /ui: אותו כפתור על לקוח שני ⇒ «התזכורות חודשו — הכרטיס נסגר», הכרטיס יורד, הלקוח לא מושהה.
//  4) ההשהיה הוחלפה בהשהיה אחרת (בעל העסק סימן «נפטר/ה») ⇒ בכרטיס ב-/ui הכפתור מסורב עם הסיבה, ההשהיה נשארת.
//  · 0 שגיאות קונסולה / pageerror (409 הצפוי בשלב 4 מוחרג).
// דרישה: npm run build. הרצה: node e2e/credit-review-resume.mjs
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const PORT = 8371, GI_PORT = 8372, base = `http://127.0.0.1:${PORT}`, gi = `http://127.0.0.1:${GI_PORT}/api/v1`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT); await assertPortFree(GI_PORT);
const mock = spawnServer('python3', ['-m', 'app.gi_mock', '--port', String(GI_PORT), '--seed', 'demo'],
  { cwd: ROOT, stdio: srvStdio('mock-credit-review-resume') });
let srv = null, b = null;
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => {
  const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } });
  ok(r.ok, `${o.method || 'GET'} ${p}: ${r.status} ${await r.clone().text()}`);
  return r.json();
};
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const cards = async () => (await api('/owner/inbox')).filter(m => m.intent === 'credit_review');
const pausedOf = async cid => (await api('/dashboard')).invoices.find(i => i.customer_id === cid)?.paused_reason ?? null;
const errors = [];
try {
  await waitHealthy(gi, mock, { name: 'ה-mock של חשבונית ירוקה', path: '/users/me', anyStatus: true });
  srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
    { cwd: ROOT, env: { ...process.env, DEMO: '1', PORT: String(PORT), OWNER_API_TOKEN: TOKEN,
      GREENINVOICE_ENV: 'mock', GREENINVOICE_MOCK_URL: gi, REAL_DATA_ALLOWED: '' }, stdio: srvStdio('server-credit-review-resume') });
  await waitHealthy(base, srv);
  await post('/sync');

  // שלושה לקוחות שונים עם חשבונית פתוחה ⇒ זיכוי לא משויך לכל אחד במקור ⇒ סנכרון ⇒ שלושה כרטיסים
  const t = await (await fetch(`${gi}/account/token`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id: 'demo-id', secret: 'demo-secret', grant_type: 'client_credentials' }) })).json();
  const docs = (await (await fetch(`${gi}/documents/search`, { method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${t.token}` }, body: JSON.stringify({ pageSize: 100 }) })).json()).items;
  const docIdOf = new Map(docs.map(d => [String(d.number), String(d.id)]));
  const open = (await api('/dashboard')).invoices.filter(i => i.status === 'open' && !i.paused_reason && docIdOf.has(String(i.number)));
  const picked = [];
  for (const i of open) if (!picked.some(p => p.customer_id === i.customer_id)) picked.push(i);
  ok(picked.length >= 3, `צריך 3 לקוחות עם חשבונית פתוחה לא מושהית, יש ${picked.length}`);
  for (const i of picked.slice(0, 3)) {
    const r = await fetch(`${gi}/_mock/documents/${docIdOf.get(String(i.number))}/credit`, { method: 'POST',
      headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ amount: 10, link: false }) });
    ok(r.status === 200, `/_mock credit: ${r.status} ${await r.text()}`);
  }
  await post('/sync');
  const all = await cards();
  const [A, B, C] = picked.slice(0, 3).map(i => all.find(m => m.customer_id === i.customer_id));
  ok(A && B && C, `ציפינו ל-3 כרטיסי בדיקת זיכוי, יש ${all.length}`);
  for (const m of [A, B, C]) ok(await pausedOf(m.customer_id) === 'credit_review', `לקוח ${m.customer_id} לא מושהה לבדיקת זיכוי`);

  b = await launchChromium(chromium);
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(tk => { try { sessionStorage.setItem('gabi_owner_token', tk); } catch { /* */ } }, TOKEN);
  const page = async url => {
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error' && !/fonts\.g|409/.test(m.text())) errors.push(`console: ${m.text()}`); });
    await p.goto(url);
    return p;
  };

  // ── /app/ · לקוח A ──
  const a = await page(`${base}/app/#/dashboard?token=${TOKEN}`);
  const aCard = a.locator(`[data-testid="notice"][data-intent="credit_review"]`).filter({ has: a.getByTestId('notice-credit-resume') }).first();
  await aCard.waitFor();
  ok(await a.getByTestId('notice-credit-resume').count() === 3, '/app: ציפינו לכפתור חידוש על שלושת הכרטיסים');
  const box = await aCard.getByTestId('notice-credit-resume').boundingBox();
  ok(box && box.height >= 40, `/app: יעד המגע של «בדקתי — חדש תזכורות» קטן מ-40px (${box?.height})`);
  ok(await a.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), '/app: גלילה רוחבית ב-390px');
  // 1) «טופל» לבדו ⇒ סירוב אמיתי מהשרת
  await aCard.getByTestId('notice-done').click(); await aCard.getByTestId('notice-done').click();
  const toast = a.getByTestId('toast');
  await toast.filter({ hasText: 'לא בוצע' }).waitFor();
  ok((await toast.textContent()).includes('עדיין עצורות'), '/app: סיבת הסירוב האמיתית לא מוצגת');
  ok((await cards()).length === 3, '/app: «טופל» הוריד כרטיס למרות הסירוב');
  // 2) «בדקתי — חדש תזכורות»
  const before = (await cards()).map(m => m.id);
  await aCard.getByTestId('notice-credit-resume').click(); await aCard.getByTestId('notice-credit-resume').click();
  await toast.filter({ hasText: 'התזכורות חודשו' }).waitFor();
  await a.waitForFunction(() => document.querySelectorAll('[data-testid="notice-credit-resume"]').length === 2);
  const left = await cards();
  ok(left.length === 2, `/app: ציפינו ל-2 כרטיסים אחרי חידוש, יש ${left.length}`);
  const gone = all.find(m => before.includes(m.id) && !left.some(x => x.id === m.id));
  ok(await pausedOf(gone.customer_id) === null, '/app: הלקוח נשאר מושהה אחרי חידוש מהכרטיס');
  const audit = await api('/audit');
  ok(JSON.stringify(audit).includes('credit_review_resumed'), 'אין audit credit_review_resumed');
  await a.close();

  // ── /ui · לקוח שני ──
  const u = await page(`${base}/ui`);
  const [X, Y] = left;
  const uCard = id => u.locator(`[data-testid="ui-notice"][data-nid="${id}"]`);
  await uCard(X.id).waitFor();
  // 4) ההשהיה של Y הוחלפה בהשהיית-בעלים ⇒ הכפתור מסורב, ההשהיה נשארת
  await post(`/customers/${Y.customer_id}/hold`, { reason: 'deceased' });
  const yHold = await pausedOf(Y.customer_id);
  ok(yHold && yHold !== 'credit_review', `ההשהיה של Y לא הוחלפה (${yHold})`);
  await uCard(Y.id).getByTestId('ui-notice-credit-resume').click(); await uCard(Y.id).getByTestId('ui-notice-credit-resume').click();
  await u.locator('#niErr').filter({ hasText: 'לא בוצע' }).waitFor();
  ok((await u.locator('#niErr').textContent()).includes('מצב הלקוח השתנה'), '/ui: סיבת הסירוב לא מוצגת: ' + await u.locator('#niErr').textContent());
  ok(await pausedOf(Y.customer_id) === yHold, '/ui: השהיה אחרת שוחררה מכרטיס הזיכוי');
  ok(await uCard(Y.id).count() === 1, '/ui: הכרטיס נעלם אחרי סירוב');
  // 3) חידוש אמיתי על X
  await uCard(X.id).getByTestId('ui-notice-credit-resume').click(); await uCard(X.id).getByTestId('ui-notice-credit-resume').click();
  await u.locator('#niDone').filter({ hasText: 'התזכורות חודשו' }).waitFor();
  // מנהל 986: ההודעה נכתבת ב-/ui **לפני** `await loadNotices()` שמוריד את הכרטיס ⇒ ממתינים לירידה, לא סופרים מיד (מרוץ ב-CI)
  await uCard(X.id).waitFor({ state: 'detached', timeout: 10000 }).catch(() => {});
  ok(await uCard(X.id).count() === 0, '/ui: הכרטיס לא ירד אחרי חידוש');
  ok(await pausedOf(X.customer_id) === null, '/ui: הלקוח נשאר מושהה אחרי חידוש מהכרטיס');
  ok((await cards()).length === 1, '/ui: מספר הכרטיסים בשרת שגוי');
  // 5) מנהל 757: אחרי טעינה מחדש, הכרטיס של Y (השהיה אחרת) נשאר — בלי «בדקתי — חדש תזכורות», עם «טופל»
  await u.reload();
  await uCard(Y.id).waitFor();
  ok(await uCard(Y.id).getByTestId('ui-notice-credit-resume').count() === 0, '/ui: הכפתור מוצג על לקוח שכבר לא מושהה credit_review');
  ok(await uCard(Y.id).getByTestId('ui-notice-done').count() === 1, '/ui: «טופל» נעלם מהכרטיס');
} finally { await b?.close(); srv?.kill(); mock.kill(); }
ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
console.log('✓ כרטיס בדיקת זיכוי: «טופל» לבדו מסורב (אמיתי) · «בדקתי — חדש תזכורות» ב-/app ו-/ui מחדש ומוריד את הכרטיס · השהיה אחרת לא משוחררת');
