// גבי עיצוב 22.12 (שארית 861 → עיצוב): «אני מעדיפה שלא תפנו אליי» מנייד של שני לקוחות ⇒ כרטיס `shared_contact_urgent`
// (payload.urgent=soft_no_contact). היה: כותרת כללית «פנייה דחופה…», ולעובד/ת כפתורי השיוך פעילים ⇒ 403.
// מול שרת גבי אמיתי (DEMO=1, dry-run), בלי יירוט:
//  • לקוח/ה חדש/ה מקובץ CSV עם **אותו נייד** של לקוח/ה קיים/ת ⇒ נכנסת «אני מעדיפה שלא תפנו אליי» ⇒ הכרטיס.
//  • /app/ עובדת: כותרת «🔕 ביקשו שלא יפנו…», כפתורי «שייך ל…» / «אף אחד מהם» נעולים + «🔒 בעל העסק בלבד» + הסבר;
//    השרת באמת מחזיר 403 לעובדת. בעל העסק: אותה כותרת, כפתורים פתוחים.
//  • /ui עובדת: אותה כותרת + הסבר + 🔒; בעל העסק: «להכרעה במסך הניהול ←».
//  390 + דסקטופ (בהיר — /app בלי כהה; ‎/ui גם כהה), בלי גלילה רוחבית, ≥44px ב-390, AA, 0 שגיאות, אפס יציאות.
// דרישה: npm run build. הרצה: node e2e/app-shared-soft-no-contact.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { join } from 'node:path';
import { srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, assertPortFree, tempDir, runPy } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = new URL('../..', import.meta.url).pathname;
const out = process.argv[2];
const ok = (c, m) => { if (!c) throw new Error(m); };
const PORT = 8457, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const USER = { email: 'demo-softnc@biz.example', password: 'demo-softnc-password-1', secretFile: join(tempDir('gabi-e2e-'), 'totp') };
const TITLE = 'ביקשו שלא יפנו — ממספר/כתובת של כמה לקוחות';
const HINT = 'בעל העסק מכריע למי הבקשה שייכת';
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel(),
  '--timeout-keep-alive', '120'],
  { cwd: root, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN, PORT: String(PORT),
    DEMO_USER_EMAIL: USER.email, DEMO_USER_PASSWORD: USER.password, DEMO_USER_SECRET_FILE: USER.secretFile,
    DEMO_STAFF_EMAIL: 'demo-softnc2@biz.example', DEMO_STAFF_PASSWORD: 'demo-softnc2-password-1' }, stdio: srvStdio('server-shared-soft-no-contact') });
const H = { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' };
const api = async (pth, o = {}) => { const r = await fetch(base + pth, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${pth}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const totpCode = () => runPy(
  'import sys; from app import totp; from app.demo import DEMO_NOW; print(totp.code_at(open(sys.argv[1]).read().strip(), DEMO_NOW.timestamp()))',
  [USER.secretFile], { cwd: root });
const b = await launchChromium(chromium); const errors = [];
const check = async (p, tag, mobile) => {
  if (mobile) {
    const m = await p.evaluate(measure390);
    ok(m.pageScroll <= 0 && !m.overflow.length, `${tag}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
    ok(!m.small.length, `${tag}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
  } else ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${tag}: גלילה רוחבית`);
  const { fails } = await scan(p);
  ok(!fails.length, `${tag}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
};
try {
  await waitHealthy(base, srv);
  // עובד הדמו נוצר בעלים ⇒ מחליפים: השני בעלים, הראשון עובד ⇒ כניסה עם TOTP ⇒ טוקן עובד/ת (כמו app-staff-owner-only)
  const users = (await api('/team')).users;
  const me = users.find(u => u.email === USER.email), other = users.find(u => u.email === 'demo-softnc2@biz.example');
  for (const [id, role] of [[other.id, 'owner'], [me.id, 'staff']]) await api(`/team/${id}/role`, { method: 'POST', body: JSON.stringify({ role }) });
  const lr = await fetch(`${base}/auth/login`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: USER.email, password: USER.password, code: await totpCode() }) });
  ok(lr.ok, `כניסת עובד: ${lr.status}`);
  const staffTok = (await lr.json()).token;

  // לקוח/ה חדש/ה מקובץ עם אותו נייד ⇒ כתובת משותפת
  const custs = await api('/customers');
  const A = (Array.isArray(custs) ? custs : custs.customers).find(c => c.phone && /^05/.test(c.phone) && !c.opted_out && !c.paused_reason);
  ok(A, 'אין לקוח דמו עם נייד');
  const csv = ['מספר חשבונית,שם לקוח,טלפון,מייל,סכום,תאריך לתשלום', `9861,אבי שותף (דמו),${A.phone},,400,2026-10-20`].join('\n') + '\n';
  await api('/settings/source/csv', { method: 'POST', headers: { 'Content-Type': 'text/csv' }, body: Buffer.from(csv, 'utf8') });
  const ob0 = (await api('/outbox')).messages.length;
  const inb = await api('/inbound', { method: 'POST', body: JSON.stringify({ channel: 'sms', sender: A.phone, text: 'אני מעדיפה שלא תפנו אליי' }) });
  ok(inb.intent === 'shared_contact_urgent' && inb.detected === 'soft_no_contact' && inb.linked_customers?.length >= 2, 'הכרטיס לא נוצר: ' + JSON.stringify(inb));
  const card = (await api('/owner/inbox')).find(m => m.intent === 'shared_contact_urgent');
  ok(card && JSON.parse(card.payload).urgent === 'soft_no_contact', 'אין כרטיס soft_no_contact: ' + JSON.stringify(card));
  // השרת: עובדת לא משייכת (403) — הממשק לא מציע לה כפתור שנכשל
  const sr = await fetch(`${base}/owner/shared-cards/${card.id}/assign`, { method: 'POST',
    headers: { Authorization: `Bearer ${staffTok}`, 'Content-Type': 'application/json' }, body: JSON.stringify({ customer_id: null }) });
  ok(sr.status === 403, `עובדת שייכה: ${sr.status}`);

  let n = 0;
  for (const [name, vp] of [['390', { width: 390, height: 844 }], ['desktop', { width: 1366, height: 900 }]]) {
    for (const [who, tok] of [['staff', staffTok], ['owner', TOKEN]]) {
      n++;
      const ctx = await b.newContext({ viewport: vp, colorScheme: 'light' });
      await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, tok);
      const p = await ctx.newPage();
      p.on('pageerror', e => errors.push(`${name}/${who}: ${e}`));
      p.on('console', m => m.type() === 'error' && !/403/.test(m.text()) && errors.push(`${name}/${who}: ${m.text()}`));
      try {
        // ── /app/
        await p.goto(`${base}/app/#/dashboard`);
        const li = p.locator(`[data-testid="notice"][data-intent="shared_contact_urgent"]`).first();
        await li.waitFor();
        const t = await li.innerText();
        ok(t.includes(TITLE) && t.includes('🔕') && !t.includes('פנייה דחופה ממספר'), `${name}/${who}: כותרת «${t}»`);
        if (who === 'staff') {
          const lk = li.getByTestId('notice-assign-locked');
          ok(await lk.count() === 1 && await li.getByTestId('notice-assign').count() === 0 && await li.getByTestId('notice-assign-none').count() === 0,
            `${name}: כפתורי שיוך פעילים לעובדת`);
          const btns = lk.getByRole('button');
          for (let i = 0; i < await btns.count(); i++) ok(await btns.nth(i).isDisabled(), `${name}: כפתור נעול לא מושבת`);
          ok((await lk.innerText()).includes('בעל העסק בלבד') && (await lk.innerText()).includes(HINT), `${name}: תג/הסבר «${await lk.innerText()}»`);
        } else {
          ok(await li.getByTestId('notice-assign-locked').count() === 0 && await li.getByTestId('notice-assign').count() >= 2
            && await li.getByTestId('notice-assign').first().isEnabled() && await li.getByTestId('notice-assign-none').isEnabled(),
            `${name}: לבעל העסק אין כפתורי שיוך`);
        }
        await li.scrollIntoViewIfNeeded();
        await check(p, `${name}/${who} /app`, name === '390');
        if (out) await li.screenshot({ path: `${out}/design-soft-no-contact-app-${who}-${name}.png` });

        // ── /ui
        await p.goto(`${base}/ui`);
        const ui = p.locator('#niList [data-testid="ui-notice"][data-intent="shared_contact_urgent"]').first();
        await ui.waitFor();
        const u = await ui.innerText();
        ok(u.includes(TITLE), `${name}/${who} /ui: כותרת «${u}»`);
        if (who === 'staff') ok(await ui.getByTestId('ui-notice-staff-hint').count() === 1 && u.includes('בעל העסק בלבד')
          && await ui.getByTestId('ui-notice-decide').count() === 0, `${name} /ui עובדת: «${u}»`);
        else ok(await ui.getByTestId('ui-notice-decide').count() === 1 && await ui.getByTestId('ui-notice-staff-hint').count() === 0, `${name} /ui בעלים`);
        await ui.scrollIntoViewIfNeeded();
        await check(p, `${name}/${who} /ui`, name === '390');
        if (out) await ui.screenshot({ path: `${out}/design-soft-no-contact-ui-${who}-${name}.png` });
      } finally { await ctx.close(); }
    }
  }
  // /ui בכהה (ל-/ui יש מצב כהה אמיתי): עובדת ב-390
  { n++;
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: 'dark' });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, staffTok);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`dark: ${e}`));
    try {
      await p.goto(`${base}/ui`);
      const ui = p.locator('#niList [data-testid="ui-notice"][data-intent="shared_contact_urgent"]').first();
      await ui.waitFor(); await ui.scrollIntoViewIfNeeded();
      ok((await ui.innerText()).includes(TITLE) && await ui.getByTestId('ui-notice-staff-hint').count() === 1, '/ui כהה');
      await check(p, '390/staff /ui dark', true);
      if (out) await ui.screenshot({ path: `${out}/design-soft-no-contact-ui-staff-390-dark.png` });
    } finally { await ctx.close(); } }
  ok((await api('/outbox')).messages.length === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log(`✓ app-shared-soft-no-contact: שארית 861 — «אל תפנו אליי» מנייד משותף ⇒ כותרת 🔕 ייעודית ב-/app/ וב-/ui; לעובדת השיוך נעול + 🔒 + הסבר (השרת 403), לבעל העסק פתוח; ${n} תצורות (390/דסקטופ × עובדת/בעלים + /ui כהה), AA, ≥44px, אפס יציאות, 0 שגיאות`);
} finally { await b.close(); srv.kill(); }
