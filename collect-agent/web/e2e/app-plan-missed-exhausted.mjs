// מנהל 690 («הבא» 1 של 687–689 — QA): הסדר שהוחמץ אחרי שהסולם **מוצה** (3 תזכורות כבר נשלחו). מנהל 687 תיקן את
// הנוסח (מבקר 442 · XXXXXXX) אבל המקרה כוסה רק ב-pytest ובהגנת-מקור. כאן, מול DEMO=1 + DEMO_CLOCK=1, בלי יירוט:
//  1) A מקבל/ת את כל התזכורות (אישור ⇒ שליחה ⇒ יום, עד כרטיס max_reminders); B (בקרה) קיבל/ה פחות.
//  2) שניהם מאשרים הסדר; השעון עובר את החסד של התשלום הראשון ⇒ סבב ⇒ שניהם «הוחמץ».
//  3) השרת: /plans — reminders_held="exhausted" רק ל-A; כרטיס plan_missed של A «לא ישלח תזכורות נוספות» (בלי
//     «חוזרות לאישורכם»), של B «חוזרות לאישורכם»; כרטיס max_reminders של A עדיין שם; ימים נוספים ⇒ אפס תזכורות ל-A.
//  4) /app/ 390px: שורת A — data-held="exhausted" + הרמז הרביעי, בלי «חזרו»; שורת B — «חזרו». שני הכרטיסים של A.
//  5) /ui: אותו רמז.
//  6) A פותח/ת מחלוקת ⇒ הדגל נשאר exhausted (לא «עד שתחדשו» — חידוש לא יחזיר תזכורות) גם בשרת וגם במסך.
// דרישה: npm run build. הרצה: node e2e/app-plan-missed-exhausted.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8415, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
// הניסיון של הדמו (14 יום) חייב לכסות: ~8 ימי סולם + 7 ימים עד התשלום הראשון + 8 ימי חסד + 6 ימי בקרה.
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', DEMO_CLOCK: '1', DEMO_TRIAL_START: '2026-12-01', OWNER_API_TOKEN: TOKEN },
    stdio: srvStdio('server-app-plan-missed-exhausted') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => {
  const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } });
  ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`);
  return r.json();
};
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const days = (a, b) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5);
const intl = c => '972' + c.phone.replace(/\D/g, '').slice(1);
const EXH = 'כל התזכורות על החוב הזה כבר נשלחו — גבי לא ישלח נוספות; אפשר להציע הסדר חדש', BACK = 'התזכורות הרגילות חזרו';
await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  // ── 1: A מקבל/ת את כל הסולם. הלקוח/ה הראשון/ה שמגיע/ה ל-max_reminders הוא A; מי שלא הגיע/ה — B.
  const mobile = (await api('/customers')).filter(c => c.phone && !c.opted_out && !c.disputed && /^0[57]/.test(c.phone));
  const custs = mobile.filter(c => !c.paused_reason);
  ok(custs.length >= 1 && mobile.length >= 2, 'אין שני לקוחות עם נייד בדמו');
  const mine = (r, c) => (r.payload || []).some(m => m.to === intl(c));
  const sentTo = async c => (await api('/reminders')).filter(r => mine(r, c) && /^sent/.test(r.status)).length;
  let A = null;
  for (let i = 0; i < 14 && !A; i++) {
    await post('/sync');
    await post('/plan');
    for (const r of (await api('/reminders')).filter(r => r.status === 'pending_approval' && custs.some(c => mine(r, c))))
      await post(`/reminders/${r.id}/approve`, { confirm_amount: true });
    await post('/dispatch');
    const maxed = (await api('/owner/inbox')).filter(m => m.intent === 'max_reminders').map(m => m.customer_id);
    A = custs.find(c => maxed.includes(c.id)) ?? null;
    if (!A) ok((await post('/demo/advance?days=1')).trial_active, 'הניסיון נגמר לפני שהסולם מוצה');
  }
  ok(A, 'אף לקוח/ה לא הגיע/ה ל-max_reminders ב-14 יום');
  const nA = await sentTo(A);
  ok(nA === 3, `ל-A נשלחו ${nA} תזכורות (ציפינו ל-3 = הסולם מוצה)`);
  // ── 2: שני הסדרים מאושרים; השעון עובר את החסד. B (בקרה) = סולם חלקי (1–2 תזכורות) **ו**קיבל/ה הצעת פריסה
  //    (לא לכל לקוח/ת דמו מוצעת פריסה אוטומטית — אז «להציע הסדר» נשאר לבעל העסק).
  const ask = c => post('/conversation/inbound', { channel: 'sms', sender: c.phone, text: 'אפשר לפרוס את זה לתשלומים?' });
  ok((await ask(A)).plan_id, 'ל-A לא הוצעה פריסה');
  let B = null;
  for (const c of mobile) {
    const n = await sentTo(c);
    if (c.id === A.id || n < 1 || n > 2) continue;
    // לקוח/ת הדמו שבהשהיית «שילמתי» לא התקדם/ה בסולם ⇒ בעל העסק מחדש עכשיו, והסולם נשאר חלקי.
    if (c.paused_reason) await post(`/customers/${c.id}/resume`);
    if ((await ask(c)).plan_id) { B = c; break; }
  }
  ok(B, 'אין לקוח/ת בקרה עם סולם חלקי (1–2 תזכורות) והצעת פריסה');
  const prop = await api('/plans');
  const pA = prop.find(x => x.customer_id === A.id), pB = prop.find(x => x.customer_id === B.id);
  ok(pA && pB, 'לא נוצרו הצעות פריסה: ' + JSON.stringify(prop));
  for (const x of [pA, pB]) await post(`/plans/${x.id}/approve`, { confirm_amount: true });
  const today0 = (await api('/dashboard')).today;
  const due1 = [pA, pB].map(x => x.installments[0].due).sort().pop();
  const adv = await post(`/demo/advance?days=${days(today0, due1) + 8}`);
  ok(adv.trial_active, 'הניסיון של הדמו נגמר — הסבב לא ירוץ: ' + JSON.stringify(adv));
  await post('/sync');
  await post('/plan');

  // ── 3: השרת
  const plans = await api('/plans');
  const sA = plans.find(x => x.id === pA.id), sB = plans.find(x => x.id === pB.id);
  ok(sA.status === 'missed' && sB.status === 'missed', `לא הוחמצו: A ${sA.status} · B ${sB.status}`);
  ok(sA.reminders_held === 'exhausted', 'השרת: reminders_held של A: ' + sA.reminders_held);
  ok(!('reminders_held' in sB), 'בקרה: B סומן reminders_held=' + sB.reminders_held);
  const inbox = await api('/owner/inbox');
  const cards = inbox.filter(m => m.intent === 'plan_missed');
  const cA = cards.find(m => m.customer_id === A.id), cB = cards.find(m => m.customer_id === B.id);
  ok(cA && cB && cards.length === 2, 'כרטיסי plan_missed: ' + JSON.stringify(cards));
  ok(cA.body.includes('3 התזכורות על החוב הזה כבר נשלחו') && cA.body.includes('לא ישלח תזכורות נוספות') && cA.body.includes('הסדר חדש'),
    'גוף הכרטיס של A (סולם מוצה): ' + cA.body);
  ok(!cA.body.includes('חוזרות לאישורכם') && !cA.body.includes('עד שתבדקו ותחדשו'), 'הכרטיס של A מבטיח תזכורות שלא ייצאו: ' + cA.body);
  ok(cB.body.includes('חוזרות לאישורכם') && !cB.body.includes('לא ישלח'), 'בקרה — גוף הכרטיס של B: ' + cB.body);
  ok(inbox.some(m => m.intent === 'max_reminders' && m.customer_id === A.id), 'כרטיס max_reminders של A נעלם');
  const remA = async () => (await api('/reminders')).filter(r => mine(r, A)).length;
  const remA0 = await remA();
  for (let i = 0; i < 3; i++) {                         // ההבטחה של הכרטיס: באמת לא נוצרת תזכורת נוספת
    ok((await post('/demo/advance?days=2')).trial_active, 'הניסיון נגמר באמצע בקרת «אפס תזכורות»');
    await post('/sync');
    await post('/plan');
    ok(await remA() === remA0, `נוצרה תזכורת ל-A אחרי שהסולם מוצה (יום +${2 * (i + 1)})`);
  }

  // ── 4: /app/ ב-390px
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage();
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  p.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  await p.goto(`${base}/app/#/dashboard`);
  const card = p.getByTestId('plans'), rows = card.getByTestId('plan');
  await rows.first().waitFor();
  const rowA = rows.filter({ hasText: A.name }), rowB = rows.filter({ hasText: B.name });
  ok(await rowA.count() === 1 && await rowB.count() === 1, 'שורות ההסדר של A/B');
  for (const r of [rowA, rowB]) ok((await r.getByTestId('plan-badge').textContent()).trim() === 'תשלום לא התקבל', 'תג «תשלום לא התקבל»');
  const hA = await rowA.getByTestId('plan-hint').textContent(), hB = await rowB.getByTestId('plan-hint').textContent();
  ok(await rowA.getAttribute('data-held') === 'exhausted', 'data-held של A: ' + await rowA.getAttribute('data-held'));
  ok(hA.includes(EXH) && !hA.includes('חזרו') && !hA.includes('חוזרות'), 'הלוח מבטיח ל-A (סולם מוצה) תזכורות: ' + hA);
  ok(await rowB.getAttribute('data-held') === null && hB.includes(BACK), 'בקרה — הרמז של B: ' + hB);
  const notice = intent => p.locator(`[data-testid="notice"][data-intent="${intent}"]`).filter({ hasText: A.name });
  ok(await notice('plan_missed').count() === 1, `כרטיס plan_missed של A במסך: ${await notice('plan_missed').count()}`);
  const nt = await notice('plan_missed').textContent();
  ok(nt.includes(cA.body), 'גוף כרטיס «דורש טיפול» של A שונה מנוסח השרת: ' + nt);
  ok(await notice('max_reminders').count() === 1, `כרטיס max_reminders של A במסך: ${await notice('max_reminders').count()}`);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'גלילה רוחבית ב-390px');
  if (out) { await card.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-plan-missed-exhausted-390.png`, fullPage: true }); }

  // ── 5: /ui — אותם רמזים
  const u = await ctx.newPage();
  u.on('pageerror', e => errors.push(`ui pageerror: ${e.message}`));
  u.on('console', m => { if (m.type() === 'error') errors.push(`ui console: ${m.text()}`); });
  await u.goto(base + '/ui');
  const uA = u.locator(`#pl li[data-pid="${pA.id}"] [data-hint]`), uB = u.locator(`#pl li[data-pid="${pB.id}"] [data-hint]`);
  await uA.waitFor();
  ok((await uA.textContent()) === hA, '/ui: הרמז של A שונה מ-/app/: ' + await uA.textContent());
  ok((await uB.textContent()).includes(BACK), '/ui: בקרה — הרמז של B: ' + await uB.textContent());
  await u.close();

  // ── 6: מחלוקת אחרי שהסולם מוצה ⇒ עדיין exhausted («עד שתחדשו» היה מבטיח תזכורות שחידוש לא יחזיר)
  await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: 'הסכום לא נכון' });
  const A1 = (await api('/customers')).find(c => c.id === A.id);
  ok(A1.disputed || /^dispute/.test(A1.paused_reason || ''), 'A לא במחלוקת אחרי «הסכום לא נכון»: ' + JSON.stringify(A1));
  ok((await api('/plans')).find(x => x.id === pA.id).reminders_held === 'exhausted', 'אחרי מחלוקת הדגל כבר לא exhausted');
  await p.reload();
  await rows.first().waitFor();
  const hA2 = await rowA.getByTestId('plan-hint').textContent();
  ok(hA2.includes(EXH) && await rowA.getAttribute('data-held') === 'exhausted', 'אחרי מחלוקת הרמז של A השתנה: ' + hA2);
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ /app/ + /ui הסדר שהוחמץ אחרי סולם שמוצה: reminders_held=exhausted · כרטיס «לא ישלח תזכורות נוספות» לצד max_reminders (בקרה: «חוזרות לאישורכם») · הרמז הרביעי בשני המסכים · אפס תזכורות חדשות ב-6 ימים · מחלוקת לא מחליפה את הרמז · 390px · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
