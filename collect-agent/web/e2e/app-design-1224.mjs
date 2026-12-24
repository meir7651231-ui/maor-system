// גבי עיצוב 24.12 — שלושה פריטים, מול שרת DEMO=1 אמיתי, בלי יירוט, 390px (בהיר; /ui גם כהה):
//  1) משפט 23.12 §3: אבי (מקובץ CSV) על אותו נייד של A; A כותב/ת «אני מעדיפה שלא תפנו אליי» ⇒ כרטיס כתובת משותפת;
//     בעל העסק משייך ל-A ⇒ A מושהה/ית ואבי מוחזק/ת. במסך החידוש של A: «👥 התזכורות יחזרו גם לאבי שותף (דמו), שעל
//     אותו מספר» — ב-/app (רשימת המושהים) וב-/ui (ליד «↻ חידוש» בטבלת החובות). בקרה: אצל אבי עצמו אין שורה כזו.
//  2) משפט 23.12 §8: B «התייעצתי עם עו״ד, מה הסכום?» ⇒ טיוטה (לא יוצאת לבד) + צ׳יפ «⚖️ הזכיר/ה עו״ד» (/app + /ui).
//  3) מנהל 698 → מעצב: C «How can I pay this invoice?» ⇒ כרטיס 🌐 שבסוף הטיוטה שלו «להפסקה…» ⇒ רמז מתחת לתיבה
//     «…תוחלף אוטומטית בשורת הסרה באנגלית…» (/app + /ui). בקרה: בכרטיס של B (עברית) אין רמז.
//  אפס יציאות אחרי ההכנה, AA, ≥44px, בלי גלישה, 0 שגיאות. הרצה: node e2e/app-design-1224.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8462, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-design-1224') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const outN = async () => (await api('/outbox')).messages.length;
const ABI = 'אבי שותף (דמו)';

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
const page = async scheme => {
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage();
  p.on('pageerror', e => errors.push(`${scheme} pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`${scheme} console: ${m.text()}`); });
  p.on('response', x => { if (x.status() >= 400) errors.push(`${scheme} ${x.status()} ${x.url()}`); });
  return [ctx, p];
};
try {
  const mobs = (await api('/customers')).filter(c => /^05/.test(c.phone || '') && !c.opted_out && !c.disputed && !c.paused_reason);
  ok(mobs.length >= 3, 'אין בדמו שלושה ניידים פנויים');
  const [A, B, C] = mobs;
  // ── 1: §3 — אבי על אותו נייד; «אל תפנו אליי» ⇒ שיוך ל-A
  const csv = ['מספר חשבונית,שם לקוח,טלפון,מייל,סכום,תאריך לתשלום', `9862,${ABI},${A.phone},,400,2026-10-20`].join('\n') + '\n';
  await api('/settings/source/csv', { method: 'POST', headers: { 'Content-Type': 'text/csv' }, body: Buffer.from(csv, 'utf8') });
  const inA = await post('/inbound', { channel: 'sms', sender: A.phone, text: 'אני מעדיפה שלא תפנו אליי' });
  ok(inA.intent === 'shared_contact_urgent', 'כרטיס כתובת משותפת: ' + JSON.stringify(inA));
  const card = (await api('/owner/inbox')).find(m => m.intent === 'shared_contact_urgent');
  await post(`/owner/shared-cards/${card.id}/assign`, { customer_id: A.id });
  const cs = await api('/customers'), A2 = cs.find(c => c.id === A.id), abi = cs.find(c => c.name === ABI);
  ok(A2.paused_reason && abi && !abi.paused_reason && !abi.opted_out, 'אחרי השיוך: ' + JSON.stringify([A2, abi]));
  // ── 2+3: B (עו״ד) ו-C (אנגלית)
  const rB = await post('/conversation/inbound', { channel: 'sms', sender: B.phone, text: 'התייעצתי עם עו״ד, מה הסכום?' });
  ok(rB.tags?.includes('lawyer_mentioned') && !rB.auto_sent, '§8: ' + JSON.stringify(rB));
  const rC = await post('/conversation/inbound', { channel: 'sms', sender: C.phone, text: 'How can I pay this invoice?' });
  ok(rC.tags?.includes('en_free_text'), '698: ' + JSON.stringify(rC));
  const dC = (await api('/conversation/drafts')).find(d => d.id === rC.draft_id);
  ok(/להפסקה/.test(dC.body), '698: אין שורת הסרה עברית בטיוטה — אין מה לבדוק: ' + dC.body);
  const ob0 = await outN();
  const NOTE = `התזכורות יחזרו גם ל${ABI}, שעל אותו מספר`;

  for (const scheme of ['light', 'dark']) {
    const [ctx, p] = await page(scheme);
    if (scheme === 'light') {
      // /app — מסך החידוש
      await p.goto(`${base}/app/#/dashboard`);
      const row = p.locator(`#paused-${A.id}`);
      await row.waitFor();
      ok((await row.getByTestId('resume-shared-note').textContent()).includes(NOTE), '/app §3: ' + await row.innerText());
      ok(await p.locator('[data-testid="resume-shared-note"]').count() === 1, '/app §3: השורה הופיעה אצל לקוח/ה נוסף/ת');
      await row.scrollIntoViewIfNeeded();
      await check(p, '/app חידוש');
      if (out) await row.screenshot({ path: `${out}/design-1224-shared-resume-app-390-light.png` });
      // /app — כרטיסים
      await p.goto(`${base}/app/#/inbox`);
      const cB = p.getByTestId(`draft-${rB.draft_id}`), cC = p.getByTestId(`draft-${rC.draft_id}`);
      await cB.waitFor();
      ok((await cB.getByTestId('draft-tag-lawyer_mentioned').textContent()) === '⚖️ הזכיר/ה עו״ד', '/app §8 צ׳יפ');
      ok(await cB.getByTestId('draft-footer-hint').count() === 0, '/app: רמז 🌐 בכרטיס עברי');
      // QA43-עיצוב: שורת המשימה בעברית — בלי שם ה-intent הפנימי («legal»)
      { const tB = await cB.innerText();
        ok(tB.includes('סימן לעו״ד / משפטי') && !/\blegal\b/.test(tB), '/app QA43: ' + tB); }
      ok((await cC.getByTestId('draft-footer-hint').textContent()).includes('תוחלף אוטומטית בשורת הסרה באנגלית'), '/app 698 רמז');
      for (const [c, n] of [[cB, 'lawyer'], [cC, 'footer-hint']]) {
        await c.scrollIntoViewIfNeeded();
        await check(p, `/app כרטיס ${n}`);
        if (out) await c.screenshot({ path: `${out}/design-1224-${n}-card-app-390-light.png` });
      }
    }
    // /ui
    await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    const sh = p.getByTestId('ui-resume-shared');
    await sh.first().waitFor();
    ok((await sh.first().textContent()).includes(NOTE), `/ui ${scheme} §3: ` + await sh.first().textContent());
    const tr = p.locator('#debts tr', { has: p.locator(`button.resume[data-cid="${A.id}"]`) }).first();
    ok(await tr.getByTestId('ui-resume-shared').count() === 1, `/ui ${scheme} §3: לא בשורה של A`);
    await tr.scrollIntoViewIfNeeded();
    { const { fails } = await scan(p); ok(!fails.length, `/ui ${scheme} חובות AA: ` + JSON.stringify(fails.slice(0, 3))); }
    if (out) await tr.locator('td').first().screenshot({ path: `${out}/design-1224-shared-resume-ui-390-${scheme}.png` });
    const lB = p.locator(`#cmList li[data-did="${rB.draft_id}"]`), lC = p.locator(`#cmList li[data-did="${rC.draft_id}"]`);
    await lB.waitFor();
    ok((await lB.locator('.hd .tag[data-tag="lawyer_mentioned"]').textContent()).includes('⚖️ הזכיר/ה עו״ד'), `/ui ${scheme} §8`);
    ok(await lB.getByTestId('ui-footer-hint').count() === 0, `/ui ${scheme}: רמז 🌐 בכרטיס עברי`);
    { const tB = await lB.innerText();
      ok(tB.includes('סימן לעו״ד / משפטי') && !/\blegal\b/.test(tB), `/ui ${scheme} QA43: ` + tB); }
    ok((await lC.getByTestId('ui-footer-hint').textContent()).includes('תוחלף אוטומטית'), `/ui ${scheme} 698`);
    for (const [l, n] of [[lB, 'lawyer'], [lC, 'footer-hint']]) {
      await l.scrollIntoViewIfNeeded();
      await check(p, `/ui כרטיס ${n} ${scheme}`);
      if (out) await l.screenshot({ path: `${out}/design-1224-${n}-card-ui-390-${scheme}.png` });
    }
    await ctx.close();
  }
  ok(await outN() === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-design-1224: §3 «התזכורות יחזרו גם לאבי…» במסך החידוש (/app + /ui) · §8 ⚖️ בכרטיס · 698 רמז 🌐 לשורת ההסרה (בקרה: בעברית אין); 390 בהיר + /ui כהה, AA, ≥44px, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
