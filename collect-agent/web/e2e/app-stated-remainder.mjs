// גבי עיצוב 25.12 · שארית 905 (ג): היתרה שהלקוח/ה נקב/ה הייתה רק בסוגריים בסיכום. מול שרת DEMO=1 אמיתי, בלי יירוט:
//  A «שילמתי, לא הכל — חסר 300» ⇒ צ׳יפ «🧾 לדבריו/ה נשארו 300 ₪» (הסכום מהשרת, `stated_remainder_text`);
//  בקרה B «שילמתי 900» (חלקי רגיל) ⇒ בלי הצ׳יפ; בקרה C «שילמתי, חסר עוד 999999» (מעל החוב, 911) ⇒ בלי.
//  (2) הכרעת Grok 25.12: «✓ שולם» בכרטיס A — אזהרה עם הסכום + תיבת «בדקתי» שבלעדיה הכפתור נעול; אחריה חימוש «לסגור את
//      כל #… למרות היתרה» ⇒ סגירה אמיתית בשרת. בכרטיס B (חלקי רגיל) — הקופסה הרגילה, בלי תיבה.
//  /app (390 בהיר) + /ui (390 בהיר+כהה): צ׳יפ + אותו סכום כמו בסיכום, AA, ≥44px, בלי גלישה, אפס יציאות, 0 שגיאות.
//  הרצה: node e2e/app-stated-remainder.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8465, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-stated-remainder') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const outN = async () => (await api('/outbox')).messages.length;
const TAG = 'stated_remainder';
const CASES = [
  { key: 'A', text: 'שילמתי, לא הכל — חסר 300', want: true },
  { key: 'B', text: 'שילמתי 900', want: false },
  { key: 'C', text: 'שילמתי, חסר עוד 999999', want: false },
];

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
const check = async (p, tag) => {
  const m = await p.evaluate(measure390);
  ok(m.pageScroll <= 0 && !m.overflow.length, `${tag}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
  ok(!m.clipped.length, `${tag}: חיתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
  ok(!m.small.length, `${tag}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
  const { fails } = await scan(p);
  ok(!fails.length, `${tag}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
};
try {
  const mob = c => /^05/.test(c.phone || '');
  const custs = (await api('/customers')).filter(c => (mob(c) || c.email) && !c.opted_out && !c.disputed && !c.paused_reason)
    .sort((x, y) => mob(y) - mob(x));
  ok(custs.length >= CASES.length, 'אין בדמו ארבעה לקוחות פנויים');
  for (const [i, k] of CASES.entries()) {
    k.c = custs[i];
    k.r = await post('/conversation/inbound', mob(k.c) ? { channel: 'sms', sender: k.c.phone, text: k.text }
      : { channel: 'email', sender: k.c.email, text: k.text });
    ok(k.r.intent === 'paid_claim', `${k.key}: כוונה ${k.r.intent}`);
  }
  const ob0 = await outN();
  const drafts = await api('/conversation/drafts');
  for (const k of CASES) {
    k.d = drafts.find(x => x.id === k.r.draft_id);
    ok(k.d && k.d.tags.includes(TAG) === k.want, `${k.key}: תגים ${JSON.stringify(k.d?.tags)}`);
    if (k.want) {
      ok(k.d.stated_remainder_text && k.d.owner_summary.includes(`נשארו ${k.d.stated_remainder_text}`), `${k.key}: ${JSON.stringify(k.d)}`);
      k.label = `🧾 לדבריו/ה נשארו ${k.d.stated_remainder_text.replace(/ /g, '\u00a0')}`;
    } else ok(!k.d.stated_remainder_text, `${k.key}: סכום בלי תג`);
  }
  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`${scheme} pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`${scheme} console: ${m.text()}`); });
    p.on('response', x => { if (x.status() >= 400) errors.push(`${scheme} ${x.status()} ${x.url()}`); });
    if (scheme === 'light') {
      await p.goto(`${base}/app/#/inbox`);
      for (const k of CASES) {
        const card = p.getByTestId(`draft-${k.r.draft_id}`);
        await card.waitFor();
        const chip = card.getByTestId(`draft-tag-${TAG}`);
        ok(await chip.count() === (k.want ? 1 : 0), `/app ${k.key}: צ׳יפ ×${await chip.count()}`);
        if (k.want) {
          ok((await chip.textContent()) === k.label, `/app ${k.key}: «${await chip.textContent()}»`);
          const box = await chip.boundingBox();
          ok(box.height < 30, `/app ${k.key}: הצ׳יפ נשבר לשתי שורות (${box.height})`);
        }
        // (2) הכרעת Grok 25.12: «שולם» בכרטיס עם יתרה מוצהרת ⇒ אזהרה עם הסכום + אישור מפורש לפני שהכפתורים נפתחים
        const box = card.getByTestId('paid-claim-actions');
        if (await box.count()) {
          const btn = box.getByTestId('claim-mark-paid').first();
          ok((await box.getAttribute('data-remainder') === '1') === k.want, `/app ${k.key}: data-remainder`);
          ok(await box.getByTestId('paid-claim-confirm').count() === (k.want ? 1 : 0), `/app ${k.key}: תיבת אישור`);
          if (k.want) {
            const head = await box.getByTestId('paid-claim-head').innerText();
            ok(head.includes(`נשארו ${k.d.stated_remainder_text.replace(/ /g, '\u00a0')} לתשלום`) && /סוגר את כל החשבונית/.test(head), `/app ${k.key}: «${head}»`);
            ok(await btn.isDisabled(), `/app ${k.key}: «שולם» פתוח בלי אישור`);
          } else ok(await btn.isEnabled(), `/app ${k.key}: «שולם» נעול בכרטיס רגיל`);
        }
        await card.scrollIntoViewIfNeeded();
        await check(p, `/app ${k.key}`);
        if (out && k.want) await card.screenshot({ path: `${out}/design-stated-remainder-${k.key}-app-390-light.png` });
      }
      // (2) המשך: «בדקתי» ⇒ הכפתור נפתח ⇒ חימוש «לסגור את כל #… למרות היתרה» ⇒ לחיצה שנייה סוגרת באמת (שרת)
      { const k = CASES[0], card = p.getByTestId(`draft-${k.r.draft_id}`), box = card.getByTestId('paid-claim-actions');
        await box.getByTestId('paid-claim-confirm').locator('input').check();
        const btn = box.getByTestId('claim-mark-paid').first();
        ok(await btn.isEnabled(), '(2) הכפתור לא נפתח אחרי «בדקתי»');
        await btn.click();
        ok(/^לסגור את כל #\S+ למרות היתרה שנכתבה\?$/.test((await btn.innerText()).trim()), `(2) חימוש «${await btn.innerText()}»`);
        await box.scrollIntoViewIfNeeded();
        await check(p, '/app (2) חימוש');
        if (out) await box.screenshot({ path: `${out}/design-stated-remainder-paid-armed-app-390-light.png` });
        const open0 = (await api('/dashboard?view=list')).invoices.filter(i => i.customer_id === k.c.id && i.status === 'open').length;
        await p.waitForTimeout(450);
        const mp = p.waitForResponse(x => /\/mark-paid$/.test(x.url()));
        await btn.click();
        ok((await mp).ok(), '(2) mark-paid נכשל');
        const open1 = (await api('/dashboard?view=list')).invoices.filter(i => i.customer_id === k.c.id && i.status === 'open').length;
        ok(open1 === open0 - 1, `(2) החשבונית לא נסגרה (${open0}⇒${open1})`); }
    }
    await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    for (const k of CASES) {
      const li = p.locator(`#cmList li[data-did="${k.r.draft_id}"]`);
      await li.waitFor();
      const chip = li.locator(`.hd .tag[data-tag="${TAG}"]`);
      ok(await chip.count() === (k.want ? 1 : 0), `/ui ${scheme} ${k.key}: צ׳יפ`);
      if (k.want) ok((await chip.textContent()) === k.label, `/ui ${scheme} ${k.key}: «${await chip.textContent()}»`);
      await li.scrollIntoViewIfNeeded();
      await check(p, `/ui ${k.key} ${scheme}`);
      if (out && k.want) await li.screenshot({ path: `${out}/design-stated-remainder-${k.key}-ui-390-${scheme}.png` });
    }
    await ctx.close();
  }
  ok(await outN() === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-stated-remainder: שארית 905 (ג) — «שילמתי, לא הכל — חסר 300» ⇒ 🧾 «לדבריו/ה נשארו 300 ₪» (/app + /ui, שורה אחת); «שולם» נעול עד «בדקתי», חימוש «את כל החשבונית למרות היתרה», סגירה אמיתית; בקרות «שילמתי 900» / מעל החוב בלי; 390 בהיר + /ui כהה, AA, ≥44px, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
