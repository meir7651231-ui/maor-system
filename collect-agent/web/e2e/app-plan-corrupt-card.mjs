// מנהל 675 (STATUS 674 «הבא» 1 · המשך מנהל 610/612/628): כרטיס 🧩 «נתוני הסדר תשלומים נפגמו» (plan_corrupt) בדפדפן.
// עד היום הכרטיס כוסה רק ב-pytest (test_mgr610/612/628); app-plans-corrupt.mjs בודק את **לפני הסבב** (תשובת /plans
// מיורטת). כאן שרת אמיתי על DB שבאמת נפגם (`plans.installments` = זבל), בלי יירוט, 390px:
//  0) לקוח א׳ ביקש פריסה ובעל העסק אישר (approved); לקוח ב׳ במחלוקת ובעל העסק הציע לו הסדר (proposed). שני הלוחות נפגמו.
//  1) בקרה: לפני הסבב אין כרטיס, שני ההסדרים חיים, שני הלקוחות מושהים.
//  2) סבב (POST /plan) ⇒ שני ההסדרים superseded; כרטיס אחד לכל הסדר, בלי טלפון; א׳: ההשהיה שוחררה והגוף אומר
//     «חוזרות לאישורכם»; ב׳: המחלוקת **נשארת** והגוף אומר «לא חוזרות עד שתבדקו»; אפס יציאות.
//  3) /app/: שני כרטיסי 🧩 בנוסח השרת; **הכותרת לא סותרת את הגוף** (מנהל 675: הכותרת הבטיחה «התזכורות חוזרות
//     לאישורכם» גם ללקוח במחלוקת); בלי גלילה רוחבית, יעד «✓ טופל» ≥40px; ההסדר שבוטל לא מוצג כהסדר חי.
//  4) «מאשר» מלקוח א׳ על ההסדר שבוטל ⇒ אין הסדר חי, אפס יציאות.
//  5) «✓ טופל» בלחיצה כפולה על שני הכרטיסים ⇒ יורדים, לא חוזרים בסבב הבא; המחלוקת של ב׳ נשארת; אפס יציאות.
// דרישה: npm run build. הרצה: node e2e/app-plan-corrupt-card.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, checkNoticeActions } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8405, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
// שירות הדמו (מסד בזיכרון, נתונים בדויים, dry-run) נבנה בתהליך כדי שאפשר יהיה לפגום את הלוח השמור עצמו.
const PY = `
import sys, uvicorn
from dataclasses import replace
from datetime import timedelta
from app.demo import demo_service_ready
from app.main import create_app
s = demo_service_ready()
s.s = replace(s.s, trial_start=(s.clock().date() - timedelta(days=5)).isoformat())
a, b = s.db.q("SELECT id, phone FROM customers c WHERE phone LIKE '05%' AND opted_out=0 AND disputed=0 "
              "AND paused_reason IS NULL AND EXISTS(SELECT 1 FROM invoices i WHERE i.customer_id=c.id "
              "AND i.status='open' AND i.currency='ILS') ORDER BY id LIMIT 2")
pa = s.inbound("sms", a["phone"], "אפשר לפרוס את זה לתשלומים?")["plan_id"]
s.approve_plan(pa)
s.inbound("sms", b["phone"], "אני לא חייב כלום, זו טעות")
pb = s.propose_plan(b["id"], 3)
assert pa and pb, (pa, pb)
s.db.x("UPDATE plans SET installments='{not json' WHERE id IN (?,?)", (pa, pb))
print(f"corrupt plans {pa} {pb}", flush=True)
uvicorn.run(create_app(s), host="127.0.0.1", port=int(sys.argv[1]), log_level=sys.argv[2])
`;
const srv = spawnServer('python3', ['-c', PY, String(PORT), srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, OWNER_API_TOKEN: TOKEN, PORT: String(PORT) }, stdio: srvStdio('server-app-plan-corrupt-card') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const outN = async () => (await api('/outbox')).messages.length;
const cards = async () => (await api('/owner/inbox')).filter(m => m.intent === 'plan_corrupt');
const custOf = async id => (await api('/customers')).find(c => c.id === id);
const live = async () => (await api('/plans')).filter(x => ['proposed', 'approved'].includes(x.status));

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  // ── 1: בקרה — לפני הסבב
  const before = await live();
  const pA = before.find(x => x.status === 'approved'), pB = before.find(x => x.status === 'proposed');
  ok(before.length === 2 && pA && pB && pA.corrupt && pB.corrupt, 'בקרה: ציפינו לשני הסדרים חיים ופגומים: ' + JSON.stringify(before));
  ok((await cards()).length === 0, 'בקרה: כרטיס plan_corrupt לפני הסבב');
  const A0 = await custOf(pA.customer_id), B0 = await custOf(pB.customer_id);
  ok(A0.paused_reason && B0.disputed, 'בקרה: א׳ לא מושהה / ב׳ לא במחלוקת');
  const ob0 = await outN();

  // ── 2: הסבב
  await api('/plan', { method: 'POST' });
  ok((await live()).length === 0, 'הסדר פגום נשאר חי אחרי הסבב: ' + JSON.stringify(await live()));
  const cs = await cards();
  const cA = cs.find(c => c.customer_id === A0.id), cB = cs.find(c => c.customer_id === B0.id);
  ok(cs.length === 2 && cA && cB, 'ציפינו לכרטיס plan_corrupt אחד לכל הסדר: ' + JSON.stringify(cs));
  ok(cA.body.includes(A0.name) && cA.body.includes('נתוני הסדר התשלומים') && cA.body.includes('חוזרות לאישורכם'), 'נוסח כרטיס א׳: ' + cA.body);
  ok(cB.body.includes(B0.name) && cB.body.includes('נתוני הצעת הסדר התשלומים') && cB.body.includes('לא חוזרות עד שתבדקו'), 'נוסח כרטיס ב׳: ' + cB.body);
  ok(!cB.body.includes('חוזרות לאישורכם'), 'כרטיס ב׳ (מחלוקת) מבטיח שהתזכורות חוזרות: ' + cB.body);
  for (const [c, cu] of [[cA, A0], [cB, B0]]) ok(!c.body.includes(cu.phone) && !/\d{3}-?\d{7}/.test(c.body), 'הכרטיס חושף טלפון: ' + c.body);
  ok(!(await custOf(A0.id)).paused_reason, 'השהיית ההסדר של א׳ לא שוחררה');
  const B1 = await custOf(B0.id);
  ok(B1.disputed && B1.paused_reason, 'המחלוקת של ב׳ שוחררה עם ביטול ההסדר');
  ok(await outN() === ob0, 'יצאה הודעה בזמן ביטול ההסדר הפגום');

  // ── 3: /app/ ב-390px
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage();
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
  const card = p.locator('[data-testid="notice"][data-intent="plan_corrupt"]');
  await p.goto(`${base}/app/#/dashboard`);
  await card.first().waitFor();
  ok(await card.count() === 2, `כרטיסי 🧩 במסך: ${await card.count()}`);
  for (const [c, name] of [[cA, A0.name], [cB, B0.name]]) {
    const el = card.filter({ hasText: name });
    ok(await el.count() === 1, `אין כרטיס אחד בדיוק ל-${name}`);
    const txt = await el.textContent();
    ok(txt.includes('🧩') && txt.includes('נתוני הסדר תשלומים נפגמו'), 'כותרת הכרטיס: ' + txt);
    ok(txt.includes(c.body), 'גוף הכרטיס במסך שונה מנוסח השרת: ' + txt);
    ok(!/undefined|NaN|null/.test(txt), 'טקסט שבור בכרטיס: ' + txt);
    ok((await el.getByTestId('notice-done').boundingBox()).height >= 40, 'יעד «✓ טופל» נמוך מ-40px');
  }
  // הכותרת לא מבטיחה מה שהגוף שולל (לקוח במחלוקת: התזכורות לא חוזרות)
  const tB = await card.filter({ hasText: B0.name }).textContent();
  ok(!tB.includes('חוזרות לאישורכם'), 'כרטיס הלקוח שבמחלוקת אומר «חוזרות לאישורכם» (כותרת סותרת גוף): ' + tB);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'גלילה רוחבית ב-390px');
  ok(await p.locator('[data-testid="plan-offer"]').count() === 0, 'ההצעה שבוטלה עדיין מוצגת כהצעה לאישור');
  const plansTxt = await p.getByTestId('plans').count() ? await p.getByTestId('plans').textContent() : '';
  ok(!/פעיל/.test(plansTxt) || !plansTxt.includes(A0.name), 'ההסדר שבוטל מוצג כ«פעיל»: ' + plansTxt);
  { let withResume = 0;   // אחד שוחרר (קישור יומן בלבד), אחד נשאר במחלוקת (גם חידוש)
    for (const c of cs) withResume += await checkNoticeActions(p, card.filter({ hasText: c.body.slice(0, 40) }), c.customer_id, ok) ? 1 : 0;
    ok(withResume >= 1 && withResume < cs.length, `🧩: קישורי חידוש ${withResume}/${cs.length} — צפוי רק ללקוח שנשאר מושהה`); }
  if (out) { await card.first().scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-plan-corrupt-card-390.png`, fullPage: true }); }

  // ── 4: «מאשר» על ההסדר שבוטל ⇒ אין הסדר חי
  await post('/conversation/inbound', { channel: 'sms', sender: A0.phone, text: 'מאשר' });
  ok((await live()).length === 0, '«מאשר» על הסדר שבוטל יצר הסדר חי: ' + JSON.stringify(await live()));
  ok(await outN() === ob0, '«מאשר» על הסדר שבוטל שלח הודעה');

  // ── 5: «✓ טופל» ⇒ יורד ולא חוזר
  await p.goto(`${base}/app/#/dashboard`);
  await card.first().waitFor();
  for (let left = 2; left > 0; left--) {
    const el = card.first();
    await el.getByTestId('notice-done').click();
    await el.getByRole('button', { name: 'לחצו שוב לאישור' }).click();
    await p.waitForFunction(n => document.querySelectorAll('[data-testid="notice"][data-intent="plan_corrupt"]').length === n, left - 1, { timeout: 8000 });
  }
  ok((await cards()).length === 0, 'הכרטיסים לא נסגרו בשרת');
  await api('/plan', { method: 'POST' });
  ok((await cards()).length === 0, 'כרטיס plan_corrupt חזר בסבב הבא');
  ok((await live()).length === 0, 'הסדר חי אחרי הסבב השני');
  const B2 = await custOf(B0.id);
  ok(B2.disputed && B2.paused_reason, 'סגירת הכרטיס / הסבב שחררו את המחלוקת של ב׳');
  ok(await outN() === ob0, 'יצאה הודעה אחרי סגירת הכרטיסים');
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ /app/ כרטיס 🧩 «נתוני הסדר תשלומים נפגמו»: לוח שמור פגום ⇒ סבב ⇒ ההסדר בוטל, כרטיס לכל הסדר בנוסח השרת בלי טלפון · השהיית ההסדר שוחררה, מחלוקת נשארה והכותרת לא סותרת את הגוף · «מאשר» ⇒ אין הסדר חי · «טופל» ⇒ לא חוזר · אפס יציאות · 390px');
} finally { await b.close(); srv.kill(); }
