// מנהל 500 (מבקר 315🟡 W): מודאל «תצוגה ואישור» בשרת גבי אמיתי (DEMO=1, dry-run) — מקלדת בלבד.
//   1) Tab מהפקד האחרון חוזר לראשון בתוך הדיאלוג (לא יוצא ל-BODY שמאחור); Shift+Tab מהראשון ⇒ האחרון.
//   2) Escape סוגר והמיקוד חוזר לכפתור «תצוגה ואישור» שפתח את החלון.
// דסקטופ ומובייל (390). דרישה: npm run build. הרצה: node e2e/app-modal-focus.mjs
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const PORT = 8271, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-modal-focus') });
const ok = (c, m) => { if (!c) throw new Error(m); };
await waitHealthy(base, srv);
const b = await launchChromium(chromium);
const inDialog = p => p.evaluate(() => { const d = document.querySelector('[role="dialog"]'); return !!d && d.contains(document.activeElement) && document.activeElement !== d; });
try {
  for (const [vp, size] of [['desktop', { width: 1280, height: 900 }], ['mobile', { width: 390, height: 844 }]]) {
    const ctx = await b.newContext({ viewport: size }); const p = await ctx.newPage();
    const errors = []; p.on('pageerror', e => errors.push(String(e)));
    await p.goto(`${base}/app/#/dashboard?token=${TOKEN}`);
    await p.getByTestId('kpis').waitFor();
    const btn = p.getByRole('button', { name: 'תצוגה ואישור' }).first();
    await btn.waitFor();
    await btn.focus(); await p.keyboard.press('Enter');
    const dlg = p.getByRole('dialog'); await dlg.waitFor();
    // ממתינים לנוסח מהשרת (השלד מוחלף) כדי שרשימת הפקדים יציבה
    await p.waitForFunction(() => !document.querySelector('[role="dialog"][aria-busy="true"]'));
    // 1) Tab קדימה: אחרי סיבוב מלא (יותר צעדים מפקדים) המיקוד עדיין בדיאלוג בכל צעד
    const n = await dlg.evaluate(d => d.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled])').length);
    ok(n > 1, `${vp}: אין פקדים בדיאלוג (${n})`);
    for (let i = 0; i < n + 3; i++) { await p.keyboard.press('Tab'); ok(await inDialog(p), `${vp}: Tab #${i + 1} יצא מהדיאלוג`); }
    for (let i = 0; i < n + 3; i++) { await p.keyboard.press('Shift+Tab'); ok(await inDialog(p), `${vp}: Shift+Tab #${i + 1} יצא מהדיאלוג`); }
    // 2) Escape ⇒ סגור, המיקוד על הכפתור שפתח
    await p.keyboard.press('Escape');
    await dlg.waitFor({ state: 'detached' });
    const back = await p.evaluate(() => document.activeElement?.textContent?.trim());
    ok(back === 'תצוגה ואישור', `${vp}: אחרי Escape המיקוד על «${back}» ולא על «תצוגה ואישור»`);
    ok(!errors.length, `${vp}: שגיאות דף: ${errors.join(' | ')}`);
    console.log(`✓ ${vp}: Tab/Shift+Tab נשארים בדיאלוג (${n} פקדים), Escape מחזיר מיקוד ל«תצוגה ואישור»`);
    await ctx.close();
  }
} finally { await b.close(); srv.kill(); }
