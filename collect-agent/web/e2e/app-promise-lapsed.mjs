// גבייה עיצוב 20.12 (מבקר 333 — חלק העיצוב בלבד): הבטחה שנשברה. שרת DEMO=1 + DEMO_CLOCK=1 אמיתי, בלי יירוט:
//  1) לקוח/ה עם נייד כותב/ת «אשלם ביום חמישי» (12.11) ⇒ השהיה עד 13.11. השעון זז 8 ימים ⇒ סבב ⇒ ההשהיה פגה (pause_expired)
//     והתזכורת הבאה בתור. השרת: promise_lapsed=2026-11-13 רק בתזכורת שלה/ו (summary + list), ונוסח ללקוח = נוסח 333 המאושר («ציינת שתוכל/י לשלם עד … — רק מוודאים שהכול בסדר»), רק אצלה/ו.
//     22.12 (741/743): התאריך שנאמר (promise_said=12.11) — לא סוף ההשהיה — גם ללקוח וגם לבעלים, באותו יום.
//  2) /app/ (390 בהיר, דסקטופ): צ׳יפ 💔 בשורת התור + הערה בתצוגה המקדימה לפני האישור; AA, ≥44px, בלי גלישה.
//  3) /ui: אותו נוסח (NT.lapsed) — שורה בכרטיס התור + הערה בלוח התצוגה.
//  אפס יציאות לאורך כל המסע (לא מאשרים כלום).
// דרישה: npm run build. הרצה: node e2e/app-promise-lapsed.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8451, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', DEMO_CLOCK: '1', DEMO_TRIAL_START: '2026-11-15', OWNER_API_TOKEN: TOKEN },
    stdio: srvStdio('server-app-promise-lapsed') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const outN = async () => (await api('/outbox')).messages.length;

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
const check = async (p, tag, mobile) => {
  if (mobile) {
    const m = await p.evaluate(measure390);
    ok(m.pageScroll <= 0 && !m.overflow.length, `${tag}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
    ok(!m.clipped.length, `${tag}: חיתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
    ok(!m.small.length, `${tag}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
  } else ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${tag}: גלילה רוחבית`);
  const { fails } = await scan(p);
  ok(!fails.length, `${tag}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
};
try {
  // ── 1: השרת
  const A = (await api('/customers')).find(c => c.phone && !c.opted_out && !c.disputed && !c.paused_reason && /^05/.test(c.phone));
  ok(A, 'אין לקוח עם נייד בדמו');
  // כמו במציאות: יוצאת תזכורת, והלקוח/ה עונה «אשלם ביום חמישי» (האות רק על חוב שכבר קיבל תזכורת — QA c72b7dc5)
  const pend = (await api('/reminders?status=pending_approval&view=list')).find(x => x.customer_name === A.name && !x.block_reason);
  ok(pend, 'אין לקוח/ה תזכורת ממתינה לאישור בדמו');
  await post(`/reminders/${pend.id}/approve`);
  await api('/dispatch', { method: 'POST' });
  ok((await api('/reminders?view=list')).find(x => x.id === pend.id)?.status?.startsWith('sent'), 'התזכורת לא יצאה');
  const r = await post('/conversation/inbound', { channel: 'sms', sender: A.phone, text: 'אשלם ביום חמישי' });
  ok(r.intent === 'promise' && r.pause_until === '2026-11-13', 'ההבטחה לא נרשמה: ' + JSON.stringify(r));
  const ob0 = await outN();
  const adv = await post('/demo/advance?days=8');
  ok(adv.trial_active && adv.today === '2026-11-16', 'הזזת השעון: ' + JSON.stringify(adv));
  await api('/plan', { method: 'POST' });
  ok(!(await api('/customers')).find(c => c.id === A.id).paused_reason, 'ההשהיה לא פגה אחרי המועד');
  const rows = {};
  for (const view of ['summary', 'list']) rows[view] = await api(`/reminders?status=pending_approval&view=${view}`);
  const mine = rows.summary.filter(x => x.promise_lapsed);
  ok(mine.length === 1 && mine[0].promise_lapsed === '2026-11-13' && mine[0].promise_said === '2026-11-12', 'summary: ' + JSON.stringify(mine));
  const rid = mine[0].id;
  ok(rows.list.filter(x => x.promise_lapsed).map(x => x.id).join() === String(rid), 'list: הסימון לא באותה תזכורת');
  ok(rows.summary.length > 1, 'בקרה: אין תזכורות אחרות בתור — אי אפשר להוכיח שהסימון רק אצל הלקוח/ה');
  const pv = await api(`/reminders/${rid}/preview`);
  // Grok 22.12: הנוסח ללקוח אחרי הבטחה שפגה הוכרע והוטמע (18858748) — מנומס, עם התאריך, בלי האשמה
  const LAPSED_TXT = 'ציינת שתוכל/י לשלם עד 12.11 — רק מוודאים שהכול בסדר';   // התאריך שנאמר, לא סוף ההשהיה
  const sms = (pv.messages ?? []).find(m => m.channel === 'sms');
  ok(sms && sms.body.includes(LAPSED_TXT), 'SMS ללקוח בלי נוסח 333 המאושר: ' + JSON.stringify(pv.messages));
  for (const m of pv.messages) ok(!/הבטחת|הפרת|לא עמדת|לא שילמת|חוב/.test(m.body), `נוסח מאשים ב-${m.channel}: ${m.body}`);
  // רק בתזכורת של מי שהבטיח/ה — לא בשאר התור
  for (const x of rows.summary.filter(r => r.id !== rid)) {
    const o = await api(`/reminders/${x.id}/preview`);
    ok(!JSON.stringify(o.messages ?? []).includes('ציינת שתוכל/י לשלם'), `נוסח 333 דלף לתזכורת ${x.id}`);
  }

  // ── 2: /app/
  let i = 0;
  // Grok 21.12 (QA c72b7dc5): ל-/app אין מצב כהה (MVP בהיר-בלבד) ⇒ /app רק בבהיר; ב-/ui הכהה אמיתי ונשאר
  for (const [w, h, scheme, tag] of [[390, 844, 'light', '390-light'], [1366, 900, 'light', 'desktop']]) {
    i++;
    const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
    await p.goto(`${base}/app/#/dashboard`);
    await p.getByTestId('queue-find').waitFor();
    await p.getByTestId('queue-find').fill(A.name);
    const chip = p.getByTestId('queue-promise-lapsed');
    await chip.first().waitFor();
    ok(await chip.count() === 1, `${tag}: צ׳יפים במסך: ${await chip.count()}`);
    ok((await chip.textContent()).includes('💔 הבטיח/ה לשלם עד 12.11 — עבר בלי תשלום'), `${tag}: נוסח הצ׳יפ: ${await chip.textContent()}`);
    await p.getByTestId('queue-find').fill('');
    ok(await chip.count() === 1, `${tag}: הסימון הופיע ביותר משורה אחת`);
    await p.getByTestId('queue-find').fill(A.name);
    const row = p.locator('li', { has: chip });
    await check(p, `${tag} תור`, w === 390);
    if (out) await row.screenshot({ path: `${out}/design-promise-lapsed-queue-${tag}.png` });
    await row.getByRole('button', { name: 'תצוגה ואישור' }).click();
    const note = p.getByTestId('mp-promise-lapsed');
    await note.waitFor();
    const nt = await note.textContent();
    ok(nt.includes('עד 12.11') && !nt.includes('13.11') && nt.includes('מזכירה בנימוס את המועד שציין/ה'), `${tag}: נוסח ההערה: ${nt}`);
    await p.waitForFunction(() => !document.querySelector('[role="dialog"][aria-busy="true"]'));
    await check(p, `${tag} תצוגה`, w === 390);
    if (out) await p.getByRole('dialog').screenshot({ path: `${out}/design-promise-lapsed-preview-${tag}.png` });
    await ctx.close();
  }

  // ── 3: /ui
  {
    const ctx = await b.newContext({ viewport: { width: 1366, height: 900 } });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`ui pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`ui console: ${m.text()}`); });
    await p.goto(base + '/ui');
    const lap = p.locator('#list .item .lapsed');
    await p.locator(`#list .item[data-id="${rid}"]`).waitFor();
    ok(await lap.count() === 1, `/ui: שורות 💔: ${await lap.count()}`);
    ok((await lap.textContent()).includes('💔 הבטיח/ה לשלם עד 12.11 — עבר בלי תשלום'), '/ui: נוסח: ' + await lap.textContent());
    await p.locator(`#list .item[data-id="${rid}"]`).click();
    await p.locator('#lapsedNote').waitFor();
    ok((await p.locator('#lapsedNote').textContent()).includes('מזכירה בנימוס את המועד שציין/ה'), '/ui: הערת התצוגה');
    const { fails } = await scan(p);
    ok(!fails.length, '/ui: ניגודיות < AA: ' + JSON.stringify(fails.slice(0, 3)));
    if (out) await p.locator('#lapsedNote').screenshot({ path: `${out}/design-promise-lapsed-ui.png` });
    await ctx.close();
  }

  ok(await outN() === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log(`✓ app-promise-lapsed: מבקר 333 (עיצוב) — promise_lapsed רק בתזכורת של מי שהבטיח/ה (summary+list), צ׳יפ 💔 בתור + הערה בתצוגה ב-/app/ וב-/ui מאותו נוסח, הנוסח ללקוח = נוסח 333 המאושר (עם התאריך, בלי האשמה) רק אצלה/ו; ${i} תצורות (390 בהיר, דסקטופ), AA, ≥44px, אפס יציאות, 0 שגיאות`);
} finally { await b.close(); srv.kill(); }
