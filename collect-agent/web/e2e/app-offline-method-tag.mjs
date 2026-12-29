// גבי עיצוב 23.12 (מנהל 948 · מבקר 769): «אפשר לשלם במזומן?» / «can I pay by check?» — המנוע תייג
// `offline_method_question`, אבל ה-allowlist של הכרטיס השמיט אותו ⇒ הכרטיס נראה כמו «שאל/ה איך משלמים» רגיל, עם טיוטת
// קישור מוכנה לאישור, והשאלה (רק בעל העסק יודע אם מקבלים מזומן/צ׳ק) הסתתרה בשורת הסיכום. מול שרת DEMO=1 אמיתי, בלי יירוט:
//  /app 390 בהיר: צ׳יפ «💵 שאל/ה על מזומן, צ׳ק או העברה» עם הנחיה · בקרה «איך משלמים?» — בלי צ׳יפ.
//  /ui 390 בהיר+כהה + דסקטופ: אותו צ׳יפ + שורת «מה לעשות» (NT.badges). בלי גלישה/חיתוך, ≥44px, AA, אפס יציאות, 0 שגיאות.
// הרצה: node e2e/app-offline-method-tag.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8458, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-offline-method-tag') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const LABEL = '💵 שאל/ה על מזומן, צ׳ק או העברה', HOW = 'לא עונה על השאלה';

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
const watch = p => {
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
};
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
try {
  const cs = (await api('/customers')).filter(c => c.phone && /^0[57]/.test(c.phone) && !c.opted_out && !c.disputed && !c.paused_reason);
  ok(cs.length >= 2, 'אין בדמו שני לקוחות עם נייד');
  const [A, C] = cs;
  const rA = await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: 'אפשר לשלם במזומן?' });
  const rC = await post('/conversation/inbound', { channel: 'sms', sender: C.phone, text: 'איך משלמים?' });
  ok(rA.intent === 'how_to_pay' && rA.tags.includes('offline_method_question') && rA.draft_id, 'A בלי התג: ' + JSON.stringify(rA));
  ok(rC.intent === 'how_to_pay' && !rC.tags.includes('offline_method_question') && rC.draft_id, 'C (בקרה) מתויג: ' + JSON.stringify(rC));
  const dA = (await api('/conversation/drafts')).find(d => d.id === rA.draft_id);
  ok(dA?.tags.includes('offline_method_question'), '/conversation/drafts בלי התג: ' + JSON.stringify(dA?.tags));
  const ob0 = (await api('/outbox')).messages.length;
  let n = 0;
  for (const [vp, scheme] of [[{ width: 390, height: 844 }, 'light'], [{ width: 390, height: 844 }, 'dark'], [{ width: 1366, height: 900 }, 'light']]) {
    const mobile = vp.width === 390, tag = `${mobile ? '390' : 'desktop'}-${scheme}`;
    const ctx = await b.newContext({ viewport: vp, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage(); watch(p);
    try {
      // /app — בהיר בלבד (Grok 21.12)
      if (scheme === 'light') {
        n++;
        await p.goto(`${base}/app/#/inbox`);
        const card = p.getByTestId(`draft-${rA.draft_id}`), ctl = p.getByTestId(`draft-${rC.draft_id}`);
        await card.waitFor(); await ctl.waitFor();
        const chip = card.getByTestId('draft-tag-offline_method_question');
        ok(await chip.textContent() === LABEL, `${tag}: צ׳יפ: ` + await chip.textContent().catch(() => '—'));
        ok((await chip.getAttribute('title')).includes(HOW), `${tag}: title בלי הנחיה`);
        ok(/מזומן/.test(await card.innerText()), `${tag}: הכרטיס לא נוקב באמצעי`);
        ok(await ctl.getByTestId('draft-tag-offline_method_question').count() === 0, `${tag}: בקרה עם צ׳יפ`);
        await card.scrollIntoViewIfNeeded();
        await check(p, `/app ${tag}`, mobile);
        if (out) await card.screenshot({ path: `${out}/design-offline-method-app-${tag}.png` });
      }
      // /ui
      n++;
      await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
      const li = p.locator(`#cmList li[data-did="${rA.draft_id}"]`);
      await li.waitFor();
      const tags = await li.locator('.hd .tag').evaluateAll(ts => ts.map(t => t.dataset.tag));
      ok(JSON.stringify(tags) === '["offline_method_question"]', `${tag}: /ui תגים ${tags}`);
      const txt = await li.innerText();
      ok(txt.includes(LABEL) && txt.includes(HOW), `${tag}: /ui בלי צ׳יפ + הסבר`);
      ok(await p.locator(`#cmList li[data-did="${rC.draft_id}"] .hd .tag`).count() === 0, `${tag}: /ui בקרה עם צ׳יפ`);
      await li.scrollIntoViewIfNeeded();
      await check(p, `/ui ${tag}`, mobile);
      if (out) await li.screenshot({ path: `${out}/design-offline-method-ui-${tag}.png` });
    } finally { await ctx.close(); }
  }
  ok((await api('/outbox')).messages.length === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log(`✓ app-offline-method-tag: 948 — «אפשר לשלם במזומן?» ⇒ צ׳יפ «${LABEL}» + הנחיה ב-/app וב-/ui; בקרה «איך משלמים?» בלי צ׳יפ; ${n} תצורות (/app 390+דסקטופ בהיר · /ui 390 בהיר+כהה, דסקטופ), AA, ≥44px, אפס יציאות, 0 שגיאות`);
} finally { await b.close(); srv.kill(); }
