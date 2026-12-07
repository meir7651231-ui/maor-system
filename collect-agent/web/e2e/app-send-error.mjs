// מנהל 667 (STATUS 666 «הבא» 1 · המשך מבקר 422 EEEEEEE / 430 OOOOOOO): כרטיס «תשובה לא נשלחה» (send_error) בדפדפן.
// עד היום כוסה רק ב-pytest — בשרת DEMO (dry-run) שליחה לעולם לא נכשלת. עכשיו: `POST /demo/provider-down` (DEMO_FAULT=1).
// שרת DEMO=1 אמיתי, בלי יירוט, 390px:
//  1) לקוח א׳ שואל איך משלמים ⇒ הספק נופל ⇒ אישור נכשל ⇒ כרטיס עם «🔁 שלח שוב» (בלי שורת חסימה).
//  2) «שלח שוב» כשהספק עדיין למטה ⇒ טוסט «עדיין לא נשלחה», כרטיס אחד נשאר, היומן היוצא לא גדל.
//  3) הספק חוזר, הלקוח כותב שוב («כבר העברתי») ⇒ הכרטיס מציג את הסבר השרת **במקום** הכפתור + «הבנתי — טופל»;
//     סגירה בלחיצה כפולה ⇒ הכרטיס יורד, הטיוטה נשארת rejected, שום דבר לא יצא.
//  4) לקוח ב׳: אותו כשל ⇒ הספק חוזר ⇒ «שלח שוב» בלחיצה כפולה ⇒ «התשובה נשלחה שוב», הודעה אחת ביומן, הכרטיס יורד.
// הרצה: node e2e/app-send-error.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8275, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', DEMO_FAULT: '1', OWNER_API_TOKEN: TOKEN },
    stdio: srvStdio('server-app-send-error') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const down = v => api(`/demo/provider-down?down=${v}`, { method: 'POST' });
const outN = async () => (await api('/outbox')).messages.length;
const errCards = async () => (await api('/owner/inbox')).filter(m => m.intent === 'send_error');

// שאלה «איך משלמים» ⇒ טיוטה ⇒ הספק למטה ⇒ אישור נכשל ⇒ כרטיס send_error על הטיוטה
async function failedReply(cust) {
  const r = await post('/conversation/inbound', { channel: 'sms', sender: cust.phone, text: 'איך אפשר לשלם?' });
  ok(r.draft_id && !r.auto_sent, 'אין טיוטה לאישור: ' + JSON.stringify(r));
  await down(1);
  const a = await post(`/conversation/drafts/${r.draft_id}/approve`);
  ok(a.status === 'rejected', 'האישור לא נכשל בשליחה: ' + JSON.stringify(a));
  const card = (await errCards()).find(c => c.message_id === `senderr-draft:${r.draft_id}`);
  ok(card && card.resend_blocked === undefined, 'אין כרטיס send_error נקי: ' + JSON.stringify(card));
  return r.draft_id;
}

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  const [A, B] = (await api('/customers')).filter(c => c.phone && !c.opted_out && !c.disputed && /^0[57]/.test(c.phone));
  ok(A && B, 'אין שני לקוחות עם נייד בדמו');
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage();
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
  const card = p.locator('[data-testid="notice"][data-intent="send_error"]');
  const toast = p.getByTestId('toast');
  const toastSays = async (re) => { await toast.filter({ hasText: re }).first().waitFor({ timeout: 8000 })
    .catch(async () => { throw new Error(`טוסט (ציפינו ל-${re}): ` + (await toast.allTextContents()).join(' | ')); }); };
  const open = async () => { await p.goto(`${base}/app/#/dashboard`); await p.reload(); await card.first().waitFor(); };

  // ── 1+2: הכרטיס עם «שלח שוב»; הספק עדיין למטה ⇒ נכשל שוב, שום דבר לא יוצא
  const dA = await failedReply(A);
  const ob0 = await outN();
  await open();
  ok(await card.count() === 1, 'ציפינו לכרטיס send_error אחד');
  ok(await card.getByTestId('notice-resend-blocked').count() === 0, 'שורת חסימה בלי סיבה');
  ok((await card.textContent()).includes('כשהתקלה תיפתר'), 'כרטיס לא חסום איבד את רמז ה«שלח שוב»');
  await card.getByTestId('notice-resend').click();
  await card.getByRole('button', { name: 'לחצו שוב לאישור' }).click();
  await toastSays(/עדיין לא נשלחה/);
  ok(await outN() === ob0, 'יצאה הודעה בזמן שהספק למטה');
  ok((await errCards()).length === 1, 'אחרי כשל חוזר צריך להישאר כרטיס אחד פתוח');
  await card.getByTestId('notice-resend').waitFor();

  // ── 3: הספק חזר, הלקוח כתב שוב ⇒ הסבר במקום כפתור
  await down(0);
  await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: 'עזבו, בעלי כבר העביר בהעברה בנקאית אתמול' });
  const srvCard = (await errCards()).find(c => c.message_id === `senderr-draft:${dA}`);
  ok(srvCard?.resend_blocked?.includes('הודעה חדשה'), 'השרת לא חסם: ' + JSON.stringify(srvCard));
  const ob1 = await outN();
  await open();
  const blocked = card.getByTestId('notice-resend-blocked');
  await blocked.waitFor();
  ok((await blocked.textContent()).trim() === srvCard.resend_blocked, 'ההסבר במסך שונה מנוסח השרת: ' + await blocked.textContent());
  ok(await card.getByTestId('notice-resend').count() === 0, 'כפתור «שלח שוב» מוצג למרות החסימה');
  // מנהל 668: גם גוף הכרטיס לא מבטיח «🔁 שלח שוב» כשהכפתור איננו
  ok(!srvCard.body.includes('🔁') && !(await card.textContent()).includes('🔁'), 'הכרטיס החסום עדיין מבטיח «🔁 שלח שוב»: ' + await card.textContent());
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'גלילה רוחבית ב-390px');
  if (out) await p.screenshot({ path: `${out}/app-send-error-blocked-390.png`, fullPage: true });
  await card.getByRole('button', { name: 'הבנתי — טופל' }).click();
  await card.getByRole('button', { name: 'לחצו שוב לאישור' }).click();
  await toastSays(/סומן כטופל/);
  await card.waitFor({ state: 'detached' });
  ok((await errCards()).length === 0, 'הכרטיס לא נסגר בשרת');
  ok(await outN() === ob1, 'סגירת הכרטיס שלחה הודעה');

  // ── 4: לקוח ב׳ — הספק חוזר ⇒ «שלח שוב» שולח פעם אחת
  const dB = await failedReply(B);
  await down(0);
  const ob2 = await outN();
  await open();
  ok(await card.count() === 1 && await card.getByTestId('notice-resend-blocked').count() === 0, 'כרטיס ב׳ לא נקי');
  await card.getByTestId('notice-resend').click();
  await card.getByRole('button', { name: 'לחצו שוב לאישור' }).click();
  await toastSays(/התשובה נשלחה שוב/);
  await card.waitFor({ state: 'detached' });
  ok(await outN() === ob2 + 1, `ציפינו להודעה אחת ביומן היוצא, יצאו ${await outN() - ob2}`);
  ok((await errCards()).length === 0, 'כרטיס הכשל נשאר אחרי שליחה מוצלחת');
  ok(dA !== dB, 'אותה טיוטה לשני הלקוחות');
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ /app/ כרטיס «תשובה לא נשלחה»: שלח שוב בזמן תקלה ⇒ «עדיין לא נשלחה», 0 יציאות · הלקוח כתב שוב ⇒ הסבר השרת במקום הכפתור + «הבנתי — טופל» · הספק חזר ⇒ «נשלחה שוב», יציאה אחת · 390px · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
