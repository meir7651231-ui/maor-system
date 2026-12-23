// גבי עיצוב 23.12 (מבקר 760 בצד הבעלים, אחרי b188b54a): הבטחה על חלק מהחוב. שרת DEMO=1 + DEMO_CLOCK=1 אמיתי, בלי יירוט:
//  1) תזכורת יוצאת; הלקוח/ה כותב/ת «אשלם 500 ביום חמישי» (חלק מהחוב) ⇒ כרטיס הטיוטה מתויג `partial_promise`.
//     /app (390 בהיר): צ׳יפ «🧩 הבטחה על חלק מהחוב» בכרטיס; /ui (390 בהיר+כהה): אותו צ׳יפ + שורת «מה לעשות».
//  2) השעון זז 8 ימים בלי תשלום ⇒ הבטחה שפגה. `/reminders` (summary+list) מחזיר promise_amount_text=«500 ₪»;
//     הצ׳יפ 💔 בתור ב-/app וב-/ui: «הבטיח/ה לשלם 500 ₪ עד 12.11 — עבר בלי שהסכום שולם במלואו»; הערת התצוגה כוללת את הסכום.
//  אפס יציאות לאורך כל המסע, AA, ≥44px, בלי גלישה, 0 שגיאות.
// דרישה: npm run build. הרצה: node e2e/app-promise-partial.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8460, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', DEMO_CLOCK: '1', DEMO_TRIAL_START: '2026-11-15', OWNER_API_TOKEN: TOKEN },
    stdio: srvStdio('server-app-promise-partial') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const outN = async () => (await api('/outbox')).messages.length;
const CHIP = '💔 הבטיח/ה לשלם 500\u00a0₪ עד 12.11 — עבר בלי שהסכום שולם במלואו';
const BADGE = '🧩 הבטחה על חלק מהחוב';

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
const watch = (p, tag) => {
  p.on('pageerror', e => errors.push(`${tag} pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`${tag} console: ${m.text()}`); });
  p.on('response', x => { if (x.status() >= 400) errors.push(`${tag} ${x.status()} ${x.url()}`); });
};
const check = async (p, tag) => {
  const m = await p.evaluate(measure390);
  ok(m.pageScroll <= 0 && !m.overflow.length, `${tag}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
  ok(!m.clipped.length, `${tag}: חיתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
  ok(!m.small.length, `${tag}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
  const { fails } = await scan(p);
  ok(!fails.length, `${tag}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
};
const page = async scheme => {
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage(); watch(p, scheme); return [ctx, p];
};
try {
  const A = (await api('/customers')).find(c => c.phone && !c.opted_out && !c.disputed && !c.paused_reason && /^05/.test(c.phone));
  ok(A, 'אין לקוח עם נייד בדמו');
  const pend = (await api('/reminders?status=pending_approval&view=list')).find(x => x.customer_name === A.name && !x.block_reason);
  ok(pend, 'אין ללקוח/ה תזכורת ממתינה');
  await post(`/reminders/${pend.id}/approve`);
  await api('/dispatch', { method: 'POST' });
  const r = await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: 'אשלם 500 ביום חמישי' });
  ok(r.intent === 'promise' && r.tags.includes('partial_promise') && r.promised_agorot === 50000, 'הבטחה חלקית לא נרשמה: ' + JSON.stringify(r));
  const ob0 = await outN();

  // ── 1: כרטיס הטיוטה
  for (const scheme of ['light', 'dark']) {
    const [ctx, p] = await page(scheme);
    if (scheme === 'light') {
      await p.goto(`${base}/app/#/inbox`);
      const card = p.getByTestId(`draft-${r.draft_id}`);
      await card.waitFor();
      const chip = card.getByTestId('draft-tag-partial_promise');
      ok(await chip.textContent() === BADGE, 'צ׳יפ בכרטיס: ' + await chip.textContent().catch(() => '—'));
      ok(/500/.test(await card.innerText()), 'הסכום לא בכרטיס');
      await card.scrollIntoViewIfNeeded();
      await check(p, '/app כרטיס');
      if (out) await card.screenshot({ path: `${out}/design-promise-partial-card-app-390-light.png` });
    }
    await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    const li = p.locator(`#cmList li[data-did="${r.draft_id}"]`);
    await li.waitFor();
    const txt = await li.innerText();
    ok(txt.includes(BADGE) && txt.includes('בררו מתי תשולם'), `/ui ${scheme}: צ׳יפ+הסבר «${txt}»`);
    await li.scrollIntoViewIfNeeded();
    await check(p, `/ui כרטיס ${scheme}`);
    if (out) await li.screenshot({ path: `${out}/design-promise-partial-card-ui-390-${scheme}.png` });
    await ctx.close();
  }

  // ── 2: ההבטחה פגה בלי תשלום
  const adv = await post('/demo/advance?days=8');
  ok(adv.today === '2026-11-16', 'הזזת השעון: ' + JSON.stringify(adv));
  await api('/plan', { method: 'POST' });
  const rows = {};
  for (const view of ['summary', 'list']) rows[view] = (await api(`/reminders?status=pending_approval&view=${view}`)).filter(x => x.promise_lapsed);
  for (const v of ['summary', 'list']) ok(rows[v].length === 1 && rows[v][0].promise_amount_text === '500 ₪' && rows[v][0].promise_said === '2026-11-12', `${v}: ${JSON.stringify(rows[v])}`);
  const rid = rows.summary[0].id;
  {
    const [ctx, p] = await page('light');
    await p.goto(`${base}/app/#/dashboard`);
    await p.getByTestId('queue-find').waitFor();
    await p.getByTestId('queue-find').fill(A.name);
    const chip = p.getByTestId('queue-promise-lapsed');
    await chip.first().waitFor();
    ok((await chip.textContent()).includes(CHIP), '/app צ׳יפ 💔: ' + await chip.textContent());
    const row = p.locator('li', { has: chip });
    await check(p, '/app תור');
    if (out) await row.screenshot({ path: `${out}/design-promise-partial-lapsed-app-390-light.png` });
    await row.getByRole('button', { name: 'תצוגה ואישור' }).click();
    const note = p.getByTestId('mp-promise-lapsed');
    await note.waitFor();
    ok((await note.textContent()).includes('הבטיח/ה לשלם 500\u00a0₪ עד 12.11') && !(await note.textContent()).includes('בלי תשלום'), '/app הערה: ' + await note.textContent());
    await ctx.close();
  }
  for (const scheme of ['light', 'dark']) {
    const [ctx, p] = await page(scheme);
    await p.goto(`${base}/ui`);
    const item = p.locator(`#list .item[data-id="${rid}"]`);
    await item.waitFor();
    ok((await item.locator('.lapsed').textContent()).includes(CHIP), `/ui ${scheme}: ` + await item.locator('.lapsed').textContent());
    await item.scrollIntoViewIfNeeded();
    await check(p, `/ui תור ${scheme}`);
    if (out) await item.screenshot({ path: `${out}/design-promise-partial-lapsed-ui-390-${scheme}.png` });
    await item.click();
    await p.locator('#lapsedNote').waitFor();
    ok((await p.locator('#lapsedNote').textContent()).includes('הבטיח/ה לשלם 500\u00a0₪'), `/ui ${scheme} הערה`);
    await ctx.close();
  }
  ok(await outN() === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-promise-partial: מבקר 760 (עיצוב) — 🧩 בכרטיס הטיוטה (/app + /ui), ואחרי הפקיעה 💔 «הבטיח/ה לשלם 500 ₪ … בלי שהסכום שולם במלואו» בתור ובהערה ב-/app וב-/ui; 390 בהיר (+/ui כהה), AA, ≥44px, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
