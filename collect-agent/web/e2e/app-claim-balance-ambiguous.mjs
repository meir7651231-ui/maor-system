// גבי בדיקות 20.12 (Grok; שארית מנהל 934 «ב-/app הצ׳יפ נבדק רק ביחידה»): ❔ balance_ambiguous בדפדפן.
// מול שרת DEMO=1 אמיתי (dry-run), בלי יירוט:
//  «שילמתי היתרה היום 300» (מנהל 935) ⇒ /app 390 בהיר+כהה: צ׳יפ «❔ לא ברור: שולם או נשאר» עם הסבר («בדקו בבנק»,
//  «לא אושר ללקוח»), ולחיצה ראשונה על «✓ שולם» לא סוגרת חשבונית. אותו כרטיס ב-/ui עם אותו צ׳יפ.
//  בקרה: «שילמתי היום, היתרה 300» (מפריד ⇒ חלקי רגיל) ⇒ בלי ❔ (בדמו רק שני לקוחות עם נייד וחוב שקלי).
//  בכל מסך: בלי גלישה/חיתוך, ≥44px, ניגודיות AA, 0 שגיאות קונסולה/רשת, ושום הודעה לא יצאה ללקוח.
// הרצה: node e2e/app-claim-balance-ambiguous.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8444, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
const TAG = 'balance_ambiguous', LABEL = '❔ לא ברור: שולם או נשאר';
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-claim-balance-ambiguous') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
const watch = p => {
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
};
const check390 = async (p, tag) => {
  const m = await p.evaluate(measure390);
  ok(m.pageScroll <= 0 && !m.overflow.length, `${tag}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
  ok(!m.clipped.length, `${tag}: חיתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
  ok(!m.small.length, `${tag}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
  const { fails } = await scan(p);
  ok(!fails.length, `${tag}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
};
try {
  const invs = (await api('/dashboard')).invoices;
  const openOf = cid => invs.filter(i => i.customer_id === cid && i.status === 'open');
  const owed = cid => openOf(cid).reduce((s, i) => s + (i.amount_agorot || 0), 0);
  // «300» חייב להיות פחות מהחוב, אחרת אין עמימות (300 = הכול)
  const cs = (await api('/customers')).filter(c => c.phone && /^0[57]/.test(c.phone) && !c.opted_out && !c.disputed && !c.paused_reason
    && openOf(c.id).length >= 1 && openOf(c.id).every(i => (i.currency || 'ILS') === 'ILS'));
  const A = cs.find(c => owed(c.id) > 30000);
  ok(A, 'אין בדמו לקוח עם נייד וחוב שקלי מעל 300 ₪');
  const C1 = cs.find(c => c !== A);
  ok(C1, `אין בדמו בקרה עם נייד וחוב שקלי (${cs.length})`);
  const rA = await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: 'שילמתי היתרה היום 300' });
  const r1 = await post('/conversation/inbound', { channel: 'sms', sender: C1.phone, text: 'שילמתי היום, היתרה 300' });
  ok(rA.intent === 'paid_claim' && rA.tags.includes(TAG), 'A בלי balance_ambiguous: ' + JSON.stringify(rA));
  for (const [n, r] of [['C1', r1]]) ok(r.intent === 'paid_claim' && !r.tags.includes(TAG), `${n} (בקרה) מתויג: ` + JSON.stringify(r));
  const dA = (await api('/conversation/drafts')).find(d => d.id === rA.draft_id);
  ok(dA?.tags.includes(TAG), '/conversation/drafts בלי התג: ' + JSON.stringify(dA?.tags));
  const ob0 = (await api('/outbox')).messages.length;

  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage(); watch(p);
    // Grok 21.12 (QA c72b7dc5): ל-/app אין מצב כהה (MVP בהיר-בלבד) ⇒ /app רק בבהיר; ב-/ui הכהה אמיתי ונשאר
    if (scheme === 'light') {
      // /app
      await p.goto(`${base}/app/#/inbox`);
      const card = p.getByTestId(`draft-${rA.draft_id}`);
      const ctls = [p.getByTestId(`draft-${r1.draft_id}`)];
      await card.waitFor(); for (const c of ctls) await c.waitFor();
      const chip = card.getByTestId(`draft-tag-${TAG}`);
      ok(await chip.textContent() === LABEL, `${scheme}: צ׳יפ: ` + await chip.textContent().catch(() => '—'));
      const title = await chip.getAttribute('title');
      ok(/בדקו בבנק/.test(title) && /לא אושר ללקוח/.test(title), `${scheme}: title בלי הנחיה: ${title}`);
      for (const c of ctls) ok(await c.getByTestId(`draft-tag-${TAG}`).count() === 0, `${scheme}: בקרה עם ❔`);
      await check390(p, `/app ${scheme}`);
      if (out) await card.screenshot({ path: `${out}/qa-balance-ambiguous-app-390-${scheme}.png` });
      if (scheme === 'light') {
        const open0 = (await api('/dashboard')).invoices.filter(i => i.status === 'open').length;
        await card.getByTestId('claim-mark-paid').first().click();
        await card.getByRole('button', { name: /^לאשר: #\S+ שולם/ }).waitFor();
        ok((await api('/dashboard')).invoices.filter(i => i.status === 'open').length === open0, 'לחיצה ראשונה סגרה חשבונית');
        await check390(p, '/app armed');
        if (out) await card.screenshot({ path: `${out}/qa-balance-ambiguous-app-390-armed.png` });
      }
    }
    // /ui — אותה טבלת צ׳יפים (NT.badges)
    await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    const li = p.locator(`#cmList li[data-did="${rA.draft_id}"]`);
    await li.waitFor();
    const tags = await li.locator('.hd .tag').evaluateAll(ts => ts.map(t => t.dataset.tag));
    ok(tags.includes(TAG), `${scheme}: /ui תגים ${tags}`);
    ok((await li.innerText()).includes(LABEL), `${scheme}: /ui בלי הצ׳יפ`);
    for (const r of [r1]) {
      const t = await p.locator(`#cmList li[data-did="${r.draft_id}"] .hd .tag`).evaluateAll(ts => ts.map(x => x.dataset.tag));
      ok(!t.includes(TAG), `${scheme}: /ui בקרה עם ❔`);
    }
    await check390(p, `/ui ${scheme}`);
    if (out) await li.screenshot({ path: `${out}/qa-balance-ambiguous-ui-390-${scheme}.png` });
    await ctx.close();
  }
  ok((await api('/outbox')).messages.length === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-claim-balance-ambiguous: ❔ «לא ברור: שולם או נשאר» ב-/app וב-/ui, הסבר «בדקו בבנק / לא אושר ללקוח», לחיצה ראשונה לא סוגרת, בקרה «שילמתי היום, היתרה 300» בלי ❔, 390 בהיר+כהה, AA, ≥44px, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
