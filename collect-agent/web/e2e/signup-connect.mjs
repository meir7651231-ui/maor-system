// גבי עיצוב 20.12 — מחקר H10 (R1/R2/R3/R7) במסך «חיבור חשבוניות» בהרשמה. מול שרת DEMO=1 אמיתי, בלי יירוט:
//  ממלאים את שלב 1 ⇒ שלב 2: בלי «בשלב הבא תדביק» · «אחרי ההרשמה, בהגדרות» · מדריך 3 צעדים מתקפל (סגור ⇒ פתוח,
//  «מוצג פעם אחת בלבד») · מסלול CSV («חיובים פתוחים») · שורת ההגנות (08:00–20:00, 24 שעות) · הערת המסלול של מאיר.
//  שלב הערוצים (25.12, H10 R5 נוסח): SMS נבחר ⇒ «עד שהאימות יסתיים, התזכורות יוצאות במייל…»; בלי SMS ⇒ לא מוצג.
//  390 בהיר: בלי גלישה/חיתוך, יעדים ≥44px, ניגודיות AA, 0 שגיאות. אפס יציאות (ההרשמה בבטא היא דמו).
// הרצה: node e2e/signup-connect.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8445, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-signup-connect') });
const ok = (c, m) => { if (!c) throw new Error(m); };
await waitHealthy(base, srv);
const ob = async () => (await (await fetch(base + '/outbox', { headers: { Authorization: `Bearer ${TOKEN}` } })).json()).messages.length;
const ob0 = await ob();
const errors = [];
const b = await launchChromium(chromium);
const check390 = async (p, tag) => {
  const m = await p.evaluate(measure390);
  ok(m.pageScroll <= 0 && !m.overflow.length, `${tag}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
  ok(!m.clipped.length, `${tag}: חיתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
  ok(!m.small.length, `${tag}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
  const { fails } = await scan(p);
  ok(!fails.length, `${tag}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
};
try {
  for (const scheme of ['light'])   /* Grok 21.12 (QA c72b7dc5): ל-/app אין מצב כהה (MVP בהיר-בלבד) ⇒ /app רק בבהיר; ב-/ui הכהה אמיתי ונשאר */ {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    p.on('response', x => { if (x.status() >= 400) errors.push(`${x.status()} ${x.url()}`); });
    await p.goto(`${base}/app/#/signup`);
    await p.getByLabel('שם מלא').fill('דנה בדיקה');
    await p.getByLabel('שם העסק').fill('סטודיו בדיקה');
    await p.getByLabel('מייל').fill('owner@example.com');
    await p.getByLabel('נייד').fill('050-1234567');
    await p.getByRole('button', { name: 'המשך' }).click();
    await p.getByRole('heading', { name: 'מאיפה מגיעות החשבוניות?' }).waitFor();
    const body = await p.locator('body').innerText();
    ok(!body.includes('בשלב הבא תדביק'), `${scheme}: הנוסח הישן (G1) עדיין במסך`);
    ok(/אחרי ההרשמה, בהגדרות/.test(await p.getByTestId('gi-key-when').innerText()), `${scheme}: R1`);
    ok(/עוד לא זמינה/.test(await p.getByTestId('gi-key-when').innerText()), `${scheme}: R1 — כנות על הבטא`);
    const guide = p.getByTestId('gi-key-guide');
    ok(!(await guide.evaluate(d => d.open)), `${scheme}: המדריך פתוח מראש (אמור להיות מתקפל)`);
    ok(!(await guide.locator('li').first().isVisible()), `${scheme}: צעדי המדריך גלויים כשסגור`);
    await check390(p, `${scheme} סגור`);
    if (out) await p.screenshot({ path: `${out}/design-signup-connect-390-${scheme}.png`, fullPage: true });
    await guide.locator('summary').click();
    const steps = await guide.locator('li').allInnerTexts();
    ok(steps.length === 3 && /כלים למפתחים/.test(steps[0]) && /מוצג פעם אחת בלבד/.test(steps[1]), `${scheme}: R2 ${JSON.stringify(steps)}`);
    ok(/חיובים פתוחים/.test(await p.getByTestId('gi-csv-route').innerText()), `${scheme}: R3`);
    const safe = await p.getByTestId('gi-safety').innerText();
    ok(/08:00 ל-20:00/.test(safe) && /24 השעות/.test(safe) && /שבת/.test(safe), `${scheme}: R7 ${safe}`);
    ok((await p.getByTestId('gi-plan-note').innerText()).includes('ייתכן שנדרש מסלול Best ומעלה ב-morning; יש לאמת מול הספק'), `${scheme}: הערת המסלול השתנתה`);
    await check390(p, `${scheme} פתוח`);
    if (out) await p.screenshot({ path: `${out}/design-signup-connect-390-${scheme}-guide.png`, fullPage: true });
    // ממשיכים לשלב 3 — הזרימה לא נשברה
    await p.getByRole('button', { name: 'המשך' }).click();
    await p.getByRole('heading', { name: 'איך לשלוח תזכורות?' }).waitFor();
    // גבי עיצוב 25.12 (H10 R5 נוסח, אמיתי מאז חיבורים §37): SMS נבחר ⇒ «עד שהאימות יסתיים, התזכורות יוצאות במייל»
    const sms = p.locator('label', { hasText: '📱 SMS' }).locator('input[type=checkbox]');
    const note = p.getByTestId('sms-verify-note');
    if (!(await sms.isChecked())) await sms.check();
    await note.waitFor();
    const nt = await note.innerText();
    ok(/עד שהאימות יסתיים, התזכורות יוצאות במייל/.test(nt) && /ללקוחות בלי כתובת מייל הן ממתינות/.test(nt) && !/וידאו|תעודה/.test(nt), `${scheme}: R5 «${nt}»`);
    await note.scrollIntoViewIfNeeded();
    await check390(p, `${scheme} R5`);
    if (out) await p.screenshot({ path: `${out}/design-signup-sms-verify-390-${scheme}.png`, fullPage: true });
    await sms.uncheck();
    ok(await note.count() === 0, `${scheme}: R5 מוצג בלי SMS`);
    await sms.check();
    await note.waitFor();
    await ctx.close();
  }
  ok(await ob() === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ signup-connect: H10 R1/R2/R3/R7 במסך החיבור — בלי «בשלב הבא», מדריך 3 צעדים מתקפל, מסלול CSV, שורת ההגנות, הערת המסלול נשמרה; 390 בהיר, AA, ≥44px, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
