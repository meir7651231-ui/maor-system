// מנהל 574 (STATUS «הבא» QA: e2e לתיבת האישור של 565): מסך ההגדרות ב-/app/ מול שרת גבי אמיתי (DEMO=1, dry-run).
// בעל העסק משנה את שם העסק לשם שהמסווג מסמן כפרסומי («מבצע 50%») ⇒ «שמירה» ⇒ 422 מהשרת, שום דבר לא נשמר, ותיבת
// האישור (data-testid=promo-ack) מופיעה עם ההסבר — בלי שם השדה הטכני. סימון «זה השם האמיתי» ⇒ «שמירה» ⇒ השם נשמר
// בשרת, נרשם מי/מתי (audit business_name_promo_ack), התיבה נעלמת. חד-פעמי: שמירה נוספת (שדה אחר) לא מבקשת שוב אישור.
// שם מסומן **אחר** ⇒ התיבה חוזרת. ויתור על חוב בשם («מחילה על חובות») ⇒ נדחה גם עם האישור (לא ניתן לאישור).
// דסקטופ + 390px, אפס שגיאות קונסולה מלבד ה-422 הצפויים (נספרים ומוצלבים), בלי גלילה רוחבית.
// דרישה: npm run build. הרצה: node e2e/app-promo-ack.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, assertPortFree } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = new URL('../..', import.meta.url).pathname;
const out = process.argv[2];
const ok = (c, m) => { if (!c) throw new Error(m); };
const PORT = 8187, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
// האישור חד-פעמי לשם המדויק ⇒ כל ויופורט עם שם מסומן משלו (אחרת המובייל יורש את האישור של הדסקטופ)
const NAMES = { desktop: ['מבצע 50%', 'הנחה מיוחדת'], mobile: ['מבצע 30%', 'מבצע 20%'] }, WAIVER = 'מחילה על חובות';
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: root, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN, PORT: String(PORT) }, stdio: srvStdio('server-promo-ack') });
const H = { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' };
const settings = async () => (await fetch(`${base}/settings`, { headers: H })).json();
const acks = async () => (await (await fetch(`${base}/audit`, { headers: H })).json()).filter(a => a.action === 'business_name_promo_ack');
const b = await launchChromium(chromium); const errors = [];
let expected422 = 0, console422 = 0;
try {
  await waitHealthy(base, srv);
  const orig = await settings();
  ok(orig.business_name && !orig.business_name_promo?.needs_ack, 'שם הדמו לא אמור לדרוש אישור: ' + JSON.stringify(orig.business_name_promo));
  for (const [name, vp] of [['desktop', { width: 1366, height: 900 }], ['mobile', { width: 390, height: 844 }]]) {
    // כל ויופורט מתחיל משם הדמו הנקי (השם האמיתי חוזר דרך ה-API; שם לא מסומן ⇒ בלי אישור)
    const reset = await fetch(`${base}/settings`, { method: 'PUT', headers: H, body: JSON.stringify({ business_name: orig.business_name }) });
    ok(reset.ok, `${name}: איפוס השם ${reset.status} ${await reset.text()}`);
    const [FLAGGED, OTHER] = NAMES[name];
    const acksBefore = (await acks()).length;
    const p = await b.newPage({ viewport: vp });
    p.on('pageerror', e => errors.push(String(e)));
    p.on('console', m => {
      if (m.type() !== 'error' || /fonts\.g/.test(m.text())) return;
      if (/status of 422/.test(m.text())) { console422++; return; }   // מוצלב מול expected422 בסוף
      errors.push(m.text());
    });
    p.on('response', r => { if (r.status() >= 400 && !(r.status() === 422 && /\/settings$/.test(r.url()) && r.request().method() === 'PUT')) errors.push(`${r.status()} ${r.request().method()} ${r.url()}`); });
    await p.goto(`${base}/app/#/settings?token=${TOKEN}`);
    await p.waitForSelector('[data-testid="settings-live"][data-loaded="1"]');
    const nameBox = p.getByLabel('שם העסק (פותח כל הודעה)');
    const save = p.getByTestId('settings-save');
    ok(await p.getByTestId('promo-ack').count() === 0, `${name}: תיבת האישור מוצגת לשם רגיל`);

    // 1) שם מסומן ⇒ 422, כלום לא נשמר, התיבה מופיעה עם הסבר בעברית (בלי שם השדה הטכני)
    await nameBox.fill(FLAGGED);
    const r1 = p.waitForResponse(r => /\/settings$/.test(r.url()) && r.request().method() === 'PUT');
    await save.click(); expected422++;
    const st1 = (await r1).status();
    ok(st1 === 422, `${name}: שם פרסומי בלי אישור ⇒ ${st1}, לא 422`);
    const box = p.getByTestId('promo-ack');
    await box.waitFor();
    const txt = await box.innerText();
    ok(/פרסומת/.test(txt) && /ממתינות/.test(txt), `${name}: הסבר חסר בתיבה: ${txt}`);
    ok(!/business_name_promo_ack/.test(txt), `${name}: שם השדה הטכני דלף לתיבה`);
    // מנהל 574: שורת השגיאה ליד «שמירה» — קצרה, מפנה לתיבה, בלי שם השדה הטכני ובלי לשכפל את ההסבר
    const errTxt = await p.getByTestId('settings-error').innerText();
    ok(/בתיבה/.test(errTxt) && !/business_name_promo_ack|30א/.test(errTxt), `${name}: שורת השגיאה: ${errTxt}`);
    ok((await settings()).business_name === orig.business_name, `${name}: השם נשמר בלי אישור`);
    ok((await acks()).length === acksBefore, `${name}: נרשם אישור בלי סימון`);
    ok(await p.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 0, `${name}: גלילה רוחבית (תיבה)`);
    if (out) await p.screenshot({ path: `${out}/app-promo-ack-${name}.png`, fullPage: true });

    // 2) סימון «זה השם האמיתי» ⇒ שמירה ⇒ נשמר + נרשם מי/מתי, התיבה נעלמת
    await p.getByTestId('promo-ack-check').check();
    ok(await save.isEnabled(), `${name}: «שמירה» כבויה אחרי סימון האישור`);
    await save.click();
    await p.getByText('✓ נשמר בשרת').first().waitFor();
    await box.waitFor({ state: 'detached' });
    const s1 = await settings();
    ok(s1.business_name === FLAGGED && s1.business_name_promo?.needs_ack === false, `${name}: אחרי האישור: ${JSON.stringify(s1.business_name_promo)} ${s1.business_name}`);
    const a1 = await acks();
    ok(a1.length === acksBefore + 1, `${name}: audit business_name_promo_ack לא נרשם פעם אחת (${a1.length - acksBefore})`);
    ok(await nameBox.inputValue() === FLAGGED, `${name}: הטופס לא מציג את השם שנשמר`);

    // 3) חד-פעמי: שמירה של שדה אחר לא מבקשת אישור שוב
    const owner = p.getByLabel('שם לחתימה');
    const prevOwner = await owner.inputValue();
    const nextOwner = prevOwner ? prevOwner + ' א' : 'בעלת העסק';
    await owner.fill(nextOwner);
    // מנהל 577: מחכים לתשובת ה-PUT ולסוף השמירה — ההודעה «✓ נשמר בשרת» של שלב 2 עוד על המסך ולא מעידה על כלום
    const r3 = p.waitForResponse(r => /\/settings$/.test(r.url()) && r.request().method() === 'PUT');
    await save.click();
    ok((await r3).status() === 200, `${name}: שמירת שם החתימה נכשלה`);
    await p.waitForFunction(() => document.querySelector('[data-testid="settings-save"]')?.disabled);   // נשמר ⇒ אין מה לשמור
    ok(await p.getByTestId('promo-ack').count() === 0, `${name}: אישור התבקש שוב לאותו שם`);
    const s2 = await settings();
    ok(JSON.stringify(s2).includes(nextOwner), `${name}: שם החתימה לא נשמר`);

    // 4) שם מסומן אחר ⇒ אישור חדש (התיבה חוזרת, הסימון הקודם לא נגרר)
    await nameBox.fill(OTHER);
    await save.click(); expected422++;
    await p.getByTestId('promo-ack').waitFor();
    ok(!(await p.getByTestId('promo-ack-check').isChecked()), `${name}: הסימון הקודם נגרר לשם חדש`);
    ok((await settings()).business_name === FLAGGED, `${name}: שם מסומן אחר נשמר בלי אישור`);

    // 5) ויתור על חוב בשם — לא ניתן לאישור גם עם הסימון
    await nameBox.fill(WAIVER);
    if (await p.getByTestId('promo-ack-check').count()) await p.getByTestId('promo-ack-check').check();
    if (await save.isEnabled()) {
      await save.click(); expected422++;
      await p.getByTestId('settings-error').waitFor();
    }
    ok((await settings()).business_name === FLAGGED, `${name}: שם עם ויתור על חוב נשמר`);
    ok((await acks()).length === acksBefore + 1, `${name}: נרשם אישור לשם עם ויתור`);
    ok(await p.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 0, `${name}: גלילה רוחבית`);
    await p.close();
  }
  ok(console422 <= expected422, `422 בקונסולה (${console422}) מעבר לצפוי (${expected422})`);
  ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
  console.log(`✓ app-promo-ack: שם פרסומי ⇒ תיבת אישור (422 ×${expected422} צפויים), אישור ⇒ נשמר+audit, חד-פעמי, שם אחר ⇒ שוב, ויתור לא ניתן לאישור (דסקטופ+390), אפס שגיאות`);
} finally { await b.close(); srv.kill(); }
