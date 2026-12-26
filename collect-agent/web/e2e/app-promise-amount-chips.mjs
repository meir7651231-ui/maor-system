// גבי עיצוב 26.12 (שאריות 1015 (ב) + 1014 (ב)): הבטחה בסכום שלא מתאים לחוב — האות היחיד היה ⚠️ / 💱 בשורת הסיכום,
// וכותרת הכרטיס «הבטיח/ה לשלם» רגילה. מול שרת DEMO=1 אמיתי, בלי יירוט:
//  A «אשלם <יתרה+1000> מחר» ⇒ ⚠️ «הבטחה מעל היתרה» (promise_over_balance);
//  B «אשלם 300 דולר מחר» ⇒ 💱 «הבטחה במטבע זר» (promise_foreign_currency);
//  בקרה C «אשלם ביום חמישי» ⇒ בלי אף אחד מהשניים. /app (390 בהיר) + /ui (390 בהיר+כהה): צ׳יפ + הסבר, AA, ≥44px,
//  בלי גלישה, אפס יציאות, 0 שגיאות. הרצה: node e2e/app-promise-amount-chips.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8466, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-promise-amount-chips') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const outN = async () => (await api('/outbox')).messages.length;
const AFTER = ['promise_over_balance', '⚠️ הבטחה מעל היתרה'], COND = ['promise_foreign_currency', '💱 הבטחה במטבע זר'];
const CASES = [
  { key: 'A', text: null, want: AFTER, intent: 'promise' },   // הסכום נקבע לפי היתרה הפתוחה של הלקוח/ה
  { key: 'B', text: 'אשלם 300 דולר מחר', want: COND, intent: 'promise' },
  { key: 'C', text: 'אשלם ביום חמישי', want: null, intent: 'promise' },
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
  const bal = {};
  for (const i of (await api('/dashboard?view=list')).invoices) if (i.status === 'open') bal[i.customer_id] = (bal[i.customer_id] || 0) + i.amount_agorot;
  const custs = (await api('/customers')).filter(c => (mob(c) || c.email) && !c.opted_out && !c.disputed && !c.paused_reason && bal[c.id])
    .sort((x, y) => mob(y) - mob(x));
  ok(custs.length >= CASES.length, 'אין בדמו שלושה לקוחות פנויים עם חוב פתוח');
  for (const [i, k] of CASES.entries()) {
    k.c = custs[i];
    if (k.text === null) k.text = `אשלם ${Math.ceil(bal[k.c.id] / 100) + 1000} מחר`;
    k.r = await post('/conversation/inbound', mob(k.c) ? { channel: 'sms', sender: k.c.phone, text: k.text }
      : { channel: 'email', sender: k.c.email, text: k.text });
    ok(k.r.intent === k.intent, `${k.key}: כוונה ${k.r.intent}`);
    const has = t => (k.r.tags || []).includes(t);
    ok(k.want ? has(k.want[0]) : !has(AFTER[0]) && !has(COND[0]), `${k.key}: תגים ${JSON.stringify(k.r.tags)}`);
  }
  const ob0 = await outN();
  const drafts = await api('/conversation/drafts');
  for (const k of CASES) {
    const d = drafts.find(x => x.id === k.r.draft_id);
    ok(d && (k.want ? d.tags.includes(k.want[0]) : !d.tags.includes(AFTER[0]) && !d.tags.includes(COND[0])), `${k.key}: כרטיס ${JSON.stringify(d?.tags)}`);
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
        for (const [t, label] of [AFTER, COND]) {
          const n = await card.getByTestId(`draft-tag-${t}`).count();
          ok(n === (k.want?.[0] === t ? 1 : 0), `/app ${k.key}: ${t} ×${n}`);
          if (k.want?.[0] === t) ok((await card.getByTestId(`draft-tag-${t}`).textContent()) === label, `/app ${k.key}: נוסח`);
        }
        await card.scrollIntoViewIfNeeded();
        await check(p, `/app ${k.key}`);
        if (out && k.want) await card.screenshot({ path: `${out}/design-promise-amount-chip-${k.key}-${k.want[0]}-app-390-light.png` });
      }
    }
    await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    for (const k of CASES) {
      const li = p.locator(`#cmList li[data-did="${k.r.draft_id}"]`);
      await li.waitFor();
      for (const [t, label] of [AFTER, COND]) {
        const chip = li.locator(`.hd .tag[data-tag="${t}"]`);
        ok(await chip.count() === (k.want?.[0] === t ? 1 : 0), `/ui ${scheme} ${k.key}: ${t}`);
        if (k.want?.[0] === t) {
          ok((await chip.textContent()).includes(label), `/ui ${scheme} ${k.key}: נוסח`);
          ok(await li.locator(`[data-tagwhy="${t}"]`).count() === 1, `/ui ${scheme} ${k.key}: הסבר`);
        }
      }
      await li.scrollIntoViewIfNeeded();
      await check(p, `/ui ${k.key} ${scheme}`);
      if (out && k.want) await li.screenshot({ path: `${out}/design-promise-amount-chip-${k.key}-${k.want[0]}-ui-390-${scheme}.png` });
    }
    await ctx.close();
  }
  ok(await outN() === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-promise-amount-chips: ⚠️ «הבטחה מעל היתרה» (1015 ב) + 💱 «הבטחה במטבע זר» (1014 ב) בכרטיס /app + /ui; בקרה בלי; 390 בהיר + /ui כהה, AA, ≥44px, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
