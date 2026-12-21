// גבי עיצוב 20.12 — H10 · R4 (G6): כיסוי פרטי הקשר בהגדרות. מול שרת DEMO=1 אמיתי, בלי יירוט:
//  (1) בכניסה: «📇 מתוך N חשבוניות פתוחות: X עם נייד · Y מייל בלבד · Z בלי פרטי קשר» — זהה בדיוק ל-GET /contact-coverage.
//  (2) ייבוא CSV עם שורות בלי נייד (קווי / ריק) ⇒ בתוצאת הייבוא אותה שורה מ-`contacts`, ורמז «לא תצא תזכורת… איך משלימים».
//      המצב הקיים מוסתר כל עוד תוצאת הייבוא מוצגת (לא שתי ספירות במסך).
//  390 + דסקטופ 1366 · בהיר ב-390: בלי גלישה/חיתוך, יעדים ≥44px, ניגודיות AA, 0 שגיאות, אפס יציאות.
// הרצה: node e2e/app-contact-coverage.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8447, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-contact-coverage') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async p => { const r = await fetch(base + p, { headers: H }); ok(r.ok, `${p}: ${r.status}`); return r.json(); };
const line = c => `מתוך ${c.invoices === 1 ? 'חשבונית פתוחה אחת' : `${c.invoices} חשבוניות פתוחות`}: ${c.sms} עם נייד · ${c.email_only} מייל בלבד · ${c.none} בלי פרטי קשר`;
// נתוני דמו מסומנים בלבד (שער הבטא חוסם טלפון קווי אמיתי): מייל בלבד · נייד · ושורה בלי שום פרט — הייבוא דוחה אותה
// («אין טלפון ואין מייל»), ולכן «בלי פרטי קשר» בא מנתוני הדמו שסונכרנו קודם; הבדיקה משווה תמיד ל-`contacts` שהשרת החזיר.
const CSV = n => Buffer.from(['מספר חשבונית,שם לקוח,טלפון,מייל,סכום,תאריך לתשלום',
  `97${n}1,מייל בלבד,,c97${n}1@example.com,300,2026-12-01`, `97${n}2,בלי פרטים,,,410,2026-12-02`, `97${n}3,עם נייד,050-00007${n}3,,250,2026-12-03`].join('\n') + '\n', 'utf8');

await waitHealthy(base, srv);
const ob0 = (await api('/outbox')).messages.length;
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
    // (1) מצב קיים
    const before = await api('/contact-coverage');
    ok(before.invoices > 0, 'בדמו אין חשבוניות פתוחות: ' + JSON.stringify(before));
    await p.goto(`${base}/app/#/settings`);
    const src = p.getByTestId('source-contacts');
    await src.waitFor();
    const t0 = await src.innerText();
    ok(t0.includes(line(before)), `${tag}: מצב קיים «${t0}» מול השרת «${line(before)}»`);
    ok((await src.getByTestId('source-contacts-hint').count()) === (before.none > 0 ? 1 : 0), `${tag}: רמז לא תואם ל-none=${before.none}`);
    await src.evaluate(e => e.scrollIntoView({ block: 'center' }));
    await check(p, `${tag} קיים`, w === 390);
    if (out) await src.screenshot({ path: `${out}/design-contact-coverage-source-${tag}.png` });
    // (2) ייבוא
    const done = p.waitForResponse(r => r.url().endsWith('/settings/source/csv') && r.request().method() === 'POST');
    await p.getByLabel('קובץ CSV').setInputFiles({ name: 'coverage.csv', mimeType: 'text/csv', buffer: CSV(i) });
    const body = await (await done).json();
    ok(body.contacts && body.contacts.none >= 1 && body.contacts.email_only >= 1, 'השרת: ' + JSON.stringify(body).slice(0, 400));
    const res = p.getByTestId('csv-contacts');
    await res.waitFor();
    const t1 = await res.innerText();
    ok(t1.includes(line(body.contacts)), `${tag}: אחרי ייבוא «${t1}» מול «${line(body.contacts)}»`);
    const hint = await res.getByTestId('csv-contacts-hint').innerText();
    const lead = body.contacts.none === 1 ? 'לחשבונית אחת' : `ל-${body.contacts.none} החשבוניות`;
    ok(hint.startsWith(`${lead} בלי פרטי קשר לא תצא תזכורת`) && /במערכת החשבוניות/.test(hint) && /קווי/.test(hint), `${tag}: רמז «${hint}»`);
    ok(await res.getAttribute('data-tone') === 'warn' && await res.getAttribute('role') === 'status', `${tag}: טון/role`);
    ok(await p.getByTestId('source-contacts').count() === 0, `${tag}: שתי ספירות במסך`);
    await res.evaluate(e => e.scrollIntoView({ block: 'center' }));
    await check(p, `${tag} ייבוא`, w === 390);
    if (out) await p.getByTestId('csv-result').screenshot({ path: `${out}/design-contact-coverage-import-${tag}.png` });
    await ctx.close();
  }
  ok((await api('/outbox')).messages.length === ob0, 'משהו יצא ללקוח');
  ok(!errors.length, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ app-contact-coverage: H10·R4 — מצב קיים = GET /contact-coverage, אחרי ייבוא = contacts + רמז «לא תצא תזכורת», ספירה אחת במסך; 390 בהיר + דסקטופ, AA, ≥44px, אפס יציאות, 0 שגיאות');
} finally { await b.close(); srv.kill(); }
