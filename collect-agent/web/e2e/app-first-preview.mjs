// גבי עיצוב 21.12 (Grok · R6, research-onboarding-friction §R6): «מסך ראשון = תצוגה מקדימה, בלי שליחה».
// שרת דמו אמיתי **לפני** החיבור/הסנכרון הראשון, בלי יירוט:
//  (1) לפני הסנכרון: אין כרטיס (אין מה להראות).
//  (2) אחרי הסנכרון הראשון — רשימת הפתוחות ממתינה ⇒ «👀 ככה ייראו התזכורות · 🔒 אף תזכורת לא נשלחת עד שתאשר/י
//      אותה» (⚖️ משפט 22.12) + הסבר שקודם מסמנים מה פתוח. אין דוגמה, אין כפתור.
//  (3) אחרי אישור רשימת הפתוחות (התור מתמלא) ⇒ הכרטיס מציג את הנוסח האמיתי של התזכורת הראשונה בתור — זהה
//      ל-GET /reminders/{rid}/preview — עם שם הלקוח והנמען; «לתצוגה ואישור» פותח את מסך האישור הקיים.
//      לאורך כל הדרך: אפס יציאות ב-outbox.
//  (4) אחרי שהתזכורת הראשונה אושרה ויצאה ⇒ מה שיצא ב-outbox זהה תו-בתו לדוגמה שהוצגה (ערוץ, נמען, גוף — 25.12),
//      והכרטיס נעלם (הוא רק ל«פעם הראשונה»).
//  390 בהיר + דסקטופ (ל-/app אין מצב כהה — Grok 21.12): בלי גלישה/חיתוך, ≥44px, AA, 0 שגיאות.
//  גבי עיצוב 23.12: אותם ארבעה שלבים גם ב-/ui (#fp) — 390 כהה + דסקטופ בהיר; «לתצוגה ואישור» טוען את התזכורת
//  בלוח התצוגה של /ui (#detail), בלי לאשר.
// דרישה: npm run build. הרצה: node e2e/app-first-preview.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8455, base = `http://127.0.0.1:${PORT}`;
const ROOT = new URL('../..', import.meta.url).pathname;
const PY = `
import sys, uvicorn
from app.demo import build_demo_service
from app.main import create_app
svc, fake, clock = build_demo_service()   # בלי run_scenario ⇒ לפני הסנכרון הראשון
uvicorn.run(create_app(svc), host="127.0.0.1", port=int(sys.argv[1]), log_level=sys.argv[2])
`;
const ok = (c, m) => { if (!c) throw new Error(m); };
const errors = [];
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
const b = await launchChromium(chromium);
try {
  let i = 0;
  for (const [w, h, tag] of [[390, 844, '390-light'], [1366, 900, 'desktop']]) {
    i++;
    const TOKEN = randomBytes(32).toString('base64url'), H = { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' };
    const api = async (pth, o = {}) => { const r = await fetch(base + pth, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${pth}: ${r.status} ${await r.clone().text()}`); return r.json(); };
    const sent = async () => (await api('/outbox')).messages.length;
    await assertPortFree(PORT);
    const srv = spawnServer('python3', ['-c', PY, String(PORT), srvLogLevel()],
      { cwd: ROOT, env: { ...process.env, OWNER_API_TOKEN: TOKEN }, stdio: srvStdio(`server-app-first-preview-${tag}`) });
    const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: 'light' });
    const uctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: w === 390 ? 'dark' : 'light' });
    const utag = `${tag}-ui-${w === 390 ? 'dark' : 'light'}`;
    try {
      await waitHealthy(base, srv);
      ok(await sent() === 0, 'השרת כבר שלח — הבדיקה לא מוכיחה «ראשון»');
      await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
      const p = await ctx.newPage();
      p.on('pageerror', e => errors.push(`${tag} pageerror: ${e.message}`));
      p.on('console', m => { if (m.type() === 'error') errors.push(`${tag} console: ${m.text()}`); });
      p.on('response', x => { if (x.status() >= 400) errors.push(`${tag} ${x.status()} ${x.url()}`); });
      const card = p.getByTestId('first-preview');
      await uctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
      const u = await uctx.newPage();
      u.on('pageerror', e => errors.push(`${utag} pageerror: ${e.message}`));
      u.on('console', m => { if (m.type() === 'error') errors.push(`${utag} console: ${m.text()}`); });
      u.on('response', x => { if (x.status() >= 400) errors.push(`${utag} ${x.status()} ${x.url()}`); });
      const ucard = u.locator('#fp');
      const uHome = async () => { await u.goto(`${base}/ui`); await u.locator('#kpis .kpi').first().waitFor(); await u.waitForLoadState('networkidle'); };
      // goto לאותה כתובת עם # = ניווט-עוגן בלי טעינה ⇒ מהפעם השנייה reload (טעינה מלאה מהשרת)
      let loaded = false;
      const home = async () => { if (loaded) await p.reload(); else await p.goto(`${base}/app/#/dashboard`); loaded = true; await p.getByTestId('kpis').waitFor(); };

      // (1) לפני הסנכרון הראשון
      await home();
      ok(await card.count() === 0, `${tag}: כרטיס לפני שיש חשבוניות`);
      await uHome();
      ok(await ucard.isHidden(), `${utag}: כרטיס לפני שיש חשבוניות`);

      // (2) הסנכרון הראשון ⇒ רשימת הפתוחות ממתינה
      await api('/sync', { method: 'POST' });
      await home();
      await card.waitFor();
      const t2 = await card.innerText();
      ok(/ככה ייראו התזכורות/.test(t2) && /אף תזכורת לא נשלחת עד שתאשר\/י אותה/.test(t2), `${tag}: נוסח «${t2}»`);
      ok(await p.getByTestId('first-preview-wait').count() === 1 && await p.getByTestId('first-preview-sample').count() === 0
        && await p.getByTestId('first-preview-open').count() === 0, `${tag}: מצב המתנה «${t2}»`);
      await check(p, `${tag} המתנה`, w === 390);
      if (out) await card.screenshot({ path: `${out}/design-first-preview-wait-${tag}.png` });
      await uHome(); await ucard.waitFor();
      const u2 = await ucard.innerText();
      ok(u2.includes('ככה ייראו התזכורות') && u2.includes('אף תזכורת לא נשלחת עד שתאשר/י אותה'), `${utag}: נוסח «${u2}»`);
      ok(await u.getByTestId('ui-first-preview-wait').isVisible() && await u.getByTestId('ui-first-preview-sample').isHidden()
        && await u.getByTestId('ui-first-preview-open').isHidden(), `${utag}: מצב המתנה «${u2}»`);
      await ucard.scrollIntoViewIfNeeded();
      await check(u, `${utag} המתנה`, w === 390);
      if (out) await ucard.screenshot({ path: `${out}/design-first-preview-wait-${utag}.png` });

      // (3) אישור רשימת הפתוחות (כמו הכרטיס שמעל) ⇒ התור מתמלא ⇒ דוגמה אמיתית
      const ids = (await api('/open-list')).pending.map(x => x.id);
      const conf = await api('/open-list/confirm', { method: 'POST', body: JSON.stringify({ still_open: ids, paid: [] }) });
      ok(conf.planned.length > 0, 'לא נוצרו תזכורות: ' + JSON.stringify(conf.planned));
      const pvResp = p.waitForResponse(r => /\/reminders\/\d+\/preview$/.test(r.url()));
      await home();
      const pv = await (await pvResp).json();
      const sms = pv.messages.find(m => m.channel === 'sms' && m.body.trim()) ?? pv.messages.find(m => m.body.trim());
      const body = p.getByTestId('first-preview-body');
      await body.waitFor();
      ok((await body.innerText()).trim() === sms.body.trim(), `${tag}: הדוגמה ≠ השרת\n«${await body.innerText()}»\n«${sms.body}»`);
      const t3 = await p.getByTestId('first-preview-sample').innerText();
      const toShown = sms.channel === 'sms' ? sms.to.replace(/\D/g, '').replace(/^972/, '0').replace(/^(\d{3})(\d{3})(\d{4})$/, '$1-$2-$3') : sms.to;
      ok(t3.includes(toShown) && /דמו/.test(t3), `${tag}: נמען/שם «${t3}»`);
      ok(await p.getByTestId('first-preview-wait').count() === 0, `${tag}: עדיין הסבר המתנה`);
      await card.evaluate(e => e.scrollIntoView({ block: 'start' }));
      await check(p, `${tag} דוגמה`, w === 390);
      if (out) await card.screenshot({ path: `${out}/design-first-preview-sample-${tag}.png` });
      ok(await sent() === 0, `${tag}: משהו יצא לפני אישור`);
      // /ui: אותה דוגמה, אותו נמען; «לתצוגה ואישור» ⇒ הלוח מציג את אותה תזכורת — בלי לאשר
      await uHome();
      const ubody = u.getByTestId('ui-first-preview-body');
      await ubody.waitFor();
      ok((await ubody.innerText()).trim() === sms.body.trim(), `${utag}: הדוגמה ≠ השרת «${await ubody.innerText()}»`);
      const ut = await u.getByTestId('ui-first-preview-sample').innerText();
      ok(ut.includes(toShown) && /דמו/.test(ut) && await u.getByTestId('ui-first-preview-wait').isHidden(), `${utag}: נמען/שם «${ut}»`);
      await ucard.scrollIntoViewIfNeeded();
      await check(u, `${utag} דוגמה`, w === 390);
      if (out) await ucard.screenshot({ path: `${out}/design-first-preview-sample-${utag}.png` });
      const upv = u.waitForResponse(r => r.url().endsWith(`/reminders/${pv.reminder_id}/preview`));
      await u.getByTestId('ui-first-preview-open').click();
      await upv;
      await u.locator(`#list .item.sel[data-id="${pv.reminder_id}"]`).waitFor();
      await u.locator('#detail .previews').waitFor();
      ok((await u.locator('#detail').innerText()).includes(sms.body.trim().split('\n')[0]), `${utag}: הלוח לא הציג את התזכורת`);
      ok(await sent() === 0, `${utag}: פתיחת התצוגה שלחה משהו`);

      // «לתצוגה ואישור» ⇒ מסך האישור הקיים, על אותה תזכורת
      const pv2 = p.waitForResponse(r => r.url().endsWith(`/reminders/${pv.reminder_id}/preview`));
      await p.getByTestId('first-preview-open').click();
      await pv2;
      const dlg = p.getByRole('dialog');
      await dlg.waitFor();
      if (out) await p.screenshot({ path: `${out}/design-first-preview-open-${tag}.png` });
      await p.keyboard.press('Escape');
      await dlg.waitFor({ state: 'detached' });
      ok(await sent() === 0, `${tag}: פתיחת התצוגה שלחה משהו`);

      // (4) התזכורת הראשונה אושרה ויצאה ⇒ הכרטיס נעלם
      await api(`/reminders/${pv.reminder_id}/approve`, { method: 'POST', body: JSON.stringify({ seen_hash: pv.body_hash, confirm_open: true, confirm_amount: true }) });
      const d = await api('/dispatch', { method: 'POST' });
      ok(d.sent.length > 0 && await sent() > 0, `${tag}: לא יצא אחרי אישור ` + JSON.stringify(d));
      // גבי עיצוב 25.12 (Grok · R6 «בדיוק מה שיישלח»): מה שיצא בפועל = מה שהכרטיס הראה — אותו ערוץ, אותו נמען, אותו גוף
      { const ob = (await api('/outbox')).messages;
        const out1 = ob.find(m => m.channel === sms.channel && m.to === sms.to);
        ok(out1 && out1.body === sms.body, `${tag}: מה שיצא ≠ מה שהוצג\nהוצג: «${sms.body}»\nיצא: «${out1?.body}»`); }
      await home();
      ok(await card.count() === 0, `${tag}: הכרטיס נשאר אחרי שיצאה תזכורת`);
      await uHome();
      ok(await ucard.isHidden(), `${utag}: הכרטיס נשאר אחרי שיצאה תזכורת`);
    } finally { await ctx.close(); await uctx.close(); srv.kill(); await new Promise(r => srv.once('exit', r)); }
  }
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log(`✓ app-first-preview: R6 — לפני הסנכרון אין כרטיס; אחריו «👀 ככה ייראו התזכורות · 🔒 אף תזכורת לא נשלחת עד שתאשר/י אותה» + הסבר; אחרי אישור הפתוחות הנוסח האמיתי (= /preview) + שם + נמען + פתיחת מסך האישור; אפס יציאות עד האישור; אחרי היציאה הראשונה נעלם; גם ב-/ui (#fp, «לתצוגה ואישור» ⇒ לוח התצוגה); ${i} תצורות (390 בהיר + /ui כהה, דסקטופ), AA, ≥44px, 0 שגיאות`);
} finally { await b.close(); }
