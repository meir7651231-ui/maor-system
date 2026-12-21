// גבי עיצוב 8.12 (Grok): סריקת 390px של כל המסכים — /app (נחיתה, הרשמה, כניסה, סקירה, חשבוניות, תשובות, יומן, הגדרות,
// מודאל «תצוגה ואישור»), /ui, ועמודי הלקוח (/p/ · /pay/ · /u/). שרת DEMO=1 אמיתי, ומצבים שהדמו לא מציג נוצרים דרך ה-API
// (השהיית קטין, בקשות פרטיות, הבטחה מעל 14 יום, מייל שחזר, «שילמתי» מטלפון משותף) כדי שגם הכרטיסים האלה ייסרקו.
// בהיר+כהה. נכשל על: (1) גלישה אופקית של הדף או אלמנט שיוצא מהמסך (לא בתוך מכל-גלילה מכוון); (2) טקסט חתוך בלי
// «הצגת המלא»; (3) יעד-לחיצה < 44px (קישור בתוך שורת טקסט — חריג WCAG). המדידה: e2e/mobile390-lib.mjs.
// הרצה: node e2e/mobile-390.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8417, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url'), HOOK = randomBytes(24).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN, EMAIL_WEBHOOK_KEY: HOOK,
    // Grok 9.12: צוות דמו ⇒ כרטיס «צוות ותפקידים» מופיע בהגדרות ונמדד (בלעדיו מייל חתוך בשורת הצוות לא נראה)
    DEMO_USER_EMAIL: 'owner-390-with-a-long-address@business-example.co.il', DEMO_USER_PASSWORD: 'demo-390-owner-pass-1',
    DEMO_STAFF_EMAIL: 'staff-390-with-a-long-address@business-example.co.il', DEMO_STAFF_PASSWORD: 'demo-390-staff-pass-1' }, stdio: srvStdio('server-mobile-390') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const PROVIDER_RE = /.{0,30}(?:\b019\b|inforu).{0,30}/i;   // שמות ספקי SMS — אסור במסך (הכרעת ראש צוות 8.12)
const H = { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status}`); return r.json(); };
const post = (p, body) => api(p, { method: 'POST', body: JSON.stringify(body) });
await waitHealthy(base, srv);
const errors = [], problems = [];
const b = await launchChromium(chromium);
try {
  // ---- מצבים ----
  const sent = (await api('/outbox')).messages, all = sent.map(m => m.body + JSON.stringify(m.headers ?? {})).join('\n');
  const pCode = (sent.find(m => m.channel === 'sms' && m.body.includes('/p/'))?.body.match(/\/p\/(\w+)/) || [])[1], uTok = all.match(/\/u\/([A-Za-z0-9_-]{16,64})/)?.[1];
  ok(pCode && uTok, 'אין קודי /p/ או /u/ ביומן הדמו');
  const custs = await api('/customers'), list = (Array.isArray(custs) ? custs : custs.customers ?? []).filter(c => c.phone);
  ok(list.length >= 2, 'אין מספיק לקוחות דמו');
  await post('/inbound', { channel: 'sms', sender: list[1].phone, text: 'אשלם ב-28 בנובמבר' });
  const holdCid = list[0].id;
  await post(`/customers/${holdCid}/hold`, { reason: 'minor', note: 'קטין לפי הורה' });
  await post(`/customers/${holdCid}/dsr`, { kind: 'deletion', note: 'ביקש מחיקה בטלפון' });
  const mail = sent.find(m => m.channel === 'email');
  if (mail) await fetch(`${base}/webhooks/email?k=${HOOK}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({
    sender: 'MAILER-DAEMON@mx.example', subject: 'Undelivered Mail Returned to Sender', message_id: 'm390-b1', text: `Final-Recipient: rfc822; ${mail.to}\nAction: failed\nStatus: 5.1.1\n` }) });
  await api('/settings/source/csv', { method: 'POST', headers: { 'Content-Type': 'text/csv' }, body: Buffer.from(
    'מספר חשבונית,שם לקוח,טלפון,סכום,תאריך,תאריך לתשלום\n9501,אבא משותף עם שם ארוך מאוד מאוד לבדיקת שבירה,050-0000501,700,2026-10-01,\n9502,בן משותף,050-0000501,500,2026-10-02,2026-11-01\n', 'utf8') });
  await post('/inbound', { channel: 'sms', sender: '050-0000501', text: 'שילמתי אתמול בהעברה' });

  // /pay: קוד של לקוח/ה שאפשר לשלם (לא המושהה — אחרי ההשהיה העמוד בלי סכום, ונסרק כ-/p)
  const codes = [...new Set([...(all + JSON.stringify(await api('/reminders'))).matchAll(/\/p\/(\w+)/g)].map(m => m[1]))];
  let payCode = null;
  for (const c of codes) { const r = await fetch(`${base}/api/pay/${c}`); const v = r.ok ? await r.json() : null; if (v && !v.held && (v.total || v.amount)) { payCode = c; break; } }
  ok(payCode, 'אין קוד /pay עם סכום לתשלום');
  const screens = [
    [false, 'נחיתה', '/app/#/', null], [false, 'הרשמה', '/app/#/signup', null], [false, 'כניסה', '/app/#/login', null],
    [true, 'סקירה', '/app/#/dashboard', 'needs-you'], [true, 'חשבוניות', '/app/#/invoices', null], [true, 'תשובות', '/app/#/inbox', 'dsr-register'],
    [true, 'יומן', '/app/#/audit', null], [true, 'הגדרות', '/app/#/settings', 'team-list'], [true, 'הגדרות איפוס כניסה', '/app/#/settings', 'teamreset'],
    [true, 'מודאל תצוגה', '/app/#/dashboard', 'modal'],
    [true, '/ui', '/ui', null], [true, '/ui תצוגת SMS', '/ui', 'uipreview'], [false, '/p (לקוח)', `/p/${pCode}`, null], [false, '/pay (לקוח)', `/pay/${payCode}`, 'pay-amount'], [false, '/u (הסרה)', `/u/${uTok}`, null],
  ];
  for (const scheme of ['light', 'dark']) {
    for (const auth of [false, true]) {
      const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
      if (auth) await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
      const p = await ctx.newPage();
      p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
      p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
      for (const [a, label, path, ready] of screens.filter(s => s[0] === auth && !(scheme === 'dark' && s[2].startsWith('/app/')))   /* Grok 21.12 (QA c72b7dc5): ל-/app אין מצב כהה (MVP בהיר-בלבד) ⇒ /app רק בבהיר; ב-/ui הכהה אמיתי ונשאר */) {
        await p.goto(base + path, { waitUntil: 'networkidle' });
        if (ready === 'modal') { const btn = p.getByRole('button', { name: 'תצוגה ואישור' }).first(); await btn.waitFor(); await btn.click(); await p.getByRole('dialog').waitFor(); }
        else if (ready === 'uipreview') {   // התזכורת הראשונה שיש לה SMS (יש בתור גם מייל-בלבד / חסומה)
          await p.locator('#list .item').first().waitFor(); let got = false;
          for (const it of await p.locator('#list .item').all()) { await it.click(); await p.locator('#detail').filter({ hasNot: p.locator('[aria-busy=true]') }).waitFor();
            if (await p.locator('#detail .phone').first().waitFor({ timeout: 3000 }).then(() => true, () => false)) { got = true; break; } }
          ok(got, '/ui: אין תזכורת עם תצוגת SMS'); }
        else if (ready === 'teamreset') {   // «איפוס כניסה» לעובדת ⇒ פאנל הפרטים החדשים (פעם אחת) — נמדד כמו כל מסך
          const btn = p.locator('[data-testid^="team-reset-"]').last(); await btn.waitFor(); await btn.click(); await btn.click();
          await p.getByTestId('team-creds').waitFor(); await p.getByTestId('toast').waitFor({ state: 'detached', timeout: 15000 }); }
        else if (ready) await p.getByTestId(ready).first().waitFor({ timeout: 15000 }).catch(async e => { console.log(path, (await p.textContent('body')).slice(0, 300)); throw e; });
        await p.waitForTimeout(400);
        const m = await p.evaluate(measure390);
        const where = `${label} (${scheme})`;
        if (m.pageScroll > 0) problems.push(`${where}: גלילה רוחבית של ${m.pageScroll}px`);
        for (const x of m.overflow) problems.push(`${where}: יוצא מהמסך — ${x}`);
        for (const x of m.clipped) problems.push(`${where}: טקסט חתוך — ${x}`);
        for (const x of m.small) problems.push(`${where}: יעד < 44px — ${x}`);
        // הכרעת ראש צוות 8.12: שמות ספקי ה-SMS לא מוצגים לבעל העסק/ללקוח — רק «ספק ה-SMS»
        const named = (await p.evaluate(() => document.body.innerText)).match(PROVIDER_RE);
        if (named) problems.push(`${where}: שם ספק SMS במסך — «${named[0].replace(/\s+/g, ' ')}»`);
        if (out) await p.screenshot({ path: `${out}/m390-${label.replace(/[^\p{L}\p{N}]+/gu, '-')}-${scheme}.png`, fullPage: ready !== 'modal' });
      }
      await ctx.close();
    }
  }
  // כיול: הבדיקה באמת תופסת — אלמנט רחב, טקסט חתוך וכפתור 32px מוזרקים לדף ⇒ חייבים להימדד
  { const ctx = await b.newContext({ viewport: { width: 390, height: 844 } }), p = await ctx.newPage();
    await p.goto(base + '/app/#/'); await p.waitForLoadState('networkidle');
    await p.evaluate(() => document.body.insertAdjacentHTML('beforeend', '<div id="cal-wide" style="width:600px;height:10px"></div><div id="cal-cut" style="width:80px;overflow:hidden;white-space:nowrap">טקסט ארוך מאוד שנחתך בלי הצגת המלא</div><button id="cal-small" style="height:32px">x</button><p>מצב: ספק InforU · גיבוי 019</p><p>טלפון 050-0000019</p>'));
    const m = await p.evaluate(measure390);
    ok(m.pageScroll > 0 && m.overflow.some(x => x.includes('cal-wide')), 'כיול: גלישה אופקית לא נתפסה ' + JSON.stringify(m.overflow));
    ok(m.clipped.some(x => x.includes('cal-cut')), 'כיול: טקסט חתוך לא נתפס');
    ok(m.small.some(x => x.includes('cal-small')), 'כיול: כפתור 32px לא נתפס');
    const t = await p.evaluate(() => document.body.innerText);
    ok(PROVIDER_RE.test(t) && !PROVIDER_RE.test('טלפון 050-0000019'), 'כיול: שם ספק SMS לא נתפס / טלפון דמו נתפס בטעות');
    await ctx.close(); }
  ok(!problems.length, `390px — ${problems.length} בעיות:\n  ` + problems.join('\n  '));
  ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
  console.log(`✓ 390px: ${screens.length} מסכים × בהיר+כהה (כולל השהיה, פרטיות, הבטחה, מייל שחזר, כתובת משותפת, מודאל, /ui, /p /pay /u) · בלי שמות ספקי SMS — כיול עובר (תופס גלישה/חיתוך/כפתור קטן) · בלי גלילה רוחבית, בלי אלמנט מחוץ למסך, בלי טקסט חתוך, כל יעד ≥44px · 0 שגיאות`);
} finally { await b.close(); srv.kill(); }
