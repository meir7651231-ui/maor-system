// מנהל 652 (QA · «הבא» (2) של 650/651): תיבת «⚠ הלקוח בהשהיה» (`draft-confirm-pause`, מנהל 622) מקצה לקצה.
// עד היום נבדקה רק ביחידה (pytest + lib.check) — אף ריצה לא הוכיחה שהדפדפן נועל את «אשר ושלח», שהשרת דוחה עקיפה,
// ושאחרי סימון התיבה התשובה באמת יוצאת. שרת DEMO=1 אמיתי (dry-run), בלי יירוט, 390px:
//  1) לקוח כותב «אני במחלוקת על החשבונית» (⇒ השהיה) ואז «איך אפשר לשלם?» ⇒ טיוטה עם קישור תשלום + pause_check.
//  2) השרת: אישור בלי confirm_pause ⇒ 4xx, כלום לא יצא.
//  3) דפדפן: בכרטיס תג ⚠ בהשהיה + תיבת האישור (במקום הערת ההשהיה הכללית); «אשר ושלח» כבוי עד הסימון;
//     טיוטת המחלוקת עצמה (בלי גבייה) — בלי תיבה.
//  4) עריכה לנוסח עם סכום בלי סימון ⇒ הכפתור נפתח (נוסח ערוך) אבל השרת דוחה ⇒ «לא נשלח: …» בעברית, כלום לא יצא.
//  5) חזרה לנוסח המקורי + סימון ⇒ «אשר ושלח» ⇒ הכרטיס יורד, השרת sent_dry_run, היומן היוצא גדל באחת.
//  בלי גלילה רוחבית · 0 שגיאות קונסולה (חוץ מה-4xx המכוון).
// הרצה: node e2e/app-draft-confirm-pause.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8273, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN },
    stdio: srvStdio('server-app-draft-confirm-pause') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const raw = (p, o = {}) => fetch(base + p, { ...o, headers: { ...H, 'Content-Type': 'application/json', ...(o.headers || {}) } });
const api = async (p, o = {}) => { const r = await raw(p, o); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', body: JSON.stringify(body ?? {}) });
const outboxLen = async () => (await api('/outbox')).messages.length;

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  const cust = (await api('/customers')).find(c => c.phone && !c.opted_out);
  ok(cust, 'אין לקוח עם טלפון בדמו');
  const d1 = await post('/conversation/inbound', { channel: 'sms', sender: cust.phone, text: 'אני במחלוקת על החשבונית הזו, היא לא נכונה' });
  ok(d1.intent === 'dispute' && d1.draft_id, 'המחלוקת לא זוהתה: ' + JSON.stringify(d1));
  const r = await post('/conversation/inbound', { channel: 'sms', sender: cust.phone, text: 'איך אפשר לשלם?' });
  ok(r.draft_id && (r.tags || []).includes('hard_pause_money'), 'טיוטת גבייה בלי סימון השהיה: ' + JSON.stringify(r));
  const listed = (await api('/conversation/drafts')).find(d => d.id === r.draft_id);
  ok(listed && /מחלוקת/.test(listed.pause_check || ''), 'pause_check חסר בתור: ' + JSON.stringify(listed));
  ok(/https?:\/\//.test(listed.body), 'הטיוטה בלי קישור תשלום — הבדיקה לא בודקת את מה שצריך: ' + listed.body);

  // 2) השרת לבדו: בלי confirm_pause ⇒ נדחה, כלום לא יצא
  const ob0 = await outboxLen();
  const bypass = await raw(`/conversation/drafts/${r.draft_id}/approve`, { method: 'POST', body: '{}' });
  ok(bypass.status >= 400 && bypass.status < 500, `אישור בלי confirm_pause לא נדחה: ${bypass.status}`);
  ok(/confirm_pause/.test(await bypass.text()), 'הדחייה לא מסבירה confirm_pause');
  ok(await outboxLen() === ob0, 'משהו יצא אחרי אישור שנדחה');

  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage();
  let expect4xx = 0, expectConsole4xx = 0;   // הדחייה המכוונת: תגובה + שורת «Failed to load resource» אחת
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() !== 'error') return; if (expectConsole4xx && /status of 4\d\d/.test(m.text())) { expectConsole4xx--; return; } errors.push(`console: ${m.text()}`); });
  p.on('response', x => {
    if (x.status() < 400) return;
    if (expect4xx && x.status() < 500 && x.url().includes(`/conversation/drafts/${r.draft_id}/approve`)) { expect4xx--; return; }
    errors.push(`${x.status()} ${x.url()}`);
  });
  await p.goto(`${base}/app/#/inbox`);

  // 3) הכרטיס: תג + תיבה, הכפתור כבוי; טיוטת המחלוקת בלי תיבה
  const card = p.getByTestId(`draft-${r.draft_id}`);
  await card.waitFor();
  const box = card.getByTestId('draft-confirm-pause');
  await box.waitFor();
  ok((await box.textContent()).includes('מחלוקת'), 'התיבה בלי סוג ההשהיה');
  ok(await card.getByTestId('draft-customer-pause').count() === 0, 'גם הערת ההשהיה הכללית וגם התיבה — כפילות');
  ok(await card.getByTestId('draft-tag-hard_pause_money').count() === 1, 'אין תג ⚠ בהשהיה בראש הכרטיס (cardTags.PAUSE_TAG)');
  const send = card.getByRole('button', { name: 'אשר ושלח' });
  ok(await send.isDisabled(), '«אשר ושלח» פתוח לפני סימון התיבה');
  ok(await p.getByTestId(`draft-${d1.draft_id}`).getByTestId('draft-confirm-pause').count() === 0,
    'תיבת השהיה על טיוטת המחלוקת עצמה (אין בה גבייה)');
  if (out) await p.screenshot({ path: `${out}/app-draft-confirm-pause-390.png`, fullPage: true });

  // 4) עריכה עם סכום, בלי סימון ⇒ השרת דוחה, השגיאה בעברית בכרטיס
  const ta = card.locator('textarea');
  await ta.fill('היתרה 1,200 ש״ח, אפשר לשלם בהעברה');
  ok(await send.isEnabled(), 'נוסח ערוך — הכפתור אמור להיפתח (השרת מכריע)');
  expect4xx = 1; expectConsole4xx = 1;
  await send.click();
  const alert = card.getByRole('alert');
  await alert.waitFor();
  const at = await alert.textContent();
  ok(/^לא נשלח/.test(at.trim()) && /השהיה/.test(at), 'הודעת הדחייה: ' + at);
  ok(await outboxLen() === ob0, 'נוסח עם סכום יצא בלי אישור השהיה');
  ok((await api('/conversation/drafts')).some(d => d.id === r.draft_id), 'הטיוטה ירדה מהתור אחרי דחייה');

  // 5) חזרה למקור + סימון ⇒ נשלח
  await ta.fill(listed.body);
  ok(await send.isDisabled(), 'אחרי חזרה לנוסח המקורי הכפתור לא ננעל שוב');
  await box.locator('input[type=checkbox]').check();
  ok(await send.isEnabled(), 'הסימון לא פתח את «אשר ושלח»');
  await send.click();
  await p.getByTestId('toast').first().waitFor();
  await card.waitFor({ state: 'detached' });
  const sent = (await api('/conversation/drafts?status=sent_dry_run')).find(d => d.id === r.draft_id)
    ?? (await api('/conversation/drafts?status=sent')).find(d => d.id === r.draft_id);
  ok(sent, 'השרת לא רשם שליחה');
  ok(await outboxLen() === ob0 + 1, 'היומן היוצא לא גדל באחת');
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'גלילה רוחבית ב-390px');
  ok(expect4xx === 0, 'הדחייה המכוונת לא נצפתה בדפדפן');
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ /app/ תיבת «⚠ הלקוח בהשהיה»: השרת דוחה בלי confirm_pause · «אשר ושלח» כבוי עד סימון · נוסח ערוך עם סכום ⇒ «לא נשלח» בעברית · סימון ⇒ נשלח (dry-run) +1 ביומן · טיוטת המחלוקת בלי תיבה · 390px · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
