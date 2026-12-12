// מנהל 682 (BACKLOG 681 → מעצב): ייבוא CSV מהמסך (/app/ ← הגדרות) שבו חשבוניות נקלטות **בלי מועד תשלום** — מול שרת
// DEMO=1 אמיתי, בלי יירוט. קודם: «✓ יובאו N חשבוניות» ותו לא ⇒ אף תזכורת לא יצאה ובעל העסק לא ידע.
//  • עמודת מועד בשם לא מזוהה («תאריך תשלום» — עמום בכוונה, 681) ⇒ כל השורות ב-no_due ⇒ אזהרה + המספרים + «העמודה לא זוהתה».
//  • קובץ שבו רק תא אחד ריק ⇒ «חשבונית אחת…» + רק המספר שלה + «מלאו בשורות האלה».
//  • קובץ תקין («תאריך פירעון») ⇒ אין אזהרה. דסקטופ + 390px בלי גלילה רוחבית, AA, 0 שגיאות.
// הרצה: node e2e/app-csv-no-due.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8407, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-csv-no-due') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const csv = rows => Buffer.from(rows.join('\n') + '\n', 'utf8');
const ALL = csv(['מספר חשבונית,שם לקוח,טלפון,סכום,תאריך תשלום', '9611,בלי מועד א,050-0000611,300,2026-10-01', '9612,בלי מועד ב,050-0000612,410,2026-10-02']);
const ONE = csv(['מספר חשבונית,שם לקוח,טלפון,סכום,תאריך פירעון', '9621,עם מועד,050-0000621,300,2026-10-01', '9622,תא ריק,050-0000622,410,']);
// 3a8f8b1a: «תאריך תשלום» עם מועד עתידי ⇒ השרת מפרש כמועד ומחזיר due_guessed ⇒ שורת «בדקו» במסך
const GUESS = csv(['מספר חשבונית,שם לקוח,טלפון,סכום,תאריך תשלום', '9641,מועד בעתיד,050-0000641,300,2027-06-30']);
const GOOD = csv(['מספר חשבונית,שם לקוח,טלפון,סכום,תאריך פירעון', '9631,תקין,050-0000631,300,2026-10-01']);

await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  for (const [w, h, tag] of [[1366, 900, 'desktop'], [390, 844, 'mobile']]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h } });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    p.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
    await p.goto(`${base}/app/#/settings`);
    const input = p.getByLabel('קובץ CSV');
    await input.waitFor({ state: 'attached' });
    const res = p.getByTestId('csv-result'), warn = p.getByTestId('csv-no-due');
    const upload = async (name, buffer, n) => {
      const done = p.waitForResponse(r => r.url().endsWith('/settings/source/csv') && r.request().method() === 'POST');
      await input.setInputFiles({ name, mimeType: 'text/csv', buffer });
      const body = await (await done).json();
      await p.waitForFunction(k => new RegExp(`יובאו\\s*${k}\\s*חשבוניות`).test(document.querySelector('[data-testid=csv-result]')?.textContent || ''), n);
      return body;
    };
    // 1) כל הקובץ בלי מועד (שם עמודה לא מזוהה)
    const r1 = await upload('no-due-all.csv', ALL, 2);
    ok(JSON.stringify(r1.no_due) === JSON.stringify(['9611', '9612']), 'השרת: ' + JSON.stringify(r1.no_due));
    await warn.waitFor();
    const t1 = await warn.textContent();
    ok(t1.includes('2 חשבוניות נקלטו בלי מועד תשלום — לא תצא עליהן תזכורת'), 'כותרת: ' + t1);
    ok(t1.includes('9611') && t1.includes('9612'), 'המספרים: ' + t1);
    ok(t1.includes('נראה שעמודת המועד בקובץ לא זוהתה') && t1.includes('«תאריך לתשלום»'), 'הנחיה: ' + t1);
    ok(await warn.getAttribute('role') === 'alert', 'האזהרה אינה role=alert');
    await res.evaluate(e => e.scrollIntoView({ block: 'center' }));
    const { fails } = await scan(p); ok(!fails.length, `ניגודיות < AA (${tag}): ` + JSON.stringify(fails.slice(0, 3)));
    ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `גלילה רוחבית: ${tag}`);
    if (out) await res.screenshot({ path: `${out}/csv-no-due-${tag}.png` });
    // 2) רק תא אחד ריק
    const r2 = await upload('no-due-one.csv', ONE, 2);
    ok(JSON.stringify(r2.no_due) === JSON.stringify(['9622']), 'השרת: ' + JSON.stringify(r2.no_due));
    await p.waitForFunction(() => /חשבונית אחת/.test(document.querySelector('[data-testid=csv-no-due]')?.textContent || ''));
    const t2 = await warn.textContent();
    ok(t2.includes('חשבונית אחת נקלטה בלי מועד תשלום — לא תצא עליה תזכורת') && t2.includes('9622') && !t2.includes('9621'), 'תא ריק: ' + t2);
    ok(t2.includes('מלאו בשורות האלה') && !t2.includes('לא זוהתה'), 'הנחיה לתא ריק: ' + t2);
    ok(!r1.due_guessed && await p.getByTestId('csv-due-guessed').count() === 0, 'מועדי עבר ⇒ אסור לפרש כמועד: ' + r1.due_guessed);
    // 2ב) «תאריך תשלום» עתידי ⇒ פורש כמועד ⇒ שורת «בדקו שזה נכון», בלי אזהרת «בלי מועד»
    const rg = await upload('guessed.csv', GUESS, 1);
    ok(rg.due_guessed === 'תאריך תשלום' && rg.no_due.length === 0, 'השרת: ' + JSON.stringify({ g: rg.due_guessed, nd: rg.no_due }));
    const dg = p.getByTestId('csv-due-guessed'); await dg.waitFor();
    const tg = await dg.textContent();
    ok(tg.includes('העמודה «תאריך תשלום» נקראה כמועד התשלום') && tg.includes('ולא התאריך שבו כבר שולם') && tg.includes('«תאריך לתשלום»'), 'שורת due_guessed: ' + tg);
    ok(await warn.count() === 0, 'אזהרת «בלי מועד» כשהמועד פורש');
    { const { fails } = await scan(p); ok(!fails.length, `ניגודיות < AA (due_guessed, ${tag}): ` + JSON.stringify(fails.slice(0, 3))); }
    ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `גלילה רוחבית (due_guessed): ${tag}`);
    if (out) await res.screenshot({ path: `${out}/csv-due-guessed-${tag}.png` });
    // Grok 12.12: גם המסך כולו ברוחב 390 (לא רק האלמנט) — כפי שבעל העסק רואה אותו
    if (out && tag === 'mobile') { await dg.evaluate(e => e.scrollIntoView({ block: 'center' })); await p.screenshot({ path: `${out}/design-csv-due-guessed-390-screen.png` }); }
    // 3) קובץ תקין ⇒ האזהרה נעלמת
    const r3 = await upload('good.csv', GOOD, 1);
    ok(Array.isArray(r3.no_due) && r3.no_due.length === 0, 'השרת: ' + JSON.stringify(r3.no_due));
    ok(await warn.count() === 0, 'אזהרת «בלי מועד» על קובץ תקין');
    ok(await p.getByTestId('csv-due-guessed').count() === 0, 'שורת due_guessed על קובץ תקין');
    // 4) מנהל 744 (743): «01N» קיימת, ואותו קובץ אחרי שמירה ב-Excel («N» בלי האפס) ⇒ השרת מעדכן את הקיימת ומחזיר
    //    number_aliases ⇒ המסך מראה את הקישור בין שני המספרים (קודם: «✓ יובאו 1 חשבוניות» ותו לא)
    const zn = tag === 'desktop' ? '9651' : '9661';
    const row = n => csv(['מספר חשבונית,שם לקוח,טלפון,סכום,תאריך פירעון', `${n},אפס מוביל ${tag},050-0000${zn.slice(1)},800,2026-10-01`]);
    const rz0 = await upload('zero-orig.csv', row('0' + zn), 1);
    ok(Array.isArray(rz0.number_aliases) && rz0.number_aliases.length === 0, 'השרת (מקור): ' + JSON.stringify(rz0.number_aliases));
    const na = p.getByTestId('csv-number-aliases');
    ok(await na.count() === 0, 'שורת הקישור על קובץ בלי התאמה');
    const rz = await upload('zero-excel.csv', row(zn), 1);
    ok(JSON.stringify(rz.number_aliases) === JSON.stringify([{ file: zn, existing: '0' + zn }]), 'השרת: ' + JSON.stringify(rz.number_aliases));
    await na.waitFor();
    const tz = await na.textContent();
    ok(tz.includes('חשבונית אחת בקובץ זוהתה כחשבונית שכבר קיימת אצל גבי — היא עודכנה, ולא נוסף חוב חדש'), 'כותרת הקישור: ' + tz);
    ok(tz.includes(`בקובץ ${zn}`) && tz.includes(`אצל גבי 0${zn}`) && tz.includes('תקנו את המספר בקובץ וייבאו שוב'), 'שורת הקישור: ' + tz);
    ok(await na.getAttribute('role') === 'status', 'שורת הקישור אינה role=status');
    await res.evaluate(e => e.scrollIntoView({ block: 'center' }));
    { const { fails } = await scan(p); ok(!fails.length, `ניגודיות < AA (number_aliases, ${tag}): ` + JSON.stringify(fails.slice(0, 3))); }
    ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `גלילה רוחבית (number_aliases): ${tag}`);
    if (out) await res.screenshot({ path: `${out}/csv-number-aliases-${tag}.png` });
    // קובץ תקין אחריו ⇒ השורה נעלמת
    await upload('good.csv', GOOD, 1);
    ok(await na.count() === 0, 'שורת הקישור נשארה אחרי קובץ תקין');
    await ctx.close();
  }
  ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
  console.log('✓ ייבוא CSV בלי מועד: כל הקובץ ⇒ אזהרה + מספרים + «העמודה לא זוהתה» · תא ריק ⇒ «חשבונית אחת» · «תאריך תשלום» עתידי ⇒ «נקראה כמועד התשלום — בדקו» · קובץ תקין ⇒ בלי אזהרה · אפס מוביל שנמחק ⇒ «זוהתה כחשבונית שכבר קיימת» + שני המספרים · 390px · AA · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
