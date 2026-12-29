/**
 * סמוק «רישום שטח» — public/shetach בדפדפן אמיתי: טפסים, חישובים, סינון, עריכה, מחיקה, ייצוא, משימות, קניות,
 * כפתור חזרה, פתיחה מחדש כשהשרת כבוי לגמרי, רוחבי מסך, ובידוד מאורביט. דורש build קודם.
 */
import { chromium } from 'playwright-core';
import { createServer } from 'http';
import { readFileSync, existsSync, statSync, mkdtempSync } from 'fs';
import { join, extname, dirname } from 'path';
import { tmpdir } from 'os';
import { fileURLToPath } from 'url';

const DIST = join(dirname(fileURLToPath(import.meta.url)), '..', 'dist');
const CHROME = process.env.CHROME_PATH ?? '/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
const SHOTS = process.env.SHOTS_DIR ?? '';
const PORT = 8247;
const URL0 = `http://localhost:${PORT}/shetach/`;
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.webmanifest': 'application/manifest+json', '.woff2': 'font/woff2' };

let server = null;
const up = () => new Promise((r) => {
  server = createServer((req, res) => {
    const path = decodeURIComponent(req.url.split('?')[0]);
    let p = join(DIST, path.endsWith('/') ? path + 'index.html' : path);
    if (!existsSync(p) || !statSync(p).isFile()) { res.statusCode = 404; res.end('404'); return; }
    res.setHeader('Content-Type', MIME[extname(p)] ?? 'application/octet-stream');
    res.end(readFileSync(p));
  });
  server.listen(PORT, r);
});
const down = () => new Promise((r) => { server.close(r); server.closeAllConnections(); });

let passed = 0, failed = 0;
const ok = (name, cond, extra = '') => { if (cond) { passed++; console.log('✅ ' + name); } else { failed++; console.log('❌ ' + name + ' ' + extra); } };
const errors = [];
const outside = [];

const profile = mkdtempSync(join(tmpdir(), 'shetach-'));
const NOW = new Date('2026-12-30T21:30:30Z'); // 23:30 בישראל
const TABLET = { width: 800, height: 1280 };
async function open(extra = {}) {
  const ctx = await chromium.launchPersistentContext(profile, {
    executablePath: CHROME, viewport: TABLET, hasTouch: true, locale: 'he-IL', timezoneId: 'Asia/Jerusalem', acceptDownloads: true,
    args: ['--no-sandbox', '--host-resolver-rules=MAP meorhachessed.com 127.0.0.1'], ...extra,
  });
  ctx.on('request', (r) => { if (!r.url().startsWith(`http://localhost:${PORT}/`) && !r.url().startsWith('blob:')) outside.push(r.url()); });
  await ctx.clock.setFixedTime(NOW);
  const pg = ctx.pages()[0] ?? await ctx.newPage();
  watch(pg);
  return [ctx, pg];
}
function watch(pg) {
  pg.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
  pg.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
}

await up();
let [ctx, pg] = await open();
const text = async () => (await pg.locator('#app').innerText()).replace(/[\u2068\u2069]/g, '').replace(/ +/g, ' ');
const tap = (name, nth = 0) => pg.locator('.dialog:visible, #app').last().getByRole('button', { name, exact: true }).nth(nth).tap();
const inp = (label) => pg.getByLabel(label, { exact: true });
const count = () => pg.locator('.row').count();
const shot = async (n) => { if (SHOTS) await pg.screenshot({ path: join(SHOTS, n + '.png') }); };
const time = async (h, m) => { await pg.locator('.dialog .cells button', { hasText: new RegExp(`^${h}$`) }).first().tap(); await pg.locator('.dialog .cells button', { hasText: new RegExp(`^${m}$`) }).last().tap(); await tap('אישור'); };
const picks = async (name) => { await pg.locator('.options').getByRole('button', { name, exact: true }).tap(); };

/* ── אורביט לפני: הדף הראשי נטען, ומה ששמור שם לא משתנה ── */
await pg.goto(`http://localhost:${PORT}/`);
await pg.waitForSelector('main, form, #root > *', { timeout: 20000 });
await pg.evaluate(() => localStorage.setItem('maor_probe', 'x'));
const orbitKeys = () => pg.evaluate(async () => JSON.stringify([Object.keys(localStorage).sort(), localStorage.getItem('maor_probe'), (await indexedDB.databases()).map((d) => d.name).filter((n) => n !== 'fieldlog').sort()]));
await pg.waitForTimeout(1500);
const orbitBefore = await orbitKeys();
errors.length = 0; outside.length = 0;

/* ── פתיחה ראשונה ── */
await pg.goto(URL0);
await pg.getByText('✓ הדף שמור במכשיר').waitFor({ timeout: 15000 });
ok('נפתח ריק ומוכן לאופליין', (await text()).includes('אין רישומים ביום הזה'));
await tap('ייצוא כל הרישומים ושיתוף');
ok('אין מה לייצא', await pg.getByText('אין מה לייצא').isVisible());
await tap('אישור');

/* ── שעות ── */
await tap('שעות עבודה'); await tap('שמירה');
ok('שעות: חובה עובד', (await text()).includes('צריך לבחור עובד'));
await tap('בחירת עובד  ▼');
ok('רשימת העובדים', (await pg.locator('.options button').allInnerTexts()).join() === 'דימי,לאלי,מאיר,אחר');
await picks('דימי'); await tap('שמירה');
ok('שעות: חובה כניסה ויציאה', (await text()).includes('צריך לבחור שעת כניסה ושעת יציאה'));
await tap('שעת כניסה: --:--'); await shot('time'); await time(22, '00');
await tap('שעת יציאה: --:--'); await time(22, '00'); await tap('שמירה');
ok('שעות זהות נדחות', (await text()).includes('זהות'));
await tap('שעת יציאה: 22:00'); await time(6, 20);
ok('משמרת שעוברת חצות מחושבת', (await text()).includes('סך הכול 8:20 שעות, יציאה למחרת'));
await tap('בלי אתר  ▼'); await picks('בויאן');
await shot('hours'); await tap('שמירה');
await pg.getByText('נשמר', { exact: true }).waitFor();
ok('משמרת לילה נשמרה', await count() === 1 && (await text()).includes('דימי: 8:20 שעות') && (await text()).includes('כניסה 22:00, יציאה 06:20 למחרת, אתר: בויאן'), await text());

await tap('שעות עבודה');
ok('האתר מתמלא מהרישום האחרון', (await text()).includes('בויאן ▼'));
await tap('מספר שעות'); await tap('בחירת עובד  ▼'); await picks('אחר'); await tap('שמירה');
ok('אחר: חובה שם', (await text()).includes('צריך לכתוב את שם העובד'));
await inp('שם העובד').fill('יוסי');
for (const bad of ['', '.', '0', '25', '1.234', '1.250', 'abc']) { await inp('מספר שעות').fill(bad); await tap('שמירה'); ok(`שעות '${bad}' נדחות`, await pg.locator('.error').innerText() !== '' && await pg.locator('h1').isVisible()); }
await inp('מספר שעות').fill('7,5'); await tap('בויאן  ▼'); await picks('בלי אתר'); await tap('שמירה');
await pg.locator('.row').nth(1).waitFor();
ok('שעות ידניות, חדש למעלה', (await pg.locator('.row').first().innerText()).includes('7.5 שעות'));

/* ── הוצאה בלי סכום, ואז השלמה ── */
await tap('הוצאה'); await tap('שמירה');
ok('הוצאה: חובה מה קנית', (await text()).includes('צריך לכתוב מה קנית'));
ok('הוצאה ראשונה לא ממולאת מראש', (await text()).includes('בלי אתר ▼') && await pg.locator('.choice .on').count() === 0);
await inp('מה קנית').fill('ברגים, "8 מ״מ"'); await tap('אשראי'); await inp('ספק').fill('ACE'); await tap('בלי אתר  ▼'); await picks('בויאן');
await shot('expense'); await tap('שמירה'); await pg.locator('.row').nth(2).waitFor();
ok('סכום חסר מוצג', await pg.locator('.missing').count() === 1);
const stamp = await pg.locator('.row .kind').first().innerText();
await tap('עריכה', 0); await inp('סכום בשקלים').fill('.'); await tap('שמירה');
ok('סכום לא תקין נדחה', (await text()).includes('הסכום לא תקין'));
await inp('סכום בשקלים').fill('1,250.90'); await tap('שמירה'); await pg.locator('.row').nth(2).waitFor();
ok('הסכום הושלם באותה שורה ובאותה שעה', await count() === 3 && await pg.locator('.missing').count() === 0 && (await text()).includes('1,250.90 ₪') && await pg.locator('.row .kind').first().innerText() === stamp);

/* ── רישום ליום קודם, וסינון ── */
await tap('הוצאה');
ok('תשלום ואתר מתמלאים מהאחרון', (await text()).includes('בויאן ▼') && await pg.locator('.choice .on').innerText() === 'אשראי');
await tap('אשראי'); await inp('מה קנית').fill('=דלק');
const y = new Date(NOW - 864e5);
const il = (d, o) => new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Jerusalem', ...o }).format(d);
await pg.locator('button', { hasText: /^יום / }).first().tap(); await shot('date');
if (il(y, { month: 'numeric' }) !== il(NOW, { month: 'numeric' })) await tap('הקודם');
await pg.locator('.dialog .cells button', { hasText: new RegExp(`^${il(y, { day: 'numeric' })}$`) }).tap();
await tap('שמירה'); await pg.getByText('=דלק').waitFor();
ok('רישום של אתמול מוצג ביום שלו', await count() === 1);
await tap('היום'); ok('סינון להיום', await count() === 3);
ok('אין יום הבא', await pg.getByRole('button', { name: 'הבא' }).isDisabled());
await tap('הקודם'); ok('היום הקודם', await count() === 1);
await tap('כל הימים'); ok('כל הימים', await count() === 4);
await tap('היום');

/* ── קבלת כסף ── */
await tap('קבלת כסף'); await tap('שמירה');
ok('קבלה: חובה ממי', (await text()).includes('צריך לכתוב ממי התקבל הכסף'));
await inp('ממי התקבל').fill('משה כהן'); await tap('שמירה'); await pg.getByText('מאת').waitFor();
ok('קבלה בלי סכום', await count() === 4 && await pg.locator('.missing').count() === 1);
await shot('records');

/* ── שמות ── */
await tap('שעות עבודה'); await tap('הוספה', 0); await pg.locator('.dialog input').fill('אבי'); await tap('הוספה'); await pg.getByRole('button', { name: 'אבי  ▼' }).waitFor();
ok('עובד נוסף ונבחר', true);
await tap('הסרה', 0); await picks('דימי'); await tap('הסרה'); await pg.waitForTimeout(300);
await tap('אבי  ▼');
ok('עובד הוסר מהרשימה', (await pg.locator('.options button').allInnerTexts()).join() === 'לאלי,מאיר,אבי,אחר');
await tap('סגירה');

/* ── כפתור חזרה ── */
await pg.goBack();
ok('חזרה בטופס מלא שואלת קודם', await pg.getByText('לצאת בלי לשמור?').isVisible());
await tap('חזרה לטופס');
await pg.goBack(); await tap('יציאה');
ok('יציאה מהטופס, והרישום של העובד שהוסר נשאר', (await text()).includes('דימי: 8:20'));

/* ── טיוטה שורדת טעינה מחדש ── */
await tap('הוצאה'); await inp('מה קנית').fill('טיוטה'); await pg.reload(); await pg.getByLabel('מה קנית').waitFor();
ok('טיוטה נשמרת כשהדף נטען מחדש', await inp('מה קנית').inputValue() === 'טיוטה');
await tap('ביטול'); await tap('יציאה');

/* ── ייצוא: הורדה ── */
const [dl] = await Promise.all([pg.waitForEvent('download'), tap('שמירה בטאבלט')]);
const buf = readFileSync(await dl.path());
const csv = buf.toString('utf8');
ok('CSV: ‏BOM ושם', buf[0] === 0xef && buf[1] === 0xbb && buf[2] === 0xbf && /^רישום שטח \d{4}-\d\d-\d\d \d\d-\d\d\.csv$/.test(dl.suggestedFilename()), dl.suggestedFilename());
ok('CSV: תוכן', csv.split('\r\n').length === 7 && csv.includes('"ברגים, ""8 מ״מ""",ACE,1250.90') && csv.includes('22:00,06:20,8.3333') && csv.includes('סכום חסר') && csv.includes("'=דלק") && !/[\u2068\u2069]/.test(csv), csv);
ok('CSV: ישן קודם', csv.indexOf('דלק') < csv.indexOf('ברגים'));
ok('הורדה לא נחשבת ייצוא לפני אישור', (await text()).includes('עוד לא נשמר עותק'));
await tap('הוא לא שם, להעתיק כטקסט');
ok('העתקה כטקסט', await pg.getByText('הרישומים הועתקו').isVisible());
await tap('אישור');
await Promise.all([pg.waitForEvent('download'), tap('שמירה בטאבלט')]); await tap('הקובץ שם'); await pg.getByText('ייצוא אחרון: יום').waitFor();
ok('שורת הייצוא האחרון', !(await text()).includes('ומאז היו שינויים'));

/* ── ייצוא: שיתוף ── */
await pg.evaluate(() => {
  navigator.canShare = (d) => d.files.length === 1;
  navigator.share = async (d) => { const f = d.files[0]; window.__shared = { name: f.name, type: f.type, active: navigator.userActivation.isActive, bytes: [...new Uint8Array(await f.arrayBuffer())].length }; };
});
await tap('ייצוא כל הרישומים ושיתוף'); await pg.waitForFunction(() => window.__shared);
const sh = await pg.evaluate(() => window.__shared);
await tap('כן, נשלח');
ok('שיתוף: אותו קובץ, בתוך הנגיעה', sh.active && sh.type === 'text/csv' && sh.bytes === buf.length && sh.name.endsWith('.csv'), JSON.stringify(sh));

/* ── מחיקה ── */
await tap('מחיקה', 0); await shot('delete'); await tap('ביטול'); ok('ביטול מחיקה', await count() === 4);
await tap('מחיקה', 0); await tap('מחיקה'); await pg.waitForTimeout(300); ok('מחיקה', await count() === 3 && !(await text()).includes('משה כהן'));
ok('מחיקה אחרי ייצוא מסומנת', (await text()).includes('ומאז היו שינויים'));

/* ── משימות ── */
await tap('משימות'); await tap('הוספת משימה');
ok('משימה: חובה טקסט', (await text()).includes('צריך לכתוב את המשימה'));
await inp('משימה').fill('לצלם את הגג'); await tap('הוספת משימה'); await pg.locator('.row').first().waitFor();
await inp('משימה').fill('להחזיר סולם'); await tap('תאריך'); await pg.locator('.dialog .cells .on').tap(); await tap('הוספת משימה'); await pg.locator('.row').nth(1).waitFor();
ok('יעד היום בלי שעה לא באיחור', await pg.locator('.late').count() === 0);
await inp('משימה').fill('להזמין ארון חשמל'); await tap('שעה'); await tap('אישור'); await tap('הוספת משימה'); await pg.locator('.row').nth(2).waitFor();
ok('משימה שעבר יעדה מסומנת וראשונה', await pg.locator('.late').count() === 1 && (await pg.locator('.row').first().innerText()).includes('היעד עבר'));
await shot('tasks');
await tap('בוצע', 0); await pg.locator('.row.done').waitFor(); ok('בוצע מוריד את הסימון ועובר לסוף', await pg.locator('.late').count() === 0 && (await pg.locator('.row').last().innerText()).includes('ארון חשמל'));

await inp('משימה').fill('טיוטת משימה'); await tap('בלי אתר  ▼'); await picks('בויאן'); await tap('תאריך'); await pg.locator('.dialog .cells .on').tap();
await pg.reload(); await pg.getByLabel('משימה', { exact: true }).waitFor();
ok('טיוטת משימה נשמרת עם האתר והיעד', await inp('משימה').inputValue() === 'טיוטת משימה' && (await text()).includes('בויאן ▼') && await pg.getByRole('button', { name: 'תאריך', exact: true }).count() === 0);
await inp('משימה').fill(''); await tap('ניקוי'); await tap('בויאן  ▼'); await picks('בלי אתר');

/* ── קניות ── */
await tap('קניות'); await inp('פריט').fill('סיליקון'); await inp('כמות').fill('3 שפופרות'); await tap('הוספת פריט'); await pg.locator('.row').first().waitFor();
await inp('פריט').fill('כבל 3x2.5'); await tap('הוספת פריט'); await pg.locator('.row').nth(1).waitFor();
await tap('נקנה', 0); await pg.locator('.row.done').waitFor(); await shot('shopping');
ok('נקנה', (await pg.locator('.row.done').innerText()).includes('כבל 3x2.5'));
await pg.goBack(); ok('חזרה מלשונית מחזירה לרישום', await pg.getByRole('button', { name: 'קבלת כסף', exact: true }).isVisible());

/* ── מטמון שנוקה בידי דף אחר באתר מתמלא שוב ── */
await pg.evaluate(async () => { for (const k of await caches.keys()) await caches.delete(k); });
await pg.reload(); await pg.waitForTimeout(1500);

/* ── השרת כבוי לגמרי, הדפדפן נסגר ונפתח ── */
await ctx.close(); await down();
[ctx, pg] = await open();
await pg.goto(URL0); await pg.locator('.row').first().waitFor({ timeout: 15000 });
ok('בלי שרת ואחרי סגירת הדפדפן: הדף והרישומים שם', await count() === 3); await pg.getByText('✓ הדף שמור במכשיר').waitFor({ timeout: 10000 });
await tap('הוצאה'); await inp('מה קנית').fill('אופליין'); await inp('סכום בשקלים').fill('50'); await tap('שמירה'); await pg.getByText('אופליין').waitFor();
await pg.goto(URL0 + '?x=1'); await pg.getByText('אופליין').waitFor();
ok('רישום בלי שרת נשמר', await count() === 4);
await tap('שעות עבודה'); await tap('בחירת עובד  ▼'); ok('רשימת השמות נשמרה', (await pg.locator('.options button').allInnerTexts()).join() === 'לאלי,מאיר,אבי,אחר'); await tap('סגירה'); await tap('ביטול');
await tap('משימות'); ok('המשימות נשמרו', await count() === 3); await tap('רישום');
errors.length = 0; // כשלי רשת צפויים בזמן שהשרת כבוי

/* ── רוחבי מסך: אין גלישה לצדדים ואין טקסט חתוך בכפתורים ── */
await up();
for (const [w, h] of [[800, 1280], [1280, 800], [600, 960], [1024, 600], [412, 915], [360, 640]]) {
  await pg.setViewportSize({ width: w, height: h });
  const bad = [];
  const check = async (n) => {
    const r = await pg.evaluate(() => {
      const c = document.querySelector('.content');
      const cut = [...document.querySelectorAll('button')].filter((b) => b.offsetParent && (b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1)).map((b) => b.textContent);
      return { over: document.documentElement.scrollWidth > innerWidth + 1 || c.scrollWidth > c.clientWidth + 1, cut };
    });
    if (r.over || r.cut.length) bad.push(n + ' ' + JSON.stringify(r));
    await shot(`w${w}-${n}`);
  };
  await check('records');
  await tap('שעות עבודה'); await check('hours');
  await tap('שעת כניסה: --:--'); await check('time'); await tap('ביטול');
  await pg.locator('button', { hasText: /^יום / }).first().tap(); await check('date'); await tap('ביטול'); await tap('ביטול');
  await tap('הוצאה'); await check('expense'); await tap('ביטול');
  await tap('משימות'); await check('tasks'); await tap('קניות'); await check('shopping'); await tap('רישום');
  ok(`מסך ${w}×${h}`, bad.length === 0, bad.join(' · '));
}
await pg.setViewportSize(TABLET);

/* ── אורביט אחרי: אותו דף, אותם נתונים, והדף הזה לא תחתיו ── */
await pg.goto(`http://localhost:${PORT}/`);
await pg.waitForSelector('main, form, #root > *', { timeout: 20000 }); await pg.waitForTimeout(1500);
ok('הנתונים של אורביט לא השתנו', await orbitKeys() === orbitBefore, await orbitKeys() + ' / ' + orbitBefore);
ok('ה-service worker חל רק על התיקייה שלו', (await pg.evaluate(async () => (await navigator.serviceWorker.getRegistrations()).map((r) => new URL(r.scope).pathname))).join() === '/shetach/' && await pg.evaluate(() => navigator.serviceWorker.controller === null));
await pg.goto(URL0); await pg.getByText('אופליין').waitFor();
ok('אחרי ביקור באורביט הרישומים במקומם', await count() === 4);

/* ── כתובת אחרת של אותה בנייה מפנה לכתובת האחת ── */
let sent = '';
await ctx.route('https://orbit-il.com/**', (r) => { sent = r.request().url(); return r.abort(); });
await pg.goto(`http://meorhachessed.com:${PORT}/shetach/`).catch(() => {}); await pg.waitForTimeout(800);
ok('כתובת אחרת מפנה ל-orbit-il.com/shetach/', sent === 'https://orbit-il.com/shetach/', sent);
const leaked = outside.filter((u) => !/^(https:\/\/orbit-il\.com\/shetach\/|http:\/\/meorhachessed\.com)/.test(u));
await ctx.close();

/* ── מתחלף לבד: חצות, ומשימה שהיעד שלה עובר כשהדף פתוח ── */
const b2 = await chromium.launch({ executablePath: CHROME, args: ['--no-sandbox'] });
const c2 = await b2.newContext({ viewport: TABLET, hasTouch: true, timezoneId: 'Asia/Jerusalem' });
pg = await c2.newPage(); watch(pg);
await pg.clock.install({ time: new Date('2026-12-31T21:57:00Z') });
await pg.goto(URL0); await tap('הוצאה'); await inp('מה קנית').fill('לפני חצות'); await tap('שמירה'); await pg.getByText('לפני חצות').waitFor();
await tap('משימות'); await inp('משימה').fill('לסגור'); await tap('שעה'); await tap('עוד דקה'); await tap('אישור'); await tap('הוספת משימה'); await pg.locator('.row').waitFor();
ok('עוד לא באיחור', await pg.locator('.late').count() === 0);
await pg.clock.fastForward(75000); ok('סומנה באיחור לבד', await pg.locator('.late').count() === 1);
await tap('רישום'); await pg.clock.fastForward(180000);
ok('בחצות הרשימה עוברת ליום החדש', (await text()).includes('יום שישי 1.1.2027') && await count() === 0, await text());
await tap('הקודם'); ok('הרישום של אתמול שם', await count() === 1);
await tap('היום'); await tap('שעות עבודה'); await tap('בחירת עובד  ▼'); await picks('מאיר');
await tap('שעת כניסה: --:--'); await time(22, '00'); await tap('שעת יציאה: --:--'); await time(6, '00');
ok('משמרת לילה שנרשמת אחריה נרשמת על אתמול', (await text()).includes('הרישום הוא על אתמול') && (await text()).includes('יום חמישי 31.12.2026'), await text());
await tap('שמירה'); await pg.locator('.row').nth(1).waitFor(); ok('ומוצגת ביום שלה', (await text()).includes('יום חמישי 31.12.2026') && await count() === 2);
await c2.close();

/* ── ממצאי הסבב השני: תאריך שלא זז, שיתוף שלא נגמר, נתונים שנמחקו ── */
const at = async (iso) => {
  const c = await b2.newContext({ viewport: TABLET, hasTouch: true, timezoneId: 'Asia/Jerusalem', acceptDownloads: true });
  pg = await c.newPage(); watch(pg); await pg.clock.install({ time: new Date(iso) }); await pg.goto(URL0); return c;
};
const work = async (a, b) => { await tap('שעות עבודה'); await tap('בחירת עובד  ▼'); await picks('דימי'); await tap('שעת כניסה: --:--'); await time(a, '00'); await tap('שעת יציאה: --:--'); await time(b, '00'); };
let c3 = await at('2026-12-30T05:50:00Z'); await work(8, 16); await pg.clock.fastForward(900000);
ok('משמרת של אתמול לא עוברת להיום כשמגיעה שעת הכניסה', (await text()).includes('יום שלישי 29.12.2026'), await text());
await tap('שמירה'); await pg.locator('.row').waitFor(); ok('ונשמרת על אתמול', (await text()).includes('יום שלישי 29.12.2026')); await c3.close();

c3 = await at('2026-12-30T14:30:00Z'); await work(8, 16); await pg.clock.fastForward(16.5 * 3600e3); await tap('שמירה'); await pg.locator('.row').waitFor();
ok('טופס שנשאר פתוח עד הבוקר נשמר על היום שבו מולא', (await text()).includes('יום רביעי 30.12.2026'), await text());
await pg.evaluate(() => { navigator.canShare = () => true; navigator.share = () => new Promise(() => {}); });
await tap('ייצוא כל הרישומים ושיתוף');
const [d3] = await Promise.all([pg.waitForEvent('download'), tap('שמירה בטאבלט')]);
ok('חלון שיתוף שלא מודיע שנסגר לא חוסם שמירה לטאבלט', !!d3); await tap('הקובץ שם');
const vis = (hidden) => pg.evaluate((v) => { Object.defineProperty(document, 'hidden', { value: v, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }, hidden);
await (await c3.newCDPSession(pg)).send('Storage.clearDataForOrigin', { origin: `http://localhost:${PORT}`, storageTypes: 'indexeddb' });
await pg.waitForTimeout(700); await vis(true); await vis(false); await pg.getByText('הנתונים נמחקו מהדפדפן').waitFor();
await pg.goBack(); await pg.locator('.dialog').waitFor({ state: 'detached' }); await tap('הוצאה'); await inp('מה קנית').fill('בינתיים'); await tap('שמירה'); await pg.locator('.row').waitFor();
await pg.clock.fastForward(16000); await pg.getByText('הנתונים נמחקו מהדפדפן').waitFor();
await tap('להחזיר'); await pg.getByText('הרישומים הוחזרו').waitFor(); await tap('כל הימים');
ok('נתונים שנמחקו: ההצעה חוזרת אחרי "חזרה", ושום רישום לא נדרס', await count() === 2 && (await text()).includes('בינתיים') && (await text()).includes('דימי: 8:00'), await text());
await pg.reload(); await tap('כל הימים'); ok('והכול בדיסק', await count() === 2); await c3.close();

/* ── טופס שנטען מחדש או מתוקן למחרת ── */
c3 = await at('2026-12-30T14:30:00Z'); await work(8, 16); await pg.clock.fastForward(16.5 * 3600e3);
await tap('שעת יציאה: 16:00'); await pg.locator('.dialog .cells button', { hasText: /^30$/ }).tap(); await tap('אישור'); await tap('שמירה'); await pg.locator('.row').waitFor();
ok('תיקון שעה למחרת לא מעביר את המשמרת ליום אחר', (await text()).includes('יום רביעי 30.12.2026') && (await text()).includes('8:30 שעות'), await text()); await c3.close();
c3 = await at('2026-12-30T14:30:00Z'); await tap('הוצאה'); await pg.reload(); await inp('מה קנית').waitFor(); await pg.clock.setSystemTime(new Date('2026-12-31T07:00:00Z')); await pg.reload();
await inp('מה קנית').fill('בוקר'); await tap('שמירה'); await pg.locator('.row').waitFor();
ok('טופס ריק שחזר למחרת נרשם על היום החדש', (await text()).includes('יום חמישי 31.12.2026'), await text()); await c3.close();
c3 = await at('2026-12-30T04:30:00Z'); await tap('שעות עבודה'); await tap('בחירת עובד  ▼'); await picks('דימי'); await pg.reload(); await pg.getByRole('button', { name: 'דימי  ▼' }).waitFor();
await tap('שעת כניסה: --:--'); await time(14, '00'); await tap('שעת יציאה: --:--'); await time(22, '00');
ok('טופס שחזר באמצע עדיין מזהה משמרת של אתמול', (await text()).includes('הרישום הוא על אתמול') && (await text()).includes('יום שלישי 29.12.2026'), await text()); await c3.close();
await b2.close(); await down();

ok('אין בקשות לשום מקום אחר', leaked.length === 0, leaked.join());
ok('אין שגיאות JavaScript', errors.length === 0, errors.join(' · '));
console.log(`\n${passed} עברו · ${failed} נכשלו`);
process.exit(failed ? 1 : 0);
