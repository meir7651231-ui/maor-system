// גבי עיצוב · מבקר 319ℹ️ (+285ℹ️): עם אלפי חשבוניות רשימת הפתוחות ותור האישורים רונדרו במלואם (221,206px /
// 2,007 כרטיסים; «הכול עדיין פתוח» הקפיא ~2.6 שנ׳ ב-390px). עכשיו דף של 50 + «הצג עוד» (lib/paging.ts).
// מול DEMO=1 SOURCE_SYSTEM=csv: ייבוא 130 חשבוניות ⇒ רשימת הפתוחות מציגה 50 · «הצג עוד» ⇒ 100 · «הכול עדיין פתוח»
// מסמן גם את המוסתרות (מונה האישור = הכול + «כולל N שלא מוצגות») · אישור ⇒ התור: 50 + «הצג עוד» · חיפוש מוצא
// חשבונית מעבר לדף הראשון ומאפס את הדף. דסקטופ+390px, AA, בלי גלילה רוחבית, 0 שגיאות.
// הרצה: node e2e/app-long-lists.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8401, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
const N = 130;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', SOURCE_SYSTEM: 'csv', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-long-lists') });
// צילום עם הקשר: 420px מעל האלמנט ועד 80px מתחתיו (לא רק הכפתור עצמו)
const ctxShot = async (pg, loc, path) => {
  await loc.scrollIntoViewIfNeeded();
  const bb = await loc.boundingBox(), vw = pg.viewportSize().width, sy = await pg.evaluate(() => scrollY);
  const y = Math.max(0, bb.y + sy - 420);
  await pg.screenshot({ path, fullPage: true, clip: { x: 0, y, width: vw, height: bb.y + sy + bb.height + 80 - y } });
};
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => { const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } }); ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`); return r.json(); };
const rows = Array.from({ length: N }, (_, k) => {
  const n = 7000 + k, ph = `0000${String(100 + k).padStart(3, "0")}`;   // טלפון דמו מסומן (05X-0000XXX — שער הבטא)
  return `${n},לקוחה ${n},052-${ph},${300 + k},2026-10-${String(1 + (k % 28)).padStart(2, '0')}`;
});
const CSV = 'מספר חשבונית,שם לקוח,טלפון,סכום,תאריך לתשלום\n' + rows.join('\n') + '\n';
await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  await api('/settings/source/csv', { method: 'POST', headers: { 'Content-Type': 'text/csv' }, body: Buffer.from(CSV, 'utf8') });
  const pending = (await api('/open-list')).pending.length;
  ok(pending >= N, `רשימת הפתוחות בשרת: ${pending} < ${N}`);
  const watch = p => {
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    p.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  };
  const aa = async (pg, where) => { const { fails } = await scan(pg); ok(!fails.length, `ניגודיות < AA ב-${where}: ` + JSON.stringify(fails.slice(0, 3))); };
  const noHScroll = async (pg, where) => ok(await pg.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `גלילה רוחבית: ${where}`);
  for (const [w, h, tag] of [[1366, 900, 'desktop'], [390, 844, 'mobile']]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h } });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage(); watch(p);
    await p.goto(`${base}/app/#/dashboard`);
    const list = p.getByTestId('open-list');
    await list.waitFor();
    const items = list.locator('[data-testid^="open-item-"]');
    ok(await items.count() === 50, `${tag}: רשימת הפתוחות — ${await items.count()} שורות במקום 50`);
    const more = p.getByTestId('open-list-more');
    ok(+(await more.getAttribute('data-hidden')) === pending - 50, `${tag}: מוסתרות ${await more.getAttribute('data-hidden')}`);
    ok((await more.textContent()).includes(`הצג עוד 50 (נותרו ${pending - 50})`), `${tag}: תווית ${await more.textContent()}`);
    const bb = await more.boundingBox(); ok(bb && bb.height >= (tag === 'mobile' ? 40 : 36), `${tag}: «הצג עוד» נמוך מהיעד (40px מובייל, 36px דסקטופ כמו כל size=sm): ${JSON.stringify(bb)}`);
    await noHScroll(p, `${tag} רשימה`); await aa(p, `${tag} רשימת הפתוחות`);
    if (out) await ctxShot(p, more, `${out}/long-lists-openlist-${tag}.png`);
    await more.click();
    ok(await items.count() === 100, `${tag}: אחרי «הצג עוד» — ${await items.count()}`);
    if (tag === 'mobile') {
      const t0 = Date.now();
      await p.getByRole('button', { name: 'הכול עדיין פתוח' }).click();
      await p.getByTestId('open-list-hidden-marked').waitFor();
      const ms = Date.now() - t0;
      ok(ms < 1500, `«הכול עדיין פתוח» ב-390px: ${ms}ms`);
      ok((await p.getByTestId('open-list-confirm').textContent()).includes(`(${pending})`), 'האישור לא כולל את כל הרשימה: ' + await p.getByTestId('open-list-confirm').textContent());
      ok((await p.getByTestId('open-list-hidden-marked').textContent()).includes(String(pending - 100)), 'הערת המוסתרות: ' + await p.getByTestId('open-list-hidden-marked').textContent());
      await aa(p, 'mobile אחרי סימון');
      if (out) await ctxShot(p, p.getByTestId('open-list-confirm'), `${out}/long-lists-hidden-marked-mobile.png`);
      await p.getByTestId('open-list-confirm').click();
      await list.waitFor({ state: 'detached', timeout: 30000 });
      ok((await api('/open-list')).pending.length === 0, 'השרת: נשארו פתוחות לאישור אחרי «הכול»');
    }
    await ctx.close();
  }
  // תור האישורים אחרי האישור: דף ראשון + «הצג עוד»; החיפוש על כל התור
  const qlen = (await api('/dashboard')).queue?.length ?? null;
  for (const [w, h, tag] of [[1366, 900, 'desktop'], [390, 844, 'mobile']]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h } });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage(); watch(p);
    await p.goto(`${base}/app/#/dashboard`);
    const qm = p.getByTestId('queue-more');
    await qm.waitFor();
    const card = p.getByTestId('queue-find').locator('xpath=ancestor::*[contains(@class,"rounded-2xl")][1]');   // עוגן יציב (הכפתור נעלם בחיפוש)
    const rowsShown = await card.locator('ul > li').count();
    ok(rowsShown === 50, `${tag}: תור — ${rowsShown} כרטיסים במקום 50`);
    const hidden = +(await qm.getAttribute('data-hidden'));
    ok(hidden > 0 && (qlen == null || hidden === qlen - 50), `${tag}: מוסתרות בתור ${hidden} (שרת ${qlen})`);
    await noHScroll(p, `${tag} תור`); await aa(p, `${tag} תור`);
    if (out) await ctxShot(p, qm, `${out}/long-lists-queue-${tag}.png`);
    // הלקוחה האחרונה — מחוץ לדף הראשון — נמצאת בחיפוש; «הצג עוד» נעלם כשהתוצאות פחות מדף
    const last = `לקוחה ${7000 + N - 1}`;
    ok(await card.getByText(last, { exact: true }).count() === 0, `${tag}: ${last} כבר בדף הראשון — הבדיקה לא מוכיחה דבר`);
    await p.getByTestId('queue-find').fill(String(7000 + N - 1));
    await card.getByText(last, { exact: true }).waitFor();
    ok(await qm.count() === 0, `${tag}: «הצג עוד» נשאר עם תוצאה אחת`);
    await p.getByTestId('queue-find').fill('');
    await qm.waitFor();
    await qm.click();
    ok(await card.locator('ul > li').count() === Math.min(100, 50 + hidden), `${tag}: תור אחרי «הצג עוד»`);
    await ctx.close();
  }
  ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
  console.log(`✓ רשימות ארוכות: פתוחות ${pending} ⇒ 50/100 + «הצג עוד» · «הכול עדיין פתוח» מסמן את כולן (גם המוסתרות) ⇒ אישור · תור 50 + «הצג עוד» · חיפוש מעבר לדף · 390px · AA · 0 שגיאות`);
} finally { await b.close(); srv.kill(); }
