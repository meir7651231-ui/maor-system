// מנהל 686 («הבא» 1 של 685 — QA; המשך 661/662/669): כרטיס 🛟 «השהיה הוחזרה אחרי שחזור» של **הבטחה**. עד היום
// הנוסח «עצורות עד <מועד ההבטחה> ואז חוזרות לבד» כוסה רק ב-pytest (test_mgr662); בדפדפן נבדק רק הכרטיס הרגיש
// («עד שתשחררו»). כאן שרת אמיתי שעבר שחזור אמיתי: דמו ⇒ גיבוי ⇒ «אשלם ב-20 לחודש» (אחרי הגיבוי) ⇒ restore_backup
// עם יומן ההסרות ⇒ שירות חדש על ה-DB המשוחזר. בלי יירוט, 390px:
//  1) השרת: כרטיס restored_hold_review אחד, «הבטחת תשלום», המועד מההשהיה עצמה (promise:until), «חוזרות לבד»,
//     **בלי** «עד שתשחררו», בלי ציטוט ובלי טלפון; הלקוחה מושהית promise; השליחה עצורה.
//  2) /app/: כרטיס 🛟 בנוסח השרת + שורת «לקוח/ה: שם» + שורת פעולות.
//  3) חידוש השליחה (מתועד) + סבב ⇒ 🛑 יורד, 🛟 נשאר, ההבטחה עדיין מחזיקה.
//  4) «✓ טופל» בלחיצה כפולה ⇒ הכרטיס יורד; ההשהיה נשארת; אפס יציאות לאורך כל המסע.
// דרישה: npm run build. הרצה: node e2e/app-restored-hold-promise.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, tempDir, checkNoticeActions } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8411, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
const TEXT = 'אשלם ב-20 לחודש';
await assertPortFree(PORT);
const PY = `
import sys, uvicorn
from dataclasses import replace
from pathlib import Path
from app.backup import create_backup, restore_backup
from app.db import DB
from app.demo import demo_service_ready
from app.main import create_app
from app.secretbox import SecretBox, generate_key
from app.service import CollectService
tmp = Path(sys.argv[3])
s = demo_service_ready()
s.s = replace(s.s, optout_ledger=str(tmp / "optout.ledger"))
box = SecretBox.from_spec(f"k1:{generate_key()}")
bk = create_backup(s.db.conn, tmp / "b.gbk", box)
c = s.db.one("SELECT id, phone FROM customers WHERE phone LIKE '05%' AND opted_out=0 AND disputed=0 "
             "AND paused_reason IS NULL ORDER BY id LIMIT 1")
s.inbound("sms", c["phone"], sys.argv[4])
s2 = CollectService(s.s, DB(str(restore_backup(bk, tmp / "r.db", box, ledger=s.s.optout_ledger))), gi=s.gi, clock=s.clock)
print(f"restored customer {c['id']}", flush=True)
uvicorn.run(create_app(s2), host="127.0.0.1", port=int(sys.argv[1]), log_level=sys.argv[2])
`;
// יומן ההשהיות (restore_guard.revoke) נקרא מהסביבה: OPTOUT_LEDGER ⇒ <optout>.revocations — מחוץ ל-DB, שורד את השחזור
const TMP = tempDir('gabi-restored-promise-');
const srv = spawnServer('python3', ['-c', PY, String(PORT), srvLogLevel(), TMP, TEXT],
  { cwd: ROOT, env: { ...process.env, OWNER_API_TOKEN: TOKEN, PORT: String(PORT), OPTOUT_LEDGER: `${TMP}/optout.ledger` }, stdio: srvStdio('server-app-restored-hold-promise') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const outN = async () => (await api('/outbox')).messages.length;
const inbox = async intent => (await api('/owner/inbox')).filter(m => m.intent === intent);

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  // ── 1: השרת אחרי השחזור
  ok((await api('/owner/restore-hold')).hold, 'השרת לא עלה במצב «שוחזר»');
  const cs = await inbox('restored_hold_review');
  ok(cs.length === 1 && cs[0].customer_id != null, 'ציפינו לכרטיס restored_hold_review אחד: ' + JSON.stringify(cs));
  const C = (await api('/customers')).find(c => c.id === cs[0].customer_id);
  ok(C && C.paused_reason, 'הלקוחה לא מושהית אחרי השחזור: ' + JSON.stringify(C));
  ok(/^promise:until=\d{4}-\d\d-\d\d/.test(C.paused_reason), 'ההשהיה שהוחזרה אינה הבטחה עם מועד: ' + C.paused_reason);
  const until = C.paused_reason.split(':until=')[1].slice(0, 10), untilDmy = until.split('-').reverse().join('.');
  ok(cs[0].body.includes('הבטחת תשלום') && !cs[0].body.includes(TEXT), 'הכרטיס מצטט את הפנייה / בלי קטגוריה: ' + cs[0].body);
  ok(cs[0].body.includes(`עצורות עד ${untilDmy} (מועד ההבטחה) ואז חוזרות לבד`), 'הכרטיס לא אומר מתי התזכורות חוזרות: ' + cs[0].body);
  ok(!cs[0].body.includes('עד שתשחררו'), 'כרטיס של הבטחה אומר «עד שתשחררו» — היא משתחררת לבד (מנהל 662): ' + cs[0].body);
  ok(until > (await api('/dashboard')).today, 'מועד ההבטחה כבר עבר — התרחיש לא בודק השהיה חיה');
  ok(!cs[0].body.includes(C.phone) && !cs[0].body.includes(C.name), 'גוף הכרטיס נוקב בפרטי הלקוחה (היומן אמור להיות בלי פרטים)');
  const all = JSON.stringify(await api('/owner/inbox'));
  ok(!all.includes(TEXT), 'הפנייה שנכתבה אחרי הגיבוי שרדה את השחזור — התרחיש לא משחזר את FFFFFFF');
  const ob0 = await outN();

  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage();
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
  const card = p.locator('[data-testid="notice"][data-intent="restored_hold_review"]');
  const stop = p.locator('[data-testid="notice"][data-intent="restore_hold"]');

  // ── 2: באנר + כרטיס 🛟 עם שם הלקוחה
  await p.goto(`${base}/app/#/dashboard`);
  await card.first().waitFor();
  await p.getByTestId('restore-hold').waitFor();
  ok(await card.count() === 1 && await stop.count() === 1, `כרטיסים במסך: 🛟 ${await card.count()} · 🛑 ${await stop.count()}`);
  const txt = await card.textContent();
  ok(txt.includes('🛟') && txt.includes('השהיה הוחזרה אחרי שחזור'), 'כותרת הכרטיס: ' + txt);
  ok(txt.includes(cs[0].body), 'גוף הכרטיס במסך שונה מנוסח השרת: ' + txt);
  ok(!txt.includes(TEXT), 'הכרטיס במסך מצטט את הפנייה');
  const who = await card.getByTestId('notice-customer').textContent();
  ok(who.includes(C.name), 'הכרטיס אומר «צרו קשר עם הלקוח/ה» בלי לומר מי: ' + who);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'גלילה רוחבית ב-390px');
  const btn = card.getByTestId('notice-done');
  ok((await btn.boundingBox()).height >= 40, 'יעד «✓ טופל» נמוך מ-40px');
  ok(txt.includes('חוזרות לבד') && txt.includes(untilDmy) && !txt.includes('עד שתשחררו'), 'נוסח ההבטחה במסך: ' + txt);
  await checkNoticeActions(p, card, cs[0].customer_id, ok);
  if (out) { await card.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-restored-hold-promise-390.png`, fullPage: true }); }

  // ── 3: חידוש השליחה ⇒ כרטיס העצירה יורד, 🛟 נשאר
  await post('/owner/restore-hold/release', { note: 'בדקתי הסרות ומחיקות מאז הגיבוי' });
  ok(!(await api('/owner/restore-hold')).hold, 'העצירה לא שוחררה');
  await p.reload();
  await card.first().waitFor();
  ok(await stop.count() === 0 && await p.getByTestId('restore-hold').count() === 0, 'כרטיס/באנר העצירה נשארו אחרי החידוש');
  ok(await card.count() === 1, 'כרטיס 🛟 ירד יחד עם חידוש השליחה');
  await api('/plan', { method: 'POST' });
  ok((await api('/customers')).find(c => c.id === C.id).paused_reason === C.paused_reason, 'חידוש השליחה + סבב שינו את השהיית ההבטחה לפני המועד');

  // ── 4: «✓ טופל» ⇒ יורד, ההשהיה נשארת
  await btn.click();
  await card.getByRole('button', { name: 'לחצו שוב לאישור' }).click();
  await p.getByTestId('toast').filter({ hasText: /סומן כטופל/ }).first().waitFor({ timeout: 8000 });
  await card.waitFor({ state: 'detached' });
  ok((await inbox('restored_hold_review')).length === 0, 'הכרטיס לא נסגר בשרת');
  ok((await api('/customers')).find(c => c.id === C.id).paused_reason === C.paused_reason, 'סגירת הכרטיס שחררה את השהיית ההבטחה');
  ok(await outN() === ob0, `יצאו ${await outN() - ob0} הודעות במסע`);
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ /app/ כרטיס 🛟 של הבטחה אחרי שחזור: «הבטחת תשלום» · «עצורות עד ' + untilDmy + ' ואז חוזרות לבד», בלי «עד שתשחררו» · בלי ציטוט/טלפון · שורת «לקוח/ה» · חידוש השליחה ⇒ 🛑 יורד, 🛟 נשאר · «טופל» ⇒ יורד, ההבטחה מחזיקה · 0 יציאות · 390px · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
