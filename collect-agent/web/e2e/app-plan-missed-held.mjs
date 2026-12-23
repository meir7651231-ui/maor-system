// מנהל 686 («הבא» 1 של 685 — QA): הסדר שהוחמץ ללקוח **במחלוקת**. עד היום הגוף «התזכורות לא חוזרות» של כרטיס
// plan_missed כוסה רק ב-pytest, ובזמן כתיבת המסע התגלה שהלוח סותר אותו: שורת ההסדר «תשלום לא התקבל» אמרה תמיד
// «התזכורות הרגילות חזרו — ממתינות לאישורכם», גם ללקוח מושהה. כאן, מול DEMO=1 + DEMO_CLOCK=1, בלי יירוט:
//  1) A ו-B מאשרים הסדר; A כותב «הסכום לא נכון» (מחלוקת) ⇒ השעון זז עד שהתשלום הראשון הוחמץ ⇒ סבב.
//  2) השרת: כרטיס plan_missed של A «לא חוזרות עד שתבדקו», של B (בקרה) «חוזרות לאישורכם»; /plans — reminders_held
//     רק ל-A; אפס תזכורות גבייה ל-A.
//  3) /app/ 390px: שורת A — רמז «לא חוזרות», בלי «חזרו»; שורת B — «חזרו». כרטיס «דורש טיפול» של A בנוסח השרת.
//  4) /ui: אותם שני רמזים.
//  3ב/4ב) גבי עיצוב 23.12 (מנהל 686 → מעצב): בשורה של A גלולות ⏸️ «לחידוש התזכורות» + 📜 «יומן הלקוח/ה» (B: אין);
//     ⏸️ מוביל לשורת החידוש של A (/app: רשימת המושהים, /ui: «↻ חידוש» בטבלת החובות); AA, ≥44px ב-/app, /ui בהיר+כהה.
//  5) בעל העסק מחדש את A ⇒ הדגל יורד בשרת והרמז ב-/app/ חוזר ל«חזרו» (הדגל חי, לא צילום של רגע ההחמצה).
// דרישה: npm run build. הרצה: node e2e/app-plan-missed-held.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8409, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', DEMO_CLOCK: '1', DEMO_TRIAL_START: '2026-11-15', OWNER_API_TOKEN: TOKEN },
    stdio: srvStdio('server-app-plan-missed-held') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => {
  const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } });
  ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`);
  return r.json();
};
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const days = (a, b) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5);
const HELD = 'לא חוזרות עד שתבדקו ותחדשו אותן', BACK = 'התזכורות הרגילות חזרו';
await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  // ── 1: שני הסדרים מאושרים; A פותח מחלוקת; השעון עובר את החסד
  const custs = (await api('/customers')).filter(c => c.phone && !c.opted_out && !c.disputed && /^0[57]/.test(c.phone));
  const [A, B] = custs;
  ok(A && B, 'אין שני לקוחות עם נייד בדמו');
  for (const c of [A, B]) await post('/conversation/inbound', { channel: 'sms', sender: c.phone, text: 'אפשר לפרוס את זה לתשלומים?' });
  const prop = await api('/plans');
  const pA = prop.find(x => x.customer_id === A.id), pB = prop.find(x => x.customer_id === B.id);
  ok(pA && pB, 'לא נוצרו הצעות פריסה: ' + JSON.stringify(prop));
  for (const x of [pA, pB]) await post(`/plans/${x.id}/approve`);
  await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: 'הסכום לא נכון' });
  const A1 = (await api('/customers')).find(c => c.id === A.id);
  ok(A1.disputed || /^dispute/.test(A1.paused_reason || ''), 'A לא במחלוקת אחרי «הסכום לא נכון»: ' + JSON.stringify(A1));
  const toA = async () => (await api('/outbox')).messages.filter(m => JSON.stringify(m).includes(A.phone.replace(/\D/g, '').slice(1)) && JSON.stringify(m).includes('טרם סומנה')).length;
  const remA0 = await toA();

  const today0 = (await api('/dashboard')).today;
  const due1 = [pA, pB].map(x => x.installments[0].due).sort().pop();
  const adv = await post(`/demo/advance?days=${days(today0, due1) + 8}`);
  ok(adv.trial_active, 'הניסיון של הדמו נגמר — הסבב לא ירוץ: ' + JSON.stringify(adv));
  await api('/plan', { method: 'POST' });

  // ── 2: השרת
  const plans = await api('/plans');
  const sA = plans.find(x => x.id === pA.id), sB = plans.find(x => x.id === pB.id);
  ok(sA.status === 'missed' && sB.status === 'missed', `לא הוחמצו: A ${sA.status} · B ${sB.status}`);
  ok(sA.reminders_held === 'paused', 'השרת: reminders_held של A: ' + sA.reminders_held);
  ok(!('reminders_held' in sB), 'בקרה: B סומן reminders_held=' + sB.reminders_held);
  const cards = (await api('/owner/inbox')).filter(m => m.intent === 'plan_missed');
  const cA = cards.find(m => m.customer_id === A.id), cB = cards.find(m => m.customer_id === B.id);
  ok(cA && cB && cards.length === 2, 'כרטיסי plan_missed: ' + JSON.stringify(cards));
  ok(cA.body.includes(HELD) && !cA.body.includes('חוזרות לאישורכם'), 'גוף הכרטיס של A (מחלוקת): ' + cA.body);
  ok(cB.body.includes('חוזרות לאישורכם') && !cB.body.includes('לא חוזרות'), 'בקרה — גוף הכרטיס של B: ' + cB.body);
  ok(await toA() === remA0, 'יצאה תזכורת גבייה ל-A שבמחלוקת');

  // ── 3: /app/ ב-390px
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
  ok(await rowA.getAttribute('data-held') === 'paused', 'data-held של A');
  ok(hA.includes(HELD) && !hA.includes('חזרו'), 'הלוח מבטיח ל-A (מחלוקת) שהתזכורות חזרו: ' + hA);
  ok(await rowB.getAttribute('data-held') === null && hB.includes(BACK), 'בקרה — הרמז של B: ' + hB);
  const nA = p.locator('[data-testid="notice"][data-intent="plan_missed"]').filter({ hasText: A.name });
  ok(await nA.count() === 1, `כרטיס plan_missed של A במסך: ${await nA.count()}`);
  const nt = await nA.textContent();
  ok(nt.includes(cA.body), 'גוף כרטיס «דורש טיפול» של A שונה מנוסח השרת: ' + nt);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'גלילה רוחבית ב-390px');
  if (out) { await card.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-plan-missed-held-390.png`, fullPage: true }); }
  // ── 3ב: גלולות לפעולה בשורה של A בלבד
  ok(await rowB.getByTestId('plan-held-actions').count() === 0, 'בקרה — גלולות בשורה של B');
  const resA = rowA.getByTestId('plan-act-resume'), audA = rowA.getByTestId('plan-act-audit');
  ok((await resA.textContent()).includes('לחידוש התזכורות') && (await audA.textContent()).includes('יומן הלקוח/ה'), 'נוסח הגלולות');
  ok(await audA.getAttribute('href') === `#/audit?c=${A.id}`, 'קישור היומן: ' + await audA.getAttribute('href'));
  await rowA.scrollIntoViewIfNeeded();
  { const m = await p.evaluate(measure390);
    ok(!m.overflow.length && !m.clipped.length && !m.small.length, '390: ' + JSON.stringify([m.overflow, m.clipped, m.small].map(x => x.slice(0, 3))));
    const { fails } = await scan(p); ok(!fails.length, 'ניגודיות: ' + JSON.stringify(fails.slice(0, 3))); }
  if (out) await rowA.screenshot({ path: `${out}/design-plan-held-actions-app-390-light.png` });
  await resA.click();
  ok(await p.evaluate(id => document.activeElement?.id === `paused-${id}`, A.id), '⏸️ לא הוביל לשורת החידוש של A');

  // ── 4: /ui — אותם רמזים
  const u = await ctx.newPage();
  u.on('pageerror', e => errors.push(`ui pageerror: ${e.message}`));
  u.on('console', m => { if (m.type() === 'error') errors.push(`ui console: ${m.text()}`); });
  await u.goto(base + '/ui');
  const uA = u.locator(`#pl li[data-pid="${pA.id}"] [data-hint]`), uB = u.locator(`#pl li[data-pid="${pB.id}"] [data-hint]`);
  await uA.waitFor();
  ok((await uA.textContent()) === hA, '/ui: הרמז של A שונה מ-/app/: ' + await uA.textContent());
  ok((await uB.textContent()).includes(BACK), '/ui: בקרה — הרמז של B: ' + await uB.textContent());
  // ── 4ב: אותן גלולות ב-/ui (בהיר + כהה); ⏸️ מוביל ל-«↻ חידוש» של A בטבלת החובות
  ok(await u.locator(`#pl li[data-pid="${pB.id}"] [data-testid="ui-plan-held-actions"]`).count() === 0, '/ui: בקרה — גלולות ל-B');
  ok(await u.locator(`#pl li[data-pid="${pA.id}"] [data-testid="ui-plan-audit"]`).getAttribute('href') === `/app/#/audit?c=${A.id}`, '/ui: קישור היומן');
  for (const scheme of ['light', 'dark']) {
    await u.emulateMedia({ colorScheme: scheme });
    const liA = u.locator(`#pl li[data-pid="${pA.id}"]`);
    await liA.scrollIntoViewIfNeeded();
    const { fails } = await scan(u); ok(!fails.length, `/ui ${scheme} ניגודיות: ` + JSON.stringify(fails.slice(0, 3)));
    if (out) await liA.screenshot({ path: `${out}/design-plan-held-actions-ui-${scheme}.png` });
  }
  await u.locator(`#pl li[data-pid="${pA.id}"] [data-testid="ui-plan-resume"]`).click();
  ok(await u.evaluate(id => document.activeElement?.matches(`#debts button.resume[data-cid="${id}"]`), A.id), '/ui: ⏸️ לא הוביל ל-«↻ חידוש» של A');
  await u.close();

  // ── 5: חידוש ⇒ הדגל יורד והרמז חוזר
  await post(`/customers/${A.id}/resume`);
  const A2 = (await api('/customers')).find(c => c.id === A.id);
  ok(!A2.disputed && !A2.paused_reason, 'A עדיין מושהה אחרי «חידוש»: ' + JSON.stringify(A2));
  ok(!('reminders_held' in (await api('/plans')).find(x => x.id === pA.id)), 'הדגל נשאר אחרי החידוש');
  await p.reload();
  await rows.first().waitFor();
  const hA2 = await rowA.getByTestId('plan-hint').textContent();
  ok(hA2.includes(BACK) && await rowA.getAttribute('data-held') === null, 'אחרי חידוש הרמז לא חזר ל«חזרו»: ' + hA2);
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ /app/ + /ui הסדר שהוחמץ (+ גלולות ⏸️/📜 לפעולה, 686→מעצב) ללקוח במחלוקת: כרטיס plan_missed «לא חוזרות» (בקרה: «חוזרות לאישורכם») · שורת ההסדר «לא חוזרות» ולא «חזרו» בשני המסכים · אפס תזכורות ללקוח · חידוש ⇒ הרמז חוזר · 390px · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
