// מנהל 608 (מבקר 394 · HHHHH): הסדר פגום (`corrupt: true`, installments=[], progress=null — main.py, מנהל 599).
// לפני: הצעה פגומה ב-/app ⇒ «0 תשלומים · ₪0» עם «✓ אישור ההצעה» פעיל; הסדר מאושר פגום נעלם בשקט מ«הסדרי תשלומים»
// ב-/app וב-/ui. כאן: DEMO=1 ⇒ שתי הצעות אמיתיות, אחת מאושרת ⇒ תשובת /plans מיורטת ומוחלפת בצורת-הפגום המדויקת
// של השרת לשתיהן ⇒ /app: הצעה עם הודעה וכפתור כבוי, הסדר «⚠ נתונים פגומים» ראשון בכרטיס; /ui: אותה שורה.
// דסקטופ + 390px, אפס שגיאות, אין «undefined»/NaN/«0 תשלומים».
// דרישה: npm run build. הרצה: node e2e/app-plans-corrupt.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8241, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-plans-corrupt') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => {
  const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } });
  ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`);
  return r.json();
};
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  const custs = (await api('/customers')).filter(c => c.phone && !c.opted_out && !c.disputed && /^0[57]/.test(c.phone));
  const [A, B] = custs;
  ok(A && B, 'אין שני לקוחות עם נייד בדמו');
  for (const c of [A, B]) await post('/conversation/inbound', { channel: 'sms', sender: c.phone, text: 'אפשר לפרוס את זה לתשלומים?' });
  const prop = await api('/plans');
  const pA = prop.find(x => x.customer_id === A.id), pB = prop.find(x => x.customer_id === B.id);
  ok(pA && pB, 'לא נוצרו הצעות פריסה: ' + JSON.stringify(prop));
  await post(`/plans/${pA.id}/approve`);   // A מאושר, B נשאר הצעה
  const bad = new Set([pA.id, pB.id]);
  const corruptRoute = async route => {
    const r = await route.fetch();
    const rows = (await r.json()).map(x => bad.has(x.id)
      ? { ...x, installments: [], amount_check: [], progress: null, corrupt: true,
          offer_queued: undefined, queued_reason: undefined, queued_since: undefined, queued_days_left: undefined }
      : x);
    ok(rows.find(x => x.id === pA.id).status === 'approved', 'בקרה: A לא מאושר בשרת');
    await route.fulfill({ response: r, json: rows });
  };
  const watch = p => {
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    p.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  };
  const noJunk = async (loc, where) => {
    const t = await loc.textContent();
    ok(!/undefined|NaN|null|0 תשלומים/.test(t), `${where}: טקסט שבור: ${t}`);
  };

  // --- /app ---
  const ctx = await b.newContext();
  await ctx.route(u => new URL(u).pathname.endsWith('/plans'), corruptRoute);
  const p = await ctx.newPage();
  watch(p);
  await p.setViewportSize({ width: 1280, height: 900 });
  await p.goto(`${base}/app/#/dashboard?token=${TOKEN}`);
  const offer = p.locator(`[data-testid="plan-offer"][data-pid="${pB.id}"]`);
  await offer.waitFor();
  ok(await offer.getAttribute('data-corrupt') === '1', 'הצעה פגומה לא מסומנת');
  ok((await offer.getByTestId('plan-offer-corrupt').textContent()).includes('נתוני ההצעה פגומים'), 'אין הסבר בהצעה');
  ok(await offer.getByRole('button', { name: /אישור ההצעה/ }).isDisabled(), 'אישור ההצעה הפגומה פעיל');
  await noJunk(offer, 'הצעה /app');
  const row = p.getByTestId('plans').getByTestId('plan').first();
  await row.waitFor();
  ok(await row.getAttribute('data-corrupt') === '1' && (await row.textContent()).includes(A.name), 'הסדר פגום לא ראשון בכרטיס');
  ok((await row.getByTestId('plan-badge').textContent()).includes('נתונים פגומים'), 'תג «נתונים פגומים» חסר');
  ok((await row.textContent()).includes('פנו לתמיכה'), 'אין הנחיה לפנות לתמיכה');
  await noJunk(row, 'הסדר /app');
  if (out) { await row.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-608-plan-corrupt.png` }); }
  await p.setViewportSize({ width: 390, height: 844 });
  await p.waitForTimeout(200);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '/app: גלילה רוחבית במובייל');
  if (out) { await offer.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-608-plan-corrupt-390.png` }); }

  // --- /ui ---
  const ctx2 = await b.newContext();
  await ctx2.route(u => new URL(u).pathname.endsWith('/plans'), corruptRoute);
  await ctx2.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const q = await ctx2.newPage();
  watch(q);
  await q.setViewportSize({ width: 1280, height: 900 });
  await q.goto(base + '/ui');
  const urow = q.locator(`#pl li[data-pid="${pA.id}"]`);
  await urow.waitFor();
  ok(await urow.getAttribute('data-corrupt') === '1', '/ui: הסדר פגום לא מסומן');
  ok(await q.locator('#pl li[data-pid]').first().getAttribute('data-pid') === String(pA.id), '/ui: פגום לא ראשון');
  ok((await urow.locator('.chip').textContent()).includes('נתונים פגומים'), '/ui: תג חסר');
  await noJunk(urow, 'הסדר /ui');
  ok(await q.locator(`#pl li[data-pid="${pB.id}"]`).count() === 0, '/ui: הצעה (proposed) לא אמורה להופיע בכרטיס ההסדרים');
  await q.setViewportSize({ width: 390, height: 844 });
  await q.waitForTimeout(200);
  ok(await q.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '/ui: גלילה רוחבית במובייל');
  if (out) { await urow.scrollIntoViewIfNeeded(); await q.screenshot({ path: `${out}/ui-608-plan-corrupt-390.png` }); }
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ הסדר פגום: /app — הצעה עם הסבר ואישור כבוי, הסדר «⚠ נתונים פגומים» ראשון; /ui — אותה שורה ראשונה; 390px, אפס שגיאות');
} finally { await b.close(); srv.kill(); }
