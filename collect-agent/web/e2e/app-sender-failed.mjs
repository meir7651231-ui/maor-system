// גבי עיצוב 28.12 (הכרעת Grok: מאומת / ממתין / נכשל; שרת `fd6a9ee3`, team/spec-sms-sender-status.md): «❌ אימות שם השולח נכשל»
// מהשדה האמיתי `sms.sender_status` — **בלי יירוט**. שרת אמיתי (dry-run, לא דמו — הדמו במסד בזיכרון) על קובץ DB זמני, שם שולח מאומת בקונפיג; בקרה: «✅ אומת». ואז נרשמת ב-DB אותה שורת audit
// שהשרת כותב כשספק ה-SMS דוחה את שם השולח (`note_sms_failure` ⇒ sms_providers_failed + "sender": true), והשרת עצמו מחשב «failed»
// (יחד עם sender_verified:true). /app/#/settings + /ui: תווית, «עד שהשם יאושר, התזכורות יוצאות במייל» + הסייג ללקוחות בלי מייל,
// «🚫 העלייה לאוויר חסומה», 390 בהיר+כהה, AA, ≥44px, בלי גלישה, 0 שגיאות. הרצה: node e2e/app-sender-failed.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { join } from 'node:path';
import { assertPortFree, tempDir, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, runPy } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8473, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
const DB = join(tempDir('gabi-sender-failed-'), 'gabi.db');
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, OWNER_API_TOKEN: TOKEN, DB_PATH: DB, SMS_SENDER_ID: 'StudioDemo', SMS_SENDER_VERIFIED: '1' }, stdio: srvStdio('server-app-sender-failed') });
const ok = (c, m) => { if (!c) throw new Error(m); };
await waitHealthy(base, srv);
const H = { Authorization: `Bearer ${TOKEN}` };
const sms = async () => (await (await fetch(base + '/settings', { headers: H })).json()).sms;
const s0 = await sms();
ok(s0.sender_status === 'verified' && s0.sender_verified === true, 'בקרה: השרת לא מתחיל מ-verified: ' + JSON.stringify(s0));
/** אותה שורה ש-`CollectService.note_sms_failure` כותב כשהספק דוחה את שם השולח — אחרי ה-SMS האחרון שיצא ואחרי הסימון. */
const rejectSender = () => runPy(`
import json, sqlite3, sys
from datetime import datetime, timedelta
c = sqlite3.connect(sys.argv[1])
xs = [c.execute("SELECT MAX(created_at) FROM messages WHERE direction='out' AND channel='sms'").fetchone()[0],
      c.execute("SELECT MAX(at) FROM audit").fetchone()[0]]
xs = [datetime.fromisoformat(x) for x in xs if x] or [datetime.now().astimezone()]
at = (max(xs) + timedelta(seconds=1)).isoformat(timespec="seconds")
c.execute("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)", (at, "system", "sms_providers_failed",
          json.dumps({"error": "Sender not approved", "account": True, "sender": True}, ensure_ascii=False)))
# מנהל 1080: מאז 85a99a62 «failed» נגזר מהדגל sms_sender_rejected ב-business_settings (_note_sender_rejected), לא משורת ה-audit
c.execute("INSERT OR REPLACE INTO business_settings(key,value,updated_at) VALUES(?,?,?)",
          ("sms_sender_rejected", json.dumps({"name": "StudioDemo", "at": at}), at))
c.commit()`, [DB]);
const errors = [];
const b = await launchChromium(chromium);
const LABEL = '❌ אימות שם השולח נכשל';
try {
  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const watch = (pg, pre) => {
      pg.on('pageerror', e => errors.push(`${pre} pageerror: ${e.message}`));
      pg.on('console', m => { if (m.type() === 'error') errors.push(`${pre} console: ${m.text()}`); });
      pg.on('response', x => { if (x.status() >= 400) errors.push(`${pre} ${x.status()} ${x.url()}`); });
    };
    // /app — בקרה (אמיתי) ואז נכשל
    for (const m of scheme === 'light' ? ['real', 'failed'] : ['failed']) {
      if (m === 'failed' && (await sms()).sender_status !== 'failed') {
        await rejectSender();
        const s1 = await sms();
        ok(s1.sender_status === 'failed' && s1.sender_verified === true, 'השרת לא חישב failed: ' + JSON.stringify(s1));
      }
      const p = await ctx.newPage(); watch(p, `${scheme}/${m}`);
      await p.goto(`${base}/app/#/settings`);
      const want = m === 'real' ? 'verified' : 'failed';
      await p.locator(`[data-testid="sender-status"][data-state="${want}"]`).waitFor();
      const st = p.getByTestId('sender-status');
      if (m === 'failed') {
        ok((await p.getByTestId('sender-status-label').innerText()).trim() === LABEL, `${scheme}: תווית`);
        ok(/עד שהשם יאושר, התזכורות יוצאות במייל במקום ב-SMS/.test(await st.innerText()) && /בלי כתובת מייל הן ממתינות/.test(await st.innerText()), `${scheme}: «${await st.innerText()}»`);
        ok(/^🚫 העלייה לאוויר חסומה עד האימות/.test((await p.getByTestId('sender-golive-block').innerText()).trim()), `${scheme}: חסימת עלייה`);
        ok(!/019|InforU/.test(await st.innerText()), `${scheme}: שם ספק בטקסט`);
        await st.evaluate(e => e.scrollIntoView({ block: 'center' }));
        const mm = await p.evaluate(measure390);
        ok(mm.pageScroll <= 0 && !mm.overflow.length && !mm.clipped.length && !mm.small.length, `${scheme}: 390 ${JSON.stringify(mm).slice(0, 300)}`);
        const { fails } = await scan(p);
        ok(!fails.length, `${scheme}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
        if (out) await p.getByLabel('שם השולח ב-SMS').locator('xpath=ancestor::*[contains(@class,"p-5")][1]')
          .screenshot({ path: `${out}/design-sender-failed-app-390-${scheme}.png` });
      } else ok(await p.getByTestId('sender-golive-block').count() === 0, `${scheme}: בקרה — חסימה במצב מאומת`);
      await p.close();
    }
    // /ui — שורה מעל הלוח
    const u = await ctx.newPage(); watch(u, `ui/${scheme}`);
    await u.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    await u.locator('[data-testid="ui-sender-status"][data-state="failed"]').waitFor();
    const us = u.getByTestId('ui-sender-status'), ut = await us.innerText();
    ok(ut.includes(LABEL) && /עד שהשם יאושר, התזכורות יוצאות במייל/.test(ut) && /בלי כתובת מייל הן ממתינות/.test(ut) && /להגדרות/.test(ut) && /העלייה לאוויר חסומה עד האימות/.test(ut), `/ui ${scheme}: «${ut}»`);
    await us.scrollIntoViewIfNeeded();
    const um = await u.evaluate(measure390);
    ok(um.pageScroll <= 0 && !um.overflow.length, `/ui ${scheme}: גלישה ${JSON.stringify(um.overflow.slice(0, 3))}`);
    const { fails: uf } = await scan(u);
    ok(!uf.length, `/ui ${scheme}: ניגודיות < AA: ` + JSON.stringify(uf.slice(0, 3)));
    if (out) await us.screenshot({ path: `${out}/design-sender-failed-ui-390-${scheme}.png` });
    await ctx.close();
  }
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-sender-failed: שרת אמיתי בלי יירוט — verified ⇒ (הספק דחה את השם) ⇒ sender_status «failed» + sender_verified:true ⇒ «❌ אימות שם השולח נכשל» + «עד שהשם יאושר… במייל» (+ סייג בלי מייל) + «🚫 העלייה לאוויר חסומה» ב-/app וב-/ui; 390 בהיר + כהה, AA, ≥44px, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
