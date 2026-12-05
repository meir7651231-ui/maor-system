// מנהל 491 (הבא של 490): «שולם» ישירות מכרטיס «טוען/ת ששילם/ה» בתשובות. שרת DEMO=1 אמיתי (dry-run), בלי יירוט, 390px:
//  1) לקוח עם חשבונית פתוחה כותב «שילמתי אתמול בהעברה» ⇒ כרטיס paid_claim עם כפתור «✓ שולם · #N» לכל חשבונית פתוחה שלו.
//  2) לחיצה ראשונה ⇒ «לאשר: #N שולם?» (שום דבר לא נסגר) · שנייה ⇒ השרת: החשבונית closed, אזור «שולם» יורד (אין עוד פתוחות) והמענה ללקוח נשאר,
//     טוסט «סומן כשולם» · אפס יציאות · בלי גלילה רוחבית · 0 שגיאות קונסולה/רשת.
// הרצה: node e2e/app-claim-paid.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8391, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-claim-paid') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  const custs = await api('/customers');
  const invsNow = async () => (await api('/dashboard')).invoices;
  const invs = await invsNow();
  const openOf = cid => invs.filter(i => i.customer_id === cid && i.status === 'open');
  const cust = custs.find(c => c.phone && !c.opted_out && !c.paused_reason && openOf(c.id).length === 1);
  ok(cust, 'אין בדמו לקוח עם טלפון וחשבונית פתוחה אחת');
  const inv = openOf(cust.id)[0];
  const r = await post('/conversation/inbound', { channel: 'sms', sender: cust.phone, text: 'שילמתי אתמול בהעברה בנקאית' });
  ok(r.intent === 'paid_claim' && r.draft_id, 'לא נוצר כרטיס «שילמתי»: ' + JSON.stringify(r));
  const ob0 = (await api('/outbox')).messages.length;

  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage();
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
  await p.goto(`${base}/app/#/inbox`);
  const card = p.getByTestId(`draft-${r.draft_id}`);
  await card.waitFor();
  const btn = card.getByTestId('claim-mark-paid');
  ok(await btn.count() === 1, 'מספר כפתורי «שולם» ≠ 1: ' + await btn.count());
  ok((await btn.textContent()).includes(`#${inv.number}`), 'הכפתור בלי מספר החשבונית: ' + await btn.textContent());
  await btn.click();
  await card.getByRole('button', { name: `לאשר: #${inv.number} שולם?` }).waitFor();
  const st1 = (await invsNow()).find(i => i.invoice_id === inv.invoice_id);
  ok(st1?.status === 'open', 'לחיצה ראשונה סגרה את החשבונית (אמורה רק לחמש)');
  if (out) await p.screenshot({ path: `${out}/app-claim-paid-armed-390.png`, fullPage: true });
  await p.waitForTimeout(450);
  await card.getByRole('button', { name: `לאשר: #${inv.number} שולם?` }).click();
  await p.getByTestId('toast').filter({ hasText: '✓ סומן כשולם' }).waitFor({ timeout: 8000 }).catch(async () => { throw new Error('אין טוסט הצלחה: ' + await p.getByTestId('toast').first().textContent() + ' · ' + errors.join(' | ')); });
  // הכרטיס עצמו נשאר (אפשר עדיין לשלוח ללקוח את המענה / לסגור) — רק אזור «שולם» יורד כשאין עוד פתוחות
  await card.getByTestId('paid-claim-actions').waitFor({ state: 'detached' });
  ok(await card.getByRole('button', { name: 'אשר ושלח' }).isVisible(), 'המענה ללקוח נעלם יחד עם «שולם»');
  const st2 = (await invsNow()).find(i => i.invoice_id === inv.invoice_id);
  ok(!st2 || st2.status !== 'open', 'השרת: החשבונית לא נסגרה: ' + JSON.stringify(st2));
  const audit = await api('/audit');
  ok(JSON.stringify(audit).includes('invoice_marked_paid'), 'אין audit invoice_marked_paid');
  ok((await api('/outbox')).messages.length === ob0, 'משהו יצא ללקוח');
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'גלילה רוחבית ב-390px');
  if (out) await p.screenshot({ path: `${out}/app-claim-paid-done-390.png`, fullPage: true });
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ /app/ «שולם» מכרטיס «שילמתי»: חימוש ⇒ סגירה בשרת ⇒ אזור «שולם» יורד, המענה נשאר · טוסט · אפס יציאות · 390px · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
