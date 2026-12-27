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
// גבי עיצוב 26.12 (backend 1b765589): הגנת השרת — ל-A יש 3 חשבוניות פתוחות: הכרטיס סוגר אחת (confirm_full:true),
// מסך החשבוניות ב-/app את השנייה וטבלת החובות ב-/ui את השלישית (שתיהן: false ⇒ 409 ⇒ אישור ⇒ true). הכרטיס של A
// נשאר פתוח כל עוד יש חשבונית פתוחה ⇒ היתרה המוצהרת עדיין «בתוקף» בשרת.
// 409 + X-Gabi-Needs-Confirm על mark-paid = התשובה הצפויה (השרת עוצר עד אישור) — לא שגיאה
const expected409 = new Set();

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
  const openN = {};
  for (const i of (await api('/dashboard?view=list')).invoices) if (i.status === 'open') openN[i.customer_id] = (openN[i.customer_id] || 0) + 1;
  const custs = (await api('/customers')).filter(c => (mob(c) || c.email) && !c.opted_out && !c.disputed && !c.paused_reason && openN[c.id])
    .sort((x, y) => (openN[y.id] - openN[x.id]) || (mob(y) - mob(x)));
  ok(openN[custs[0]?.id] >= 3, `ל-A צריך 3 חשבוניות פתוחות: ${JSON.stringify(openN)}`);
  ok(custs.length >= CASES.length, 'אין בדמו שלושה לקוחות פנויים עם חשבונית פתוחה');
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
    p.on('console', m => { if (m.type() === 'error' && !(expected409.size && /409/.test(m.text()))) errors.push(`${scheme} console: ${m.text()}`); });
    p.on('response', x => { if (x.status() >= 400 && !(x.status() === 409 && expected409.has(x.url().replace(/^.*(\/invoices\/\d+\/mark-paid)$/, '$1')))) errors.push(`${scheme} ${x.status()} ${x.url()}`); });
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
        if (out && k.key === 'A') await card.screenshot({ path: `${out}/design-stated-remainder-${k.key}-app-390-light.png` });
      }
      // (2) המשך: «בדקתי» ⇒ הכפתור נפתח ⇒ חימוש «לסגור את כל #… למרות היתרה» ⇒ לחיצה שנייה שולחת confirm_full:false
      //     (גבי עיצוב 27.12, הנחיית ראש-הצוות) ⇒ 409 ⇒ «לאשר: #N שולם במלואו? (לדבריו/ה נשארו 300 ₪)» ⇒ true ⇒ נסגר + הודעה
      //     «✓ #N נסגר במלואו — …» עם «ביטול»
      { const k = CASES[0], card = p.getByTestId(`draft-${k.r.draft_id}`), box = card.getByTestId('paid-claim-actions');
        await box.getByTestId('paid-claim-confirm').locator('input').check();
        const btn = box.getByTestId('claim-mark-paid').first();
        ok(await btn.isEnabled(), '(2) הכפתור לא נפתח אחרי «בדקתי»');
        await btn.click();
        ok(/^לסגור את כל #\S+ למרות היתרה שנכתבה\?$/.test((await btn.innerText()).trim()), `(2) חימוש «${await btn.innerText()}»`);
        await box.scrollIntoViewIfNeeded();
        await check(p, '/app (2) חימוש');
        if (out) await box.screenshot({ path: `${out}/design-stated-remainder-paid-armed-app-390-light.png` });
        const openA = (await api('/dashboard?view=list')).invoices.filter(i => i.customer_id === k.c.id && i.status === 'open');
        for (const i of openA) expected409.add(`/invoices/${i.invoice_id}/mark-paid`);
        const open0 = openA.length;
        await p.waitForTimeout(450);
        const m1 = p.waitForResponse(x => /\/mark-paid$/.test(x.url()));
        await btn.click();
        const y1 = await m1;
        ok(y1.status() === 409 && JSON.parse(y1.request().postData()).confirm_full === false, `(2) שליחה ראשונה: ציפיתי 409 + false (${y1.status()})`);
        await p.waitForFunction(() => /^לאשר: /.test(document.querySelector('[data-testid="claim-mark-paid"]')?.textContent?.trim() ?? ''));
        ok(/^לאשר: \u2068#\S+\u2069 שולם במלואו\? \(לדבריו\/ה נשארו 300\u00a0₪\)$/.test((await btn.innerText()).trim()), `(2) אישור «${await btn.innerText()}»`);
        ok((await api('/dashboard?view=list')).invoices.filter(i => i.customer_id === k.c.id && i.status === 'open').length === open0, '(2) נסגר בלי אישור');
        await box.scrollIntoViewIfNeeded();
        await check(p, '/app (2) אישור');
        if (out) await box.screenshot({ path: `${out}/design-confirm-full-card-app-390-light.png` });
        await p.waitForTimeout(450);
        const mp = p.waitForResponse(x => /\/mark-paid$/.test(x.url()));
        await btn.click();
        const y2 = await mp;
        ok(y2.ok() && JSON.parse(y2.request().postData()).confirm_full === true, `(2) mark-paid מאושר נכשל (${y2.status()})`);
        const toastA = p.getByTestId('toast');
        await toastA.waitFor();
        ok(/^✓ \u2068#\S+\u2069 נסגר במלואו — לדבריו\/ה נשארו 300\u00a0₪$/.test((await toastA.locator('span').first().innerText()).trim()), `(2) הודעה «${await toastA.innerText()}»`);
        ok((await toastA.getByTestId('toast-action').innerText()).trim() === 'ביטול', '(2) אין «ביטול» בהודעה');
        await check(p, '/app (2) הודעת סגירה');
        if (out) await p.screenshot({ path: `${out}/design-confirm-full-toast-app-390-light.png` });
        const open1 = (await api('/dashboard?view=list')).invoices.filter(i => i.customer_id === k.c.id && i.status === 'open').length;
        ok(open1 === open0 - 1, `(2) החשבונית לא נסגרה (${open0}⇒${open1})`);
        // האישור השני שולח confirm_full:true ⇒ השרת רושם confirmed_full ב-audit
        const au = (await api('/audit')).find(a => a.action === 'invoice_marked_paid');
        ok(au && /"stated_remainder": ?true/.test(au.detail) && /"confirmed_full": ?true/.test(au.detail), `(2) audit ${JSON.stringify(au)}`); }
      // (1) הגנת השרת ממסך החשבוניות: «שולם» ⇒ confirm_full:false ⇒ 409 ⇒ אזהרה בשורה ⇒ חימוש «לסגור את כל…» ⇒ true ⇒ נסגר
      { const k = CASES[0];
        const inv = (await api('/dashboard?view=list')).invoices.find(i => i.customer_id === k.c.id && i.status === 'open');
        ok(inv, '(1) אין ל-A חשבונית פתוחה שנייה');
        expected409.add(`/invoices/${inv.invoice_id}/mark-paid`);
        await p.goto(`${base}/app/#/invoices`);
        const row = p.locator('tr', { has: p.locator('.num', { hasText: new RegExp(`^${inv.number}$`) }) }).first();
        await row.waitFor();
        const btn = row.getByTestId('mark-paid');
        await btn.click(); await p.waitForTimeout(450);
        const r1 = p.waitForResponse(x => x.url().endsWith(`/invoices/${inv.invoice_id}/mark-paid`));
        await btn.click();
        const x1 = await r1;
        ok(x1.status() === 409 && x1.headers()['x-gabi-needs-confirm'] === 'stated_remainder', `(1) ציפיתי 409: ${x1.status()}`);
        ok(JSON.parse(x1.request().postData()).confirm_full === false, '(1) הבקשה הראשונה לא ביקשה בדיקה');
        const warn = p.getByTestId('paid-needs-confirm');
        await warn.waitFor();
        const wt = await warn.innerText();
        ok(/נשארו 300/.test(wt) && /לחצו שוב «שולם» ואשרו סגירה מלאה/.test(wt), `(1) «${wt}»`);
        ok((await api('/dashboard?view=list')).invoices.find(i => i.invoice_id === inv.invoice_id).status === 'open', '(1) נסגר בלי אישור');
        ok(/^לאשר: \u2068#\S+\u2069 שולם במלואו\? \(לדבריו\/ה נשארו 300\u00a0₪\)$/.test((await btn.innerText()).trim()), `(1) אישור «${await btn.innerText()}»`);
        await warn.scrollIntoViewIfNeeded();
        await check(p, '/app (1) חשבוניות 409');
        if (out) await p.screenshot({ path: `${out}/design-paid-needs-confirm-app-390-light.png` });
        await p.waitForTimeout(450);
        const r2 = p.waitForResponse(x => x.url().endsWith(`/invoices/${inv.invoice_id}/mark-paid`));
        await btn.click();
        const x2 = await r2;
        ok(x2.ok() && JSON.parse(x2.request().postData()).confirm_full === true, `(1) סגירה מאושרת: ${x2.status()}`);
        await warn.waitFor({ state: 'detached' });
        ok((await api('/dashboard?view=list')).invoices.find(i => i.invoice_id === inv.invoice_id).status !== 'open', '(1) לא נסגר אחרי אישור');
        // «ביטול» בהודעה ⇒ unmark-paid ⇒ החשבונית חוזרת לגבייה + הודעה «↩ בוטל»
        const t1 = p.getByTestId('toast');
        await t1.waitFor();
        ok(new RegExp(`^✓ \u2068#${inv.number}\u2069 נסגר במלואו`).test((await t1.innerText()).trim()), `(1) הודעה «${await t1.innerText()}»`);
        const un = p.waitForResponse(x => x.url().endsWith(`/invoices/${inv.invoice_id}/unmark-paid`));
        await t1.getByTestId('toast-action').click();
        ok((await un).ok(), '(1) unmark-paid נכשל');
        await p.waitForFunction(() => /^↩ בוטל/.test(document.querySelector('[data-testid="toast"]')?.textContent?.trim() ?? ''));
        ok((await api('/dashboard?view=list')).invoices.find(i => i.invoice_id === inv.invoice_id).status === 'open', '(1) לא חזרה לגבייה אחרי «ביטול»');
        await check(p, '/app (1) אחרי ביטול');
        if (out) await p.screenshot({ path: `${out}/design-confirm-full-undone-app-390-light.png` }); }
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
      if (out && k.key === 'A') await li.screenshot({ path: `${out}/design-stated-remainder-${k.key}-ui-390-${scheme}.png` });
    }
    // (1) אותה הגנה מטבלת החובות ב-/ui (כהה): «✓ שולם» ×2 ⇒ 409 ⇒ הודעה + «לאשר: #N שולם במלואו? (לדבריו/ה נשארו 300 ₪)»
    //     (חמוש) ⇒ לחיצה אחת ⇒ true ⇒ נסגר ⇒ «✓ #N נסגר במלואו — …» + «ביטול» ⇒ unmark-paid ⇒ חזרה לגבייה (גבי עיצוב 27.12)
    if (scheme === 'dark') {
      const k = CASES[0];
      const inv = (await api('/dashboard?view=list')).invoices.find(i => i.customer_id === k.c.id && i.status === 'open');
      ok(inv, '(1) אין ל-A חשבונית פתוחה שלישית');
      expected409.add(`/invoices/${inv.invoice_id}/mark-paid`);
      const btn = p.locator(`#debts button.markpaid[data-iid="${inv.invoice_id}"]`);
      await btn.scrollIntoViewIfNeeded();
      await btn.click();
      const r1 = p.waitForResponse(x => x.url().endsWith(`/invoices/${inv.invoice_id}/mark-paid`));
      await btn.click();
      const x1 = await r1;
      ok(x1.status() === 409 && JSON.parse(x1.request().postData()).confirm_full === false, `/ui (1) ציפיתי 409: ${x1.status()}`);
      const note = p.locator('[data-testid="ui-paid-needs-confirm"]');
      await note.waitFor();
      ok(/נשארו 300/.test(await note.innerText()) && (await btn.innerText()).trim() === `לאשר: \u2068#${inv.number}\u2069 שולם במלואו? (לדבריו/ה נשארו 300\u00a0₪)`, `/ui (1) «${await note.innerText()}» / «${await btn.innerText()}»`);
      ok((await api('/dashboard?view=list')).invoices.find(i => i.invoice_id === inv.invoice_id).status === 'open', '/ui (1) נסגר בלי אישור');
      const m = await p.evaluate(measure390);
      ok(m.pageScroll <= 0 && !m.overflow.length, `/ui (1) גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
      const { fails } = await scan(p);
      ok(!fails.length, '/ui (1) ניגודיות < AA: ' + JSON.stringify(fails.slice(0, 3)));
      await note.scrollIntoViewIfNeeded();
      if (out) await p.screenshot({ path: `${out}/design-paid-needs-confirm-ui-390-dark.png` });
      const r2 = p.waitForResponse(x => x.url().endsWith(`/invoices/${inv.invoice_id}/mark-paid`));
      await btn.click();   // האישור כבר חמוש ⇒ לחיצה אחת
      const x2 = await r2;
      ok(x2.ok() && JSON.parse(x2.request().postData()).confirm_full === true, `/ui (1) סגירה מאושרת: ${x2.status()}`);
      await p.waitForLoadState('networkidle');
      ok((await api('/dashboard?view=list')).invoices.find(i => i.invoice_id === inv.invoice_id).status !== 'open', '/ui (1) לא נסגר אחרי אישור');
      const done = p.getByTestId('ui-paid-closed'), undo = p.getByTestId('ui-paid-undo');
      await done.waitFor();
      ok((await p.locator('#pdMsg').innerText()).trim() === `✓ \u2068#${inv.number}\u2069 נסגר במלואו — לדבריו/ה נשארו 300\u00a0₪`, `/ui (1) הודעה «${await done.innerText()}»`);
      ok(await undo.isVisible() && (await undo.innerText()).trim() === 'ביטול', '/ui (1) אין «ביטול»');
      const bx = await undo.boundingBox();
      ok(bx && bx.height >= 44, `/ui (1) «ביטול» קטן מ-44px (${bx?.height})`);
      await done.scrollIntoViewIfNeeded();
      const m2 = await p.evaluate(measure390);
      ok(m2.pageScroll <= 0 && !m2.overflow.length, `/ui (1) גלישה אחרי סגירה ${JSON.stringify(m2.overflow.slice(0, 3))}`);
      const { fails: f2 } = await scan(p);
      ok(!f2.length, '/ui (1) ניגודיות אחרי סגירה < AA: ' + JSON.stringify(f2.slice(0, 3)));
      if (out) await p.screenshot({ path: `${out}/design-confirm-full-closed-ui-390-dark.png` });
      const un = p.waitForResponse(x => x.url().endsWith(`/invoices/${inv.invoice_id}/unmark-paid`));
      await undo.click();
      ok((await un).ok(), '/ui (1) unmark-paid נכשל');
      await p.waitForFunction(() => /^↩ בוטל/.test(document.querySelector('#pdMsg')?.textContent?.trim() ?? ''));
      ok(!(await undo.isVisible()), '/ui (1) «ביטול» נשאר אחרי ביטול');
      ok((await api('/dashboard?view=list')).invoices.find(i => i.invoice_id === inv.invoice_id).status === 'open', '/ui (1) לא חזרה לגבייה אחרי «ביטול»');
      if (out) await p.screenshot({ path: `${out}/design-confirm-full-undone-ui-390-dark.png` });
    }
    await ctx.close();
  }
  ok(await outN() === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-stated-remainder: שארית 905 (ג) — «שילמתי, לא הכל — חסר 300» ⇒ 🧾 «לדבריו/ה נשארו 300 ₪» (/app + /ui, שורה אחת); «שולם» נעול עד «בדקתי» ⇒ confirm_full:true (audit); הגנת השרת: מסך החשבוניות + טבלת /ui ⇒ 409 ⇒ אזהרה ⇒ אישור ⇒ נסגר; בקרות «שילמתי 900» / מעל החוב בלי; 390 בהיר + /ui כהה, AA, ≥44px, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
