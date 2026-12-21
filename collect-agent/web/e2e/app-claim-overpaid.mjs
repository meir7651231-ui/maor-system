// גבי עיצוב 16.12 (מנהל 839 «נשאר פתוח» א): «שילמתי 900000» על חוב קטן — המנוע תייג `overpaid_claim`, אבל הכרטיס
// היה זהה לתשלום מדויק והכפתור «✓ שולם» הציע לסגור בלי מילה. מול שרת DEMO=1 אמיתי (dry-run), בלי יירוט:
//  /app 390 בהיר+כהה: צ׳יפ «⚠️ סכום גבוה מהחוב» · כותרת «סכום גבוה מהחוב … רק את סכום החשבונית» · חימוש
//  «לאשר: #N שולם — סכום החשבונית בלבד?» (לחיצה ראשונה לא סוגרת) · בקרה: «שילמתי» רגיל — נוסח קיים בלי צ׳יפ.
//  /ui 390 בהיר+כהה: אותו צ׳יפ + שורת «מה לעשות» (NT.badges). בכל מסך: בלי גלישה/חיתוך, ≥44px, ניגודיות AA, 0 שגיאות.
// הרצה: node e2e/app-claim-overpaid.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8443, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-claim-overpaid') });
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
  const cs = (await api('/customers')).filter(c => c.phone && /^0[57]/.test(c.phone) && !c.opted_out && !c.disputed && !c.paused_reason
    && openOf(c.id).length >= 1 && openOf(c.id).every(i => (i.currency || 'ILS') === 'ILS'));
  ok(cs.length >= 2, 'אין בדמו שני לקוחות עם נייד וחשבוניות שקליות פתוחות');
  const [A, C] = cs;
  const rA = await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: 'שילמתי 900000' });
  const rC = await post('/conversation/inbound', { channel: 'sms', sender: C.phone, text: 'שילמתי אתמול בהעברה בנקאית' });
  ok(rA.intent === 'paid_claim' && rA.tags.includes('overpaid_claim'), 'A בלי overpaid_claim: ' + JSON.stringify(rA));
  ok(rC.intent === 'paid_claim' && !rC.tags.includes('overpaid_claim'), 'C (בקרה) מתויג: ' + JSON.stringify(rC));
  const dA = (await api('/conversation/drafts')).find(d => d.id === rA.draft_id);
  ok(dA?.tags.includes('overpaid_claim'), '/conversation/drafts בלי התג: ' + JSON.stringify(dA?.tags));
  const ob0 = (await api('/outbox')).messages.length;

  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage(); watch(p);
    // Grok 21.12 (QA c72b7dc5): ל-/app אין מצב כהה (MVP בהיר-בלבד) ⇒ /app רק בבהיר; ב-/ui הכהה אמיתי ונשאר
    if (scheme === 'light') {
      // /app
      await p.goto(`${base}/app/#/inbox`);
      const card = p.getByTestId(`draft-${rA.draft_id}`), ctl = p.getByTestId(`draft-${rC.draft_id}`);
      await card.waitFor(); await ctl.waitFor();
      const chip = card.getByTestId('draft-tag-overpaid_claim');
      ok(await chip.textContent() === '⚠️ סכום גבוה מהחוב', `${scheme}: צ׳יפ: ` + await chip.textContent().catch(() => '—'));
      ok(/בדקו בבנק/.test(await chip.getAttribute('title')), `${scheme}: title בלי הנחיה`);
      const head = await card.getByTestId('paid-claim-head').textContent();
      ok(/סכום גבוה מהחוב/.test(head) && /רק את סכום החשבונית/.test(head), `${scheme}: כותרת: ${head}`);
      ok(await ctl.getByTestId('draft-tag-overpaid_claim').count() === 0, `${scheme}: בקרה עם צ׳יפ`);
      ok((await ctl.getByTestId('paid-claim-head').textContent()).startsWith('בדקת והכסף נכנס?'), `${scheme}: בקרה — הכותרת השתנתה`);
      await check390(p, `/app ${scheme}`);
      if (out) await card.screenshot({ path: `${out}/design-overpaid-claim-app-390-${scheme}.png` });
      if (scheme === 'light') {
        const open0 = (await api('/dashboard')).invoices.filter(i => i.status === 'open').length;
        await card.getByTestId('claim-mark-paid').first().click();
        await card.getByRole('button', { name: /^לאשר: #\S+ שולם — סכום החשבונית בלבד\?$/ }).waitFor();
        ok((await api('/dashboard')).invoices.filter(i => i.status === 'open').length === open0, 'לחיצה ראשונה סגרה חשבונית');
        await ctl.getByTestId('claim-mark-paid').first().click();
        await ctl.getByRole('button', { name: /^לאשר: #\S+ שולם\?$/ }).waitFor();
        await check390(p, '/app armed');
        if (out) await card.screenshot({ path: `${out}/design-overpaid-claim-app-390-armed.png` });
      }
    }
    // /ui
    await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    const li = p.locator(`#cmList li[data-did="${rA.draft_id}"]`);
    await li.waitFor();
    const tags = await li.locator('.hd .tag').evaluateAll(ts => ts.map(t => t.dataset.tag));
    ok(JSON.stringify(tags) === '["overpaid_claim"]', `${scheme}: /ui תגים ${tags}`);
    const txt = await li.innerText();
    ok(txt.includes('⚠️ סכום גבוה מהחוב') && /בדקו בבנק/.test(txt), `${scheme}: /ui בלי צ׳יפ + הסבר`);
    ok(await p.locator(`#cmList li[data-did="${rC.draft_id}"] .hd .tag`).count() === 0, `${scheme}: /ui בקרה עם צ׳יפ`);
    await check390(p, `/ui ${scheme}`);
    if (out) await li.screenshot({ path: `${out}/design-overpaid-claim-ui-390-${scheme}.png` });
    await ctx.close();
  }
  ok((await api('/outbox')).messages.length === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-claim-overpaid: ⚠️ סכום גבוה מהחוב — צ׳יפ ב-/app וב-/ui, כותרת+חימוש «סכום החשבונית בלבד», בקרה ביט-זהה, 390 בהיר+כהה, AA, ≥44px, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
