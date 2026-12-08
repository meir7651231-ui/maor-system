// מנהל 669 (STATUS 668 «הבא» 1 · המשך מנהל 613): כרטיס ⌛ «בקשת פריסה לא אושרה בזמן» (plan_proposal_expired) בדפדפן.
// עד היום כוסה רק ב-pytest (test_mgr613). כאן שרת DEMO=1 + DEMO_CLOCK=1 אמיתי, בלי יירוט, 390px:
//  1) לקוח א׳ מבקש פריסה ⇒ הצעה `proposed` + טיוטה ממתינה + השהיה. בעל העסק **לא** מאשר.
//  2) השעון זז עד המועד הראשון שבהצעה ⇒ סבב ⇒ בקרה: ההצעה עדיין חיה, אין כרטיס.
//  3) עוד יום ⇒ סבב ⇒ ההצעה `superseded`, הטיוטה ירדה מהתור, כרטיס ⌛ אחד ב«דורש טיפול שלך» עם הנוסח של השרת
//     ושם הלקוח; הלקוח עדיין מושהה; אפס יציאות.
//  4) הלקוח עונה «מאשר» על ההצעה שפגה ⇒ לא נוצר הסדר חי (לא proposed ולא approved), אפס יציאות.
//  5) «✓ טופל» בלחיצה כפולה ⇒ הכרטיס יורד; ההשהיה **נשארת** (הכרטיס לא משחרר אותה), אפס יציאות.
// דרישה: npm run build. הרצה: node e2e/app-plan-expired.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, checkNoticeActions, trackApi } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8276, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
// DEMO_TRIAL_START: הניסיון (14 יום) לא נגמר באמצע ההזזה — אחרת הסבב לא רץ בכלל
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', DEMO_CLOCK: '1', DEMO_TRIAL_START: '2026-11-15', OWNER_API_TOKEN: TOKEN },
    stdio: srvStdio('server-app-plan-expired') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const days = (a, b) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5);
const outN = async () => (await api('/outbox')).messages.length;
const cards = async () => (await api('/owner/inbox')).filter(m => m.intent === 'plan_proposal_expired');
const planOf = async id => (await api('/plans')).find(x => x.id === id);
const custOf = async id => (await api('/customers')).find(c => c.id === id);
const pendingDrafts = async cid => (await api('/conversation/drafts')).filter(d => d.customer_id === cid && ['pending_approval', 'needs_owner'].includes(d.status));

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  const A = (await api('/customers')).find(c => c.phone && !c.opted_out && !c.disputed && /^0[57]/.test(c.phone));
  ok(A, 'אין לקוח עם נייד בדמו');
  const r = await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: 'אפשר לפרוס את זה לתשלומים?' });
  const pA = (await api('/plans')).find(x => x.customer_id === A.id);
  ok(pA && pA.status === 'proposed', 'לא נוצרה הצעת פריסה: ' + JSON.stringify(r));
  ok((await pendingDrafts(A.id)).length >= 1, 'אין טיוטת הצעה ממתינה');
  ok((await custOf(A.id)).paused_reason, 'הלקוח לא הושהה אחרי בקשת הפריסה');
  const ob0 = await outN();

  // ── 2: המועד הראשון עצמו ⇒ ההצעה עדיין חיה (פגה רק כשהמועד **עבר**)
  const today0 = (await api('/dashboard')).today, due1 = pA.installments[0].due;
  const gap = days(today0, due1);
  ok(gap >= 1, `המועד הראשון (${due1}) לא אחרי היום (${today0})`);
  let adv = await post(`/demo/advance?days=${gap}`);
  ok(adv.trial_active && adv.today === due1, 'הזזת השעון: ' + JSON.stringify(adv));
  await api('/plan', { method: 'POST' });
  ok((await planOf(pA.id)).status === 'proposed' && (await cards()).length === 0, 'בקרה: ההצעה פגה כבר ביום המועד הראשון');

  // ── 3: יום אחרי ⇒ פגה
  adv = await post('/demo/advance?days=1');
  ok(adv.trial_active, 'הניסיון של הדמו נגמר — הסבב לא ירוץ');
  await api('/plan', { method: 'POST' });
  ok((await planOf(pA.id))?.status !== 'proposed', 'ההצעה לא פגה אחרי המועד הראשון: ' + JSON.stringify(await planOf(pA.id)));
  const cs = await cards();
  ok(cs.length === 1 && cs[0].customer_id === A.id, 'ציפינו לכרטיס plan_proposal_expired אחד: ' + JSON.stringify(cs));
  ok(cs[0].body.includes('בוטלה ולא תישלח') && cs[0].body.includes('לא יחזרו מעצמן'), 'נוסח הכרטיס: ' + cs[0].body);
  ok(!cs[0].body.includes(A.phone), 'הכרטיס חושף טלפון');
  ok((await pendingDrafts(A.id)).length === 0, 'טיוטת ההצעה שפגה נשארה בתור לאישור');
  ok((await custOf(A.id)).paused_reason, 'ההשהיה שוחררה אוטומטית');
  ok(await outN() === ob0, 'יצאה הודעה בזמן הפקיעה');

  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage();
  const net = trackApi(p, base);   // מנהל 681 → QA: networkidle אחרי ניווט hash חוזר מיד
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
  const card = p.locator('[data-testid="notice"][data-intent="plan_proposal_expired"]');
  await p.goto(`${base}/app/#/dashboard`);
  await card.first().waitFor();
  ok(await card.count() === 1, `כרטיסי ⌛ במסך: ${await card.count()}`);
  const txt = await card.textContent();
  ok(txt.includes('⌛') && txt.includes('בקשת פריסה לא אושרה בזמן'), 'כותרת הכרטיס: ' + txt);
  ok(txt.includes(cs[0].body), 'גוף הכרטיס במסך שונה מנוסח השרת: ' + txt);
  ok(txt.includes(A.name), 'הכרטיס לא אומר על איזה לקוח מדובר');
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'גלילה רוחבית ב-390px');
  const btn = card.getByTestId('notice-done');
  ok((await btn.boundingBox()).height >= 40, 'יעד «✓ טופל» נמוך מ-40px');
  ok(await checkNoticeActions(p, card, cs[0].customer_id, ok), '⌛: הלקוח עדיין מושהה — חסר קישור לחידוש');
  if (out) { await card.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-plan-expired-390.png`, fullPage: true }); }
  // ההצעה שפגה לא מוצגת כהצעה לאישור
  await p.goto(`${base}/app/#/inbox`);
  // מנהל 681 → QA: ניווט hash ⇒ networkidle חוזר מיד, ו«0 טיוטות» עבר גם לפני שהתיבה נטענה (בדיקה ריקה).
  //   עכשיו: שקט אמיתי ב-API + התיבה מצוירת (רשימה או «אין תשובות») — רק אז סופרים.
  await net.quiet();
  await p.locator('[data-testid="drafts"], :text("אין תשובות שמחכות לך")').first().waitFor();
  ok(await p.getByTestId('drafts').getByText(A.name).count() === 0, 'טיוטת ההצעה שפגה מוצגת ב«תשובות לקוחות»');

  // ── 4: «מאשר» על הצעה שפגה ⇒ אין הסדר חי
  await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: 'מאשר' });
  const live = (await api('/plans')).filter(x => x.customer_id === A.id && ['proposed', 'approved'].includes(x.status));
  ok(live.length === 0, '«מאשר» על הצעה שפגה יצר הסדר חי: ' + JSON.stringify(live));
  ok(await outN() === ob0, '«מאשר» על הצעה שפגה שלח הודעה');

  // ── 5: «✓ טופל» ⇒ הכרטיס יורד, ההשהיה נשארת
  await p.goto(`${base}/app/#/dashboard`);
  await card.first().waitFor();
  await btn.click();
  await card.getByRole('button', { name: 'לחצו שוב לאישור' }).click();
  await p.getByTestId('toast').filter({ hasText: /סומן כטופל/ }).first().waitFor({ timeout: 8000 });
  await card.waitFor({ state: 'detached' });
  ok((await cards()).length === 0, 'הכרטיס לא נסגר בשרת');
  ok((await custOf(A.id)).paused_reason, 'סגירת הכרטיס שחררה את ההשהיה');
  await api('/plan', { method: 'POST' });
  ok((await cards()).length === 0, 'הכרטיס חזר בסבב הבא');
  ok(await outN() === ob0, 'סגירת הכרטיס שלחה הודעה');
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ /app/ כרטיס ⌛ «בקשת פריסה לא אושרה בזמן»: יום המועד הראשון ⇒ עדיין הצעה · יום אחרי ⇒ בוטלה, הטיוטה ירדה, כרטיס אחד בנוסח השרת + שם הלקוח · «מאשר» על הצעה שפגה ⇒ אין הסדר חי · «טופל» ⇒ יורד, ההשהיה נשארת · 0 יציאות · 390px · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
