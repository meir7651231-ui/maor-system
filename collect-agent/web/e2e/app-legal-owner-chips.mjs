// גבי עיצוב 23.12 (משפט 23.12 §4–§6, הצד של בעל העסק). שרת DEMO=1 + DEMO_CLOCK=1 אמיתי, בלי יירוט:
//  1) שלושה לקוחות קיבלו תזכורת וענו: A «שילמתי בטעות לחשבון אחר» (§6), B «יש לי הוראת קבע» (§5),
//     C «בעלי ביקש שתפסיקו לשלוח לה הודעות» (§4). בכרטיסים: 💸 / 🔁 / 👪 ב-/app (390 בהיר) וב-/ui (390 בהיר+כהה);
//     ב-C גם שורת «👪 הבקשה נכתבה בשם קרוב/ה» בסיכום, וההסרה עצמה קבועה כרגיל.
//     D «אל תשלחו לי את הקישור, אשלם מחר» (שארית 900 (א)): 🔗 + «ביקש/ה בלי קישור תשלום» בסיכום, בלי קישור בטיוטה.
//  2) בעל העסק סוגר את הכרטיס של A ומחדש; השעון זז והסבב בונה את התזכורת הבאה ⇒ /reminders מסמן wrong_account_claim,
//     ובתור ב-/app וב-/ui צ׳יפ «💸 כתב/ה ב-… שהתשלום הועבר לחשבון שגוי — לבדוק לפני האישור» + הערה בתצוגה המקדימה.
//     רק אצל A. אפס יציאות אחרי שליחת התזכורות הראשונות; AA, ≥44px, בלי גלישה, 0 שגיאות.
// דרישה: npm run build. הרצה: node e2e/app-legal-owner-chips.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8461, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', DEMO_CLOCK: '1', DEMO_TRIAL_START: '2026-11-15', OWNER_API_TOKEN: TOKEN },
    stdio: srvStdio('server-app-legal-owner-chips') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const outN = async () => (await api('/outbox')).messages.length;
const CASES = [
  { key: 'A', text: 'שילמתי בטעות לחשבון אחר', tag: 'paid_wrong_account', label: '💸 שולם לחשבון שגוי' },
  { key: 'B', text: 'יש לי הוראת קבע, זה ירד אוטומטית', tag: 'standing_order_claim', label: '🔁 טוען/ת שיש הוראת קבע' },
  { key: 'C', text: 'בעלי ביקש שתפסיקו לשלוח לה הודעות', tag: 'opt_out_on_behalf', label: '👪 נכתב בשם קרוב/ה' },
  // שארית 900 (א) → מעצב: הקישור יורד מהטיוטה (מנהל 900) — עכשיו גם צ׳יפ ושורה לבעל העסק
  { key: 'D', text: 'אל תשלחו לי את הקישור, אשלם מחר', tag: 'link_declined', label: '🔗 ביקש/ה בלי קישור' },
];
const LINE = '👪 הבקשה נכתבה בשם קרוב/ה';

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
  // ── 1: שלושה לקוחות, תזכורת ראשונה יוצאת, והם עונים
  // נייד ⇒ SMS; בלי נייד אבל עם מייל ⇒ מייל (בדמו אין ארבעה ניידים פנויים)
  const mob = c => /^05/.test(c.phone || '');
  const custs = (await api('/customers')).filter(c => (mob(c) || c.email) && !c.opted_out && !c.disputed && !c.paused_reason)
    .sort((x, y) => mob(y) - mob(x));
  const pend = await api('/reminders?status=pending_approval&view=list');
  // מי שיש לו/ה תזכורת ממתינה — ראשונים (A חייב/ת: התזכורת הבאה אחרי הטענה היא העיקר); השאר — כל נייד אחר
  const has = c => pend.some(x => x.customer_name === c.name && !x.block_reason);
  const picked = [...custs.filter(has), ...custs.filter(c => !has(c))].slice(0, CASES.length);
  ok(picked.length === CASES.length && has(picked[0]), 'אין בדמו לקוח/ה עם נייד ותזכורת ממתינה + עוד שלושה');
  for (const c of picked.filter(has)) await post(`/reminders/${pend.find(x => x.customer_name === c.name && !x.block_reason).id}/approve`);
  await api('/dispatch', { method: 'POST' });
  const ob0 = await outN();
  for (const [i, k] of CASES.entries()) {
    k.c = picked[i];
    k.r = await post('/conversation/inbound', mob(k.c) ? { channel: 'sms', sender: k.c.phone, text: k.text }
      : { channel: 'email', sender: k.c.email, text: k.text });
    ok(k.r.tags?.includes(k.tag), `${k.key}: התג ${k.tag} לא במענה: ` + JSON.stringify(k.r));
  }
  const C = CASES[2];
  ok(C.r.intent === 'opt_out' && (await api('/customers')).find(x => x.id === C.c.id).opted_out, '§4: ההסרה לא קבועה');
  const drafts = await api('/conversation/drafts');
  for (const k of CASES) {
    const d = drafts.find(x => x.id === k.r.draft_id);
    ok(d && d.tags.includes(k.tag), `${k.key}: הכרטיס בלי ${k.tag}: ` + JSON.stringify(d));
  }
  ok(drafts.find(x => x.id === C.r.draft_id).owner_summary.includes(LINE), '§4: שורת הקרוב/ה לא בסיכום');
  const dD = drafts.find(x => x.id === CASES[3].r.draft_id);
  ok(dD.owner_summary.includes('🔗 ביקש/ה בלי קישור תשלום') && !dD.body.includes('לתשלום:'), '900 (א): שורה / קישור בטיוטה: ' + JSON.stringify(dD));

  for (const scheme of ['light', 'dark']) {
    const [ctx, p] = await page(scheme);
    if (scheme === 'light') {
      await p.goto(`${base}/app/#/inbox`);
      for (const k of CASES) {
        const card = p.getByTestId(`draft-${k.r.draft_id}`);
        await card.waitFor();
        ok((await card.getByTestId(`draft-tag-${k.tag}`).textContent()) === k.label, `/app ${k.key}: צ׳יפ`);
        if (k === C) ok((await card.innerText()).includes(LINE), '/app C: שורת הקרוב/ה');
        await card.scrollIntoViewIfNeeded();
        await check(p, `/app כרטיס ${k.key}`);
        if (out) await card.screenshot({ path: `${out}/design-legal-${k.tag}-card-app-390-light.png` });
      }
    }
    await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    for (const k of CASES) {
      const li = p.locator(`#cmList li[data-did="${k.r.draft_id}"]`);
      await li.waitFor();
      ok((await li.locator(`.hd .tag[data-tag="${k.tag}"]`).textContent()).includes(k.label), `/ui ${scheme} ${k.key}: צ׳יפ`);
      await li.scrollIntoViewIfNeeded();
      await check(p, `/ui כרטיס ${k.key} ${scheme}`);
      if (out) await li.screenshot({ path: `${out}/design-legal-${k.tag}-card-ui-390-${scheme}.png` });
    }
    await ctx.close();
  }

  // ── 2: A — בעל העסק בדק וחידש; התזכורת הבאה מסומנת
  const A = CASES[0];
  await post(`/conversation/drafts/${A.r.draft_id}/reject`);
  await post(`/customers/${A.c.id}/resume`);
  const adv = await post('/demo/advance?days=16');
  ok(adv.trial_active, 'הניסיון נגמר: ' + JSON.stringify(adv));
  await api('/plan', { method: 'POST' });
  const rows = {};
  for (const v of ['summary', 'list']) rows[v] = await api(`/reminders?status=pending_approval&view=${v}`);
  const flagged = rows.list.filter(x => x.wrong_account_claim);
  ok(flagged.length >= 1 && flagged.every(x => x.customer_name === A.c.name), 'list: ' + JSON.stringify(flagged));
  ok(rows.summary.filter(x => x.wrong_account_claim).map(x => x.id).join() === flagged.map(x => x.id).join(), 'summary≠list');
  const day = flagged[0].wrong_account_claim, dd = `${+day.slice(8)}.${+day.slice(5, 7)}`;
  const CHIP = `💸 כתב/ה ב-${dd} שהתשלום הועבר לחשבון שגוי — לבדוק לפני האישור`;
  const rid = flagged[0].id;
  {
    const [ctx, p] = await page('light');
    await p.goto(`${base}/app/#/dashboard`);
    await p.getByTestId('queue-find').waitFor();
    await p.getByTestId('queue-find').fill(A.c.name);
    const chip = p.getByTestId('queue-wrong-account');
    await chip.first().waitFor();
    ok((await chip.first().textContent()) === CHIP, '/app צ׳יפ: ' + await chip.first().textContent());
    await p.getByTestId('queue-find').fill('');
    ok(await chip.count() === flagged.length, `/app: 💸 ביותר משורות A (${await chip.count()})`);
    await p.getByTestId('queue-find').fill(A.c.name);
    const row = p.locator('li', { has: chip }).first();
    await check(p, '/app תור');
    if (out) await row.screenshot({ path: `${out}/design-legal-wrong-account-queue-app-390-light.png` });
    await row.getByRole('button', { name: 'תצוגה ואישור' }).click();
    const note = p.getByTestId('mp-wrong-account');
    await note.waitFor();
    ok((await note.textContent()).includes(`ב-${dd} הלקוח/ה כתב/ה`) && (await note.textContent()).includes('ייתכן שהחוב כבר סולק'), '/app הערה');
    await p.waitForFunction(() => !document.querySelector('[role="dialog"][aria-busy="true"]'));
    await check(p, '/app תצוגה');
    if (out) await note.screenshot({ path: `${out}/design-legal-wrong-account-preview-app-390-light.png` });
    await ctx.close();
  }
  for (const scheme of ['light', 'dark']) {
    const [ctx, p] = await page(scheme);
    await p.goto(`${base}/ui`);
    const item = p.locator(`#list .item[data-id="${rid}"]`);
    await item.waitFor();
    ok((await item.getByTestId('ui-wrong-account').textContent()) === CHIP, `/ui ${scheme} צ׳יפ`);
    ok(await p.getByTestId('ui-wrong-account').count() === flagged.length, `/ui ${scheme}: 💸 ביותר משורות A`);
    await item.scrollIntoViewIfNeeded();
    await check(p, `/ui תור ${scheme}`);
    if (out) await item.screenshot({ path: `${out}/design-legal-wrong-account-queue-ui-390-${scheme}.png` });
    await item.click();
    await p.locator('#waNote').waitFor();
    ok((await p.locator('#waNote').textContent()).includes('ייתכן שהחוב כבר סולק'), `/ui ${scheme} הערה`);
    if (out) await p.locator('#waNote').screenshot({ path: `${out}/design-legal-wrong-account-preview-ui-390-${scheme}.png` });
    await ctx.close();
  }
  ok(await outN() === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log(`✓ app-legal-owner-chips: משפט 23.12 §4–§6 — 💸/🔁/👪 בכרטיסים (/app + /ui), שורת «נכתבה בשם קרוב/ה» וההסרה קבועה; אחרי חידוש התזכורת הבאה של A מסומנת 💸 בתור ובתצוגה (/app + /ui, ${flagged.length} שורות, רק A); 390 בהיר + /ui כהה, AA, ≥44px, אפס יציאות, 0 שגיאות`);
} finally { await b.close(); srv.kill(); }
