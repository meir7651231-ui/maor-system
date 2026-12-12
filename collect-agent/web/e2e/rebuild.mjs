// הפעלה 153: בנייה מחדש **אמיתית** של תזכורת, בדפדפן. עד כאן (149) הנוסח הישן דומה ביירוט של התצוגה המקדימה
// (גיבוב וסכום מוחלפים); כאן אין שום יירוט: שרת גבי (DEMO=1, dry-run) מדבר ב-HTTP עם שרת ה-mock של חשבונית
// ירוקה (app/gi_mock.py, כמו demo.sh), והסכום עולה במקור בזמן שהתצוגה המקדימה פתוחה אצל בעל העסק.
// סבב 1 · /ui · התזכורת **ממתינה** (3,450.50 ⇒ 3,600.50): הסכום עולה במקור, ה-webhook של ה-mock מפעיל סנכרון,
//   והסנכרון בונה את הנוסח מחדש (הפעלה 153, `_rebuild_pending_on_amount_drift`). «אישור ושליחה» מהתצוגה הפתוחה
//   ⇒ 409 אמיתי ⇒ התצוגה נטענת מחדש עם «הסכום השתנה מ-… ל-…», ושום דבר לא יצא.
// סבב 2 · /app/ · התזכורת **מאושרת** (3,600.50 ⇒ 3,750.50): לשונית אחרת (ה-API) מאשרת, הסכום עולה, ו-/dispatch
//   לא שולח אלא בונה מחדש ומחזיר לאישור (סבב 56). «אשר ושלח» מהתצוגה הפתוחה ⇒ אותו סירוב ואותו הסבר.
// בסוף: אישור אמיתי על הנוסח העדכני ושליחה (dry-run); ביומן היוצאים רק הסכום האחרון.
// דרישה: npm run build. הרצה: node e2e/rebuild.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8145, GI_PORT = 8146, base = `http://127.0.0.1:${PORT}`, gi = `http://127.0.0.1:${GI_PORT}/api/v1`;
const TOKEN = randomBytes(32).toString('base64url');
const WH_KEY = randomBytes(18).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
const DOC = 'demo2';   // יוסי כהן (דמו), חשבונית 2002: התזכורת שהתרחיש משאיר ממתינה לאישור
await assertPortFree(PORT); await assertPortFree(GI_PORT);
const mock = spawnServer('python3', ['-m', 'app.gi_mock', '--port', String(GI_PORT), '--seed', 'demo',
  '--webhook', `${base}/webhooks/greeninvoice?k=${WH_KEY}`], { cwd: ROOT, stdio: srvStdio('mock-rebuild') });
const rawFetch = globalThis.fetch;
let srv = null;
await waitHealthy(gi, mock, { name: 'ה-mock של חשבונית ירוקה', path: '/users/me', anyStatus: true });
srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', PORT: String(PORT), OWNER_API_TOKEN: TOKEN, GI_WEBHOOK_KEY: WH_KEY,
    GREENINVOICE_ENV: 'mock', GREENINVOICE_MOCK_URL: gi }, stdio: srvStdio('server-rebuild') });
await waitHealthy(base, srv);
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' };
const api = async p => (await rawFetch(base + p, { headers: H })).json();
const post = (p, body) => rawFetch(base + p, { method: 'POST', headers: H, body: JSON.stringify(body ?? {}) });
const outbox = async () => (await api('/outbox')).messages;
const hasAmt = (s, amt) => String(s ?? '').includes(amt);
const setAmount = async to => {
  const r = await rawFetch(`${gi}/_mock/documents/${DOC}/amount`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ amount: to }) });
  ok(r.status === 200, `ה-mock לא עדכן את הסכום: ${r.status} ${await r.text()}`);
};
const rebuilt = (pv, seen) => {
  ok(pv.status === 'pending_approval' && pv.block_reason === 'amount_changed', `התזכורת לא ממתינה לאישור מחדש: ${pv.status} / ${pv.block_reason}`);
  ok(pv.body_hash !== seen, 'התזכורת נבנתה מחדש בלי שהגיבוב השתנה');
  return pv;
};
/** תזכורת ממתינה: הסכום עולה במקור ⇒ ה-webhook של ה-mock מגיע לשרת ⇒ סנכרון ⇒ הנוסח נבנה מחדש. בלי /dispatch. */
async function raiseWhilePending(rid, seen, to) {
  const before = (await outbox()).length;
  await setAmount(to);
  let pv = null;
  for (let i = 0; i < 100; i++) { pv = await api(`/reminders/${rid}/preview`); if (pv.body_hash !== seen) break; await new Promise(r => setTimeout(r, 100)); }
  ok(pv.body_hash !== seen, 'אחרי webhook וסנכרון הנוסח של התזכורת הממתינה נשאר על הסכום הישן (כותרת: ' + pv.total_text + ')');
  ok((await outbox()).length === before, 'יומן היוצאים גדל אחרי שהסכום במקור השתנה');
  return rebuilt(pv, seen);
}
/** תזכורת מאושרת (מלשונית אחרת): הסכום עולה במקור, והשליחה בונה את התזכורת מחדש במקום לשלוח. */
async function approveThenRaise(rid, seen, to, between) {
  const a = await post(`/reminders/${rid}/approve`, { seen_hash: seen });
  ok(a.status === 200, `אישור מלשונית אחרת נכשל: ${a.status} ${await a.text()}`);
  const before = (await outbox()).length;
  await setAmount(to);
  if (between) await between();
  const d = await (await post('/dispatch')).json();
  ok(d.dry_run === true && d.sent.length === 0, 'יצאה תזכורת מאושרת אחרי שהסכום במקור השתנה: ' + JSON.stringify(d));
  ok((await outbox()).length === before, 'יומן היוצאים גדל אחרי שהסכום במקור השתנה');
  return rebuilt(await api(`/reminders/${rid}/preview`), seen);
}
const errors = [], allowed409 = [], seenSent = [];
const watch = pg => {
  pg.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  pg.on('response', r => {
    if (r.status() < 400) return;
    if (r.status() === 409 && /\/reminders\/\d+\/approve$/.test(r.url()) && r.headers()['x-gabi-stale'] === 'preview') { allowed409.push(r.url()); return; }
    errors.push(`${r.status()} ${r.url()}`);
  });
  pg.on('request', r => {
    if (!r.url().startsWith(base) && !/^(data|about|blob):/.test(r.url())) errors.push(`בקשה חיצונית: ${r.url()}`);
    if (r.method() === 'POST' && /\/reminders\/\d+\/approve$/.test(r.url())) seenSent.push(JSON.parse(r.postData() || '{}').seen_hash ?? null);
  });
};
const b = await launchChromium(chromium);
try {
  const ctx = await b.newContext();
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const start = (await api('/reminders?view=summary')).filter(r => r.status === 'pending_approval' && r.total_text === '3,450.50 ₪');
  ok(start.length === 1, 'אין בדמו תזכורת ממתינה אחת על 3,450.50 ₪ (יוסי): ' + JSON.stringify(start));
  const rid = start[0].id;
  const out0 = (await outbox()).length;

  // ── סבב 1 · /ui · תזכורת ממתינה ── התצוגה פתוחה על 3,450.50 ⇒ הסכום עולה במקור ל-3,600.50 ⇒ «אישור ושליחה»
  const p = await ctx.newPage(); watch(p);
  await p.setViewportSize({ width: 1280, height: 900 });
  await p.goto(base + '/ui');
  await p.locator('#list .item', { hasText: 'יוסי' }).click();
  await p.locator('#ok').waitFor();
  ok(hasAmt(await p.locator('#detail').innerText(), '3,450.50'), '/ui: התצוגה המקדימה לא מציגה את הסכום ההתחלתי');
  const seenA = (await api(`/reminders/${rid}/preview`)).body_hash;
  const pvB = await raiseWhilePending(rid, seenA, 3600.5);
  ok(pvB.total_text === '3,600.50 ₪' && hasAmt(pvB.messages[0].body, '3,600.50') && !hasAmt(pvB.messages[0].body, '3,450.50'), 'הנוסח שנבנה מחדש לא על הסכום החדש: ' + pvB.messages[0].body);
  ok(hasAmt(await p.locator('#detail').innerText(), '3,450.50') && await p.locator('#dstale').count() === 0, '/ui: התצוגה הפתוחה השתנתה לפני הלחיצה (הבדיקה לא בודקת נוסח ישן)');
  await p.locator('#ok').click();
  await p.locator('#dstale').waitFor();
  const stale1 = await p.locator('#dstale').textContent();
  ok(stale1.includes('הסכום השתנה מ-3,450.50 ₪ ל-3,600.50 ₪.') && stale1.includes('שום דבר לא נשלח'), '/ui: ההסבר לא מציג את הסכום לפני ואחרי: ' + stale1);
  ok(seenSent.length === 1 && seenSent[0] === seenA, '/ui: האישור לא נשלח עם הגיבוב של הנוסח שהוצג: ' + seenSent);
  ok(allowed409.length === 1, '/ui: הסירוב לא הגיע כ-409 עם X-Gabi-Stale');
  ok((await p.locator('#derr').textContent()) === '', '/ui: שורת שגיאה למרות שהתצוגה נטענה מחדש');
  const d1 = await p.locator('#detail').innerText();
  ok(hasAmt(d1, '3,600.50'), '/ui: אחרי הטעינה מחדש הלוח לא מציג את הסכום המעודכן');
  ok(await p.locator('#ok').isEnabled(), '/ui: אחרי הטעינה מחדש אי אפשר לאשר');
  ok((await api(`/reminders/${rid}/preview`)).status === 'pending_approval', '/ui: התזכורת אושרה מתצוגה ישנה');
  ok((await outbox()).length === out0, '/ui: יצאה הודעה מתצוגה ישנה');
  if (out) await p.screenshot({ path: `${out}/rebuild-01-ui.png`, fullPage: true });
  await p.close();
  console.log('  ✓ /ui: הסכום עלה במקור בזמן ההמתנה ⇒ הסנכרון בנה את הנוסח מחדש, והאישור מהתצוגה הישנה נדחה עם «מ-3,450.50 ₪ ל-3,600.50 ₪»');

  // ── סבב 2 · /app/ · תזכורת מאושרת ── התצוגה פתוחה על 3,600.50 ⇒ הסכום עולה שוב ל-3,750.50 ⇒ «אשר ושלח»
  const q = await ctx.newPage(); watch(q);
  await q.setViewportSize({ width: 1280, height: 900 });
  await q.goto(base + `/app/#/dashboard?token=${TOKEN}`);
  const items = q.locator('li', { has: q.getByRole('button', { name: 'תצוגה ואישור' }) });
  await items.filter({ hasText: 'יוסי' }).getByRole('button', { name: 'תצוגה ואישור' }).click();
  await q.waitForFunction(() => (document.querySelector('textarea')?.value ?? '').includes('3,600.50'));
  ok(await q.getByTestId('mp-stale').count() === 0, '/app/: «הסכום השתנה» מוצג לפני שקרה משהו');
  // מנהל 728: רענון רקע של הדשבורד שעוד היה באוויר נחת אחרי שהתזכורת אושרה דרך ה-API (approveThenRaise) ⇒ החלון
  // טען preview במצב approved ⇒ «לקריאה בלבד», בלי «אשר ושלח» ⇒ timeout (CI אדום על e8fd4683). ממתינים שהרשת
  // תשתוק לפני שמשנים את המצב מאחורי הגב של החלון, ומוודאים שהכפתור שם.
  await q.waitForLoadState('networkidle');
  await q.getByRole('button', { name: /אשר ושלח/ }).waitFor();
  // הפעלה 154: בין הסנכרון לשליחה התזכורת מאושרת, הסכום במקור כבר 3,750.50 והנוסח עדיין על 3,600.50.
  // /ui מציג את הפער במפורש (amount_drift), בלי כפתור אישור, ושום דבר לא יוצא.
  const driftSeen = async () => {
    let pv = null;
    for (let i = 0; i < 100; i++) { pv = await api(`/reminders/${rid}/preview`); if (pv.amount_drift) break; await new Promise(r => setTimeout(r, 100)); }
    ok(pv.status === 'approved' && pv.body_hash === pvB.body_hash, `הסנכרון שינה תזכורת מאושרת: ${pv.status}`);
    ok(pv.amount_drift?.was_text === '3,600.50 ₪' && pv.amount_drift?.now_text === '3,750.50 ₪', 'amount_drift: ' + JSON.stringify(pv.amount_drift));
    const u = await ctx.newPage(); watch(u);
    await u.setViewportSize({ width: 1280, height: 900 });
    await u.goto(base + '/ui');
    // הפעלה 157: גם התור מסמן אותה (היה: «הסכום התעדכן מהמקור», שארית מהבנייה הקודמת, בלי רמז שתחזור לאישור)
    const chip157 = u.locator('#list .item', { hasText: 'יוסי' }).locator('.chip');
    await chip157.waitFor();
    ok((await chip157.textContent()).trim() === 'הסכום השתנה במקור, תחזור לאישורך', '/ui: הצ׳יפ בתור לתזכורת מאושרת שהסכום שלה השתנה: ' + (await chip157.textContent()).trim());
    // הפעלה 159: גם טבלת החובות (last_reminder מ-/dashboard). היה: «מאושרת», בזמן שהתור כבר אמר שתחזור לאישור
    const chip159 = u.locator('#debts tr', { hasText: 'יוסי' }).locator('.chip');
    await chip159.first().waitFor();
    ok((await chip159.first().textContent()).trim() === 'הסכום השתנה במקור, תחזור לאישורך' && await chip159.first().evaluate(e => e.classList.contains('pending')),
      '/ui: הצ׳יפ בטבלת החובות לתזכורת מאושרת שהסכום שלה השתנה: ' + (await chip159.first().textContent()).trim());
    await u.locator('#list .item', { hasText: 'יוסי' }).click();
    await u.locator('#driftNote').waitFor();
    const note = await u.locator('#driftNote').textContent();
    ok(note.includes('מ-3,600.50 ₪ ל-3,750.50 ₪') && note.includes('לא יישלח כך') && note.includes('תחזור אליכם לאישור'), '/ui: הערת הפער לא מסבירה מה השתנה: ' + note);
    ok(hasAmt(await u.locator('.bubble').first().innerText(), '3,600.50'), '/ui: הנוסח המאושר השתנה לפני השליחה');
    ok(await u.locator('#ok').count() === 0, '/ui: כפתור אישור על תזכורת מאושרת');
    // «לבדוק ולאשר מחדש» (מהבנייה הקודמת) לא מוצג על תזכורת שכבר אושרה; רק הערת הפער
    ok(await u.locator('#blockNote').count() === 0, '/ui: «לבדוק ולאשר מחדש» על תזכורת שכבר אושרה');
    if (out) await u.screenshot({ path: `${out}/rebuild-02-drift.png`, fullPage: true });
    await u.close();
    // הפעלה 160: גם טבלת החשבוניות של /app/ (עד כאן: «נשלחה תזכורת» בלי שום סימן שהמאושרת לא תצא כך)
    for (const [vp, viewport] of [['דסקטופ', { width: 1280, height: 900 }], ['מובייל', { width: 390, height: 844 }]]) {
      const a = await ctx.newPage(); watch(a);
      await a.setViewportSize(viewport);
      await a.goto(base + `/app/#/invoices?token=${TOKEN}`);
      const chip = a.locator('tbody tr', { hasText: 'יוסי' }).getByTestId('amount-drift-chip');
      await chip.waitFor();
      ok((await chip.textContent()).trim() === 'הסכום השתנה במקור, תחזור לאישורך', `/app/ ${vp}: הצ׳יפ בעמודת הסטטוס: ` + await chip.textContent());
      const dr = a.getByTestId('amount-drift');
      ok(await dr.count() === 1 && await a.getByTestId('amount-drift-chip').count() === 1, `/app/ ${vp}: הפער מסומן על יותר מחשבונית אחת`);
      const t = await dr.textContent();
      ok(t.includes('חשבונית 2002:') && t.includes('מ-3,600.50 ₪ ל-3,750.50 ₪') && t.includes('תחזור אליכם לאישור'), `/app/ ${vp}: הסבר הפער בטבלת החשבוניות: ` + t);
      // ההסבר נראה בלי גלילה רוחבית של הטבלה (במובייל עמודת הסטטוס מחוץ למסך)
      ok(await dr.locator('p').evaluate(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.width > 200; }), `/app/ ${vp}: הסבר הפער מחוץ למסך`);
      ok(await a.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth), `/app/ ${vp}: גלילה רוחבית של העמוד עם סימון הפער`);
      if (out) await a.screenshot({ path: `${out}/rebuild-02-app-drift${vp === 'מובייל' ? '-mobile' : ''}.png`, fullPage: true });
      // הפעלה 163: «הנוסח שאושר» פותח את התזכורת המאושרת לקריאה בלבד: הפער מהשרת, הנוסח הישן, ואין «אשר ושלח»
      const openDraft = async (where, tag) => {
        const before = (await outbox()).length;
        const [pvRes] = await Promise.all([a.waitForResponse(r => r.url() === `${base}/reminders/${rid}/preview`), where.getByTestId('drift-open').click()]);
        ok(pvRes.status() === 200, `/app/ ${vp}: הנוסח שאושר לא נטען: ${pvRes.status()}`);
        const dlg = a.getByRole('dialog');
        const md = dlg.getByTestId('mp-drift'); await md.waitFor();
        const mt = await md.textContent();
        ok(mt.includes('מ-3,600.50 ₪ ל-3,750.50 ₪') && mt.includes('מה שאישרתם'), `/app/ ${vp}: הסבר הפער בחלון: ` + mt);
        await a.waitForFunction(() => (document.querySelector('[role=dialog] textarea')?.value ?? '').includes('3,600.50'));
        ok(await dlg.getByRole('button', { name: /אשר ושלח/ }).count() === 0, `/app/ ${vp}: «אשר ושלח» על תזכורת שכבר אושרה`);
        ok(await dlg.getByTestId('mp-reapprove').count() === 0, `/app/ ${vp}: «לבדוק ולאשר מחדש» על תזכורת שכבר אושרה`);
        ok(await dlg.getByTestId('mp-readonly').count() === 1 && await dlg.getByTestId('confirm-amount').count() === 0 && await dlg.getByTestId('confirm-open').count() === 0,
          `/app/ ${vp}: החלון לא בקריאה בלבד`);
        ok(await md.evaluate(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; }), `/app/ ${vp}: הסבר הפער בחלון מחוץ למסך`);
        if (out) await a.screenshot({ path: `${out}/rebuild-02-app-draft${vp === 'מובייל' ? '-mobile' : ''}-${tag}.png` });
        await dlg.locator('footer').getByRole('button', { name: 'סגירה', exact: true }).click();
        await dlg.waitFor({ state: 'detached' });
        ok((await outbox()).length === before, `/app/ ${vp}: פתיחת הנוסח שאושר הוציאה הודעה`);
      };
      await openDraft(dr, 'invoices');
      // וגם ממסך הסקירה: רשימת «הסכום השתנה במקור» מעל תור האישורים
      await a.goto(base + '/app/#/dashboard');
      const dl = a.getByTestId('drift-list'); await dl.waitFor();
      const dlt = await dl.textContent();
      ok(dlt.includes('יוסי') && dlt.includes('2002') && dlt.includes('3,750.50'), `/app/ ${vp}: רשימת הפער במסך הסקירה: ` + dlt);
      ok(await a.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth), `/app/ ${vp}: גלילה רוחבית במסך הסקירה עם רשימת הפער`);
      await openDraft(dl, 'dash');
      // הפעלה 164: פער אחד ⇒ בלי «ועוד»; והקישור «ועוד N» (#/invoices?f=drift) פותח את הטבלה מסוננת לפער
      ok(await a.getByTestId('drift-more').count() === 0, `/app/ ${vp}: «ועוד» עם פער יחיד`);
      await a.goto(base + '/app/#/invoices?f=drift');
      const fd = a.getByTestId('filter-drift'); await fd.waitFor();
      ok(await fd.getAttribute('aria-pressed') === 'true' && (await fd.textContent()).includes('(1)'), `/app/ ${vp}: #/invoices?f=drift לא מסנן: ` + await fd.textContent());
      ok(await a.locator('tbody tr:not([data-testid=amount-drift])').count() === 1 && await a.getByTestId('amount-drift').count() === 1, `/app/ ${vp}: הסינון לפער מציג יותר מחשבונית אחת`);
      await a.getByRole('button', { name: 'הכול', exact: true }).click();
      ok(await a.locator('tbody tr:not([data-testid=amount-drift])').count() > 1, `/app/ ${vp}: «הכול» לא מחזיר את כל החשבוניות`);
      await a.close();
    }
    console.log('  ✓ /app/: #/invoices?f=drift מסנן לפער (הפעלה 164), «ועוד» לא מוצג עם פער יחיד');
    console.log('  ✓ /app/: «הנוסח שאושר» (טבלת החשבוניות + מסך הסקירה) נפתח לקריאה בלבד עם הסבר הפער, בלי «אשר ושלח», בלי שליחה');
    console.log('  ✓ /app/: טבלת החשבוניות מסמנת את התזכורת המאושרת שהסכום שלה השתנה (דסקטופ ומובייל)');
    console.log('  ✓ /ui: תזכורת מאושרת שהסכום שלה עלה במקור ⇒ «מ-3,600.50 ₪ ל-3,750.50 ₪ … לא יישלח כך», לפני ה-/dispatch');
  };
  const pvC = await approveThenRaise(rid, pvB.body_hash, 3750.5, driftSeen);
  ok(pvC.total_text === '3,750.50 ₪', 'הסכום אחרי הבנייה השנייה: ' + pvC.total_text);
  ok(hasAmt(await q.locator('textarea').first().inputValue(), '3,600.50'), '/app/: התצוגה הפתוחה השתנתה לפני הלחיצה');
  await q.getByRole('button', { name: /אשר ושלח/ }).click();
  const box = q.getByTestId('mp-stale');
  await box.waitFor();
  const stale2 = await box.textContent();
  ok(stale2.includes('הסכום השתנה מ-3,600.50 ₪ ל-3,750.50 ₪.') && stale2.includes('שום דבר לא נשלח'), '/app/: ההסבר לא מציג את הסכום לפני ואחרי: ' + stale2);
  ok(seenSent.length === 2 && seenSent[1] === pvB.body_hash && allowed409.length === 2, '/app/: האישור לא נדחה על הגיבוב של הנוסח שהוצג');
  await q.waitForFunction(() => (document.querySelector('textarea')?.value ?? '').includes('3,750.50'));
  ok((await q.getByTestId('mp-sub').textContent()).includes('3,750.50 ₪'), '/app/: הכותרת לא מציגה את הסכום המעודכן');
  ok(await q.getByText(/לא אושר/).count() === 0, '/app/: «לא אושר» למרות שהתצוגה נטענה מחדש');
  ok((await outbox()).length === out0, '/app/: יצאה הודעה מתצוגה ישנה');
  if (out) await q.screenshot({ path: `${out}/rebuild-02-app.png` });
  // עכשיו בעל העסק רואה את הנוסח העדכני ומאשר אותו ⇒ האישור עובר, והשליחה מוציאה רק את הסכום האחרון
  // «אשר ושלח» ב-/app/ מאשר ומיד מפעיל /dispatch (store.tsx) ⇒ בודקים את שתי התשובות של הממשק עצמו
  const [res, disp] = await Promise.all([
    q.waitForResponse(r => /\/reminders\/\d+\/approve$/.test(r.url())),
    q.waitForResponse(r => r.url() === base + '/dispatch'),
    q.getByRole('button', { name: /אשר ושלח/ }).click(),
  ]);
  ok(res.status() === 200 && seenSent[2] === pvC.body_hash, `/app/: האישור על הנוסח העדכני לא עבר: ${res.status()}`);
  const sent = await disp.json();
  ok(sent.dry_run === true && sent.sent.some(x => x.reminder_id === rid), 'התזכורת שאושרה על הנוסח העדכני לא נשלחה (dry-run): ' + JSON.stringify(sent));
  await q.getByRole('dialog').waitFor({ state: 'detached' });
  ok((await api(`/reminders/${rid}/preview`)).status.startsWith('sent'), 'התזכורת לא מסומנת כנשלחה');
  const mine = (await outbox()).slice(out0);
  ok(mine.length >= 1 && mine.every(m => hasAmt(m.body, '3,750.50')), 'יצאה הודעה בלי הסכום העדכני: ' + JSON.stringify(mine.map(m => m.body)));
  ok(!mine.some(m => hasAmt(m.body, '3,450.50') || hasAmt(m.body, '3,600.50') || hasAmt(m.html, '3,450.50') || hasAmt(m.html, '3,600.50')), 'יצא סכום ישן');
  console.log('  ✓ /app/: עלייה שנייה אחרי אישור ⇒ השליחה בנתה מחדש, «מ-3,600.50 ₪ ל-3,750.50 ₪», אישור על הנוסח העדכני עבר, ויצא (dry-run) רק 3,750.50 ₪');
  await q.goto(base + '/app/#/invoices'); await q.locator('tbody tr').first().waitFor();
  ok(await q.getByTestId('amount-drift').count() === 0, '/app/: סימון הפער נשאר אחרי שהתזכורת נבנתה מחדש ונשלחה');
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ בנייה מחדש אמיתית מול ה-mock של חשבונית ירוקה: בלי יירוט, שני הממשקים, ושום הודעה לא יצאה על סכום שבעל העסק לא ראה');
} finally { await b.close(); srv.kill(); mock.kill(); }
