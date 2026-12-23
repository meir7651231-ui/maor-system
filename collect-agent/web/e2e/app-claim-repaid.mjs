// גבי עיצוב 23.12 (מנהל 860 → עיצוב): «שילמתי חצי בביט וחצי בצ'ק, חזר אבל שילמתי שוב» — המנוע תייג `paid_part_repaid`,
// אבל הכרטיס היה זהה לתשלום רגיל, ו«✓ שולם» לא אמר שיש שתי תנועות לבדוק. מול שרת DEMO=1 אמיתי (dry-run), בלי יירוט:
//  /app 390 בהיר: צ׳יפ «🔁 חלק חזר ושולם מחדש» · כותרת «…שגם התשלום החוזר נכנס» · חימוש «לאשר: #N שולם — כולל התשלום
//  החוזר?» (לחיצה ראשונה לא סוגרת) · בקרה «שילמתי» רגיל — נוסח קיים בלי צ׳יפ.
//  /ui 390 בהיר+כהה: אותו צ׳יפ + שורת «מה לעשות» (NT.badges). בכל מסך: בלי גלישה/חיתוך, ≥44px, AA, אפס יציאות, 0 שגיאות.
// הרצה: node e2e/app-claim-repaid.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8459, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-claim-repaid') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const LABEL = '🔁 חלק חזר ושולם מחדש';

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
  const textA = "שילמתי חצי בביט וחצי בצ'ק, חזר אבל שילמתי שוב";   // 857 — חלוקת שברים (חוב הדמו לא מתחלק לשקלים שלמים)
  const rA = await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: textA });
  const rC = await post('/conversation/inbound', { channel: 'sms', sender: C.phone, text: 'שילמתי אתמול בהעברה בנקאית' });
  ok(rA.intent === 'paid_claim' && rA.tags.includes('paid_part_repaid'), 'A בלי paid_part_repaid: ' + JSON.stringify(rA));
  ok(rC.intent === 'paid_claim' && !rC.tags.includes('paid_part_repaid'), 'C (בקרה) מתויג: ' + JSON.stringify(rC));
  const ob0 = (await api('/outbox')).messages.length;

  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage(); watch(p);
    if (scheme === 'light') {   // /app בהיר בלבד (Grok 21.12)
      await p.goto(`${base}/app/#/inbox`);
      const card = p.getByTestId(`draft-${rA.draft_id}`), ctl = p.getByTestId(`draft-${rC.draft_id}`);
      await card.waitFor(); await ctl.waitFor();
      const chip = card.getByTestId('draft-tag-paid_part_repaid');
      ok(await chip.textContent() === LABEL, 'צ׳יפ: ' + await chip.textContent().catch(() => '—'));
      ok(/התשלום החוזר באמת נכנס/.test(await chip.getAttribute('title')), 'title בלי הנחיה');
      const head = await card.getByTestId('paid-claim-head').textContent();
      ok(/חלק מהתשלום חזר ושולם מחדש/.test(head) && /גם התשלום החוזר נכנס/.test(head), `כותרת: ${head}`);
      ok(await ctl.getByTestId('draft-tag-paid_part_repaid').count() === 0, 'בקרה עם צ׳יפ');
      ok((await ctl.getByTestId('paid-claim-head').textContent()).startsWith('בדקת והכסף נכנס?'), 'בקרה — הכותרת השתנתה');
      await check390(p, '/app light');
      if (out) await card.screenshot({ path: `${out}/design-repaid-claim-app-390-light.png` });
      const open0 = (await api('/dashboard')).invoices.filter(i => i.status === 'open').length;
      await card.getByTestId('claim-mark-paid').first().click();
      await card.getByRole('button', { name: /^לאשר: #\S+ שולם — כולל התשלום החוזר\?$/ }).waitFor();
      ok((await api('/dashboard')).invoices.filter(i => i.status === 'open').length === open0, 'לחיצה ראשונה סגרה חשבונית');
      await check390(p, '/app armed');
      if (out) await card.screenshot({ path: `${out}/design-repaid-claim-app-390-armed.png` });
    }
    await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    const li = p.locator(`#cmList li[data-did="${rA.draft_id}"]`);
    await li.waitFor();
    const tags = await li.locator('.hd .tag').evaluateAll(ts => ts.map(t => t.dataset.tag));
    ok(tags.includes('paid_part_repaid'), `${scheme}: /ui תגים ${tags}`);
    const txt = await li.innerText();
    ok(txt.includes(LABEL) && /התשלום החוזר באמת נכנס/.test(txt), `${scheme}: /ui בלי צ׳יפ + הסבר`);
    ok(await p.locator(`#cmList li[data-did="${rC.draft_id}"] .hd .tag[data-tag="paid_part_repaid"]`).count() === 0, `${scheme}: /ui בקרה עם צ׳יפ`);
    await li.scrollIntoViewIfNeeded();
    await check390(p, `/ui ${scheme}`);
    if (out) await li.screenshot({ path: `${out}/design-repaid-claim-ui-390-${scheme}.png` });
    await ctx.close();
  }
  ok((await api('/outbox')).messages.length === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-claim-repaid: 🔁 חלק חזר ושולם מחדש — צ׳יפ ב-/app וב-/ui, כותרת+חימוש «כולל התשלום החוזר», בקרה ביט-זהה, 390 בהיר (+/ui כהה), AA, ≥44px, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
