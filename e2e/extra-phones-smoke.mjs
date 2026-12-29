/**
 * סמוק «טלפונים נוספים» מקצה-לקצה (סדרת phones[], לילות 4–5.12 — ענף-האיחוד 11.12):
 * משפחה עם מספר-נוסף חסר-0 ("501234567") ומספר זר ("+1 212 555 0100") ⇒
 *   (א) הגדרות ← 📚 נתונים ← «📞 תיקון טלפונים אוטומטי» ⇒ הנוסף הישראלי מתוקן ל-050-1234567,
 *       הזר לא נגע, phone/phone2 כמו קודם;
 *   (ב) «⬇ משפחות» ⇒ הקובץ כולל עמודת «טלפונים נוספים» עם שני המספרים והתוויות.
 * דורש build קודם. צילום: e2e/shots/extra-phones-audit.png
 */
import { chromium } from 'playwright-core';
import { createServer } from 'http';
import { readFileSync, existsSync, statSync, mkdirSync } from 'fs';
import { join, extname, dirname } from 'path';
import { fileURLToPath } from 'url';

const HERE = dirname(fileURLToPath(import.meta.url));
const DIST = join(HERE, '..', 'dist');
const SHOTS = join(HERE, 'shots');
const CHROME = process.env.CHROME_PATH ?? '/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
const server = createServer((req, res) => {
  let p = join(DIST, decodeURIComponent(req.url.split('?')[0].split('#')[0]));
  if (!existsSync(p) || !statSync(p).isFile()) p = join(DIST, 'index.html');
  res.setHeader('Content-Type', MIME[extname(p)] ?? 'application/octet-stream');
  res.end(readFileSync(p));
});
const PORT = 8271;
await new Promise((r) => server.listen(PORT, r));

const cfg = JSON.parse(readFileSync(join(HERE, '..', 'public', 'config.json'), 'utf8'));
delete cfg.firebase; // ענן כבוי ⇒ אין מסך-התחברות
const browser = await chromium.launch({ executablePath: CHROME, args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2, acceptDownloads: true });
const pg = await ctx.newPage();
const errors = [];
pg.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
pg.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
let passed = 0;
let failed = 0;
const ok = (m) => { passed++; console.log('✅ ' + m); };
const fail = (m) => { failed++; console.log('❌ ' + m); };
const check = (cond, good, bad) => { if (cond) ok(good); else fail(bad); };

// המאגר נזרע לפני הטעינה הראשונה (IndexedDB ריק ⇒ localStorage הוא המקור)
const demo = JSON.parse(readFileSync(join(HERE, '..', 'public', 'demo.json'), 'utf8'));
const fam = demo.families[0];
const before = { phone: fam.phone, phone2: fam.phone2 };
fam.phones = [
  { num: '501234567', label: 'עבודה', note: 'אבא' },
  { num: '+1 212 555 0100', label: 'חו״ל', note: 'סבתא' },
];
await pg.addInitScript(({ c, dbJson }) => {
  localStorage.setItem('maor_org_config', JSON.stringify(c));
  if (!sessionStorage.getItem('__seeded')) { localStorage.setItem('maor_db', dbJson); sessionStorage.setItem('__seeded', '1'); }
}, { c: cfg, dbJson: JSON.stringify(demo) });
await pg.goto(`http://localhost:${PORT}/`);
await pg.waitForSelector('main', { timeout: 20000 });
await pg.waitForTimeout(1200);
const dayBtn = pg.locator('button', { hasText: 'פתיחת יום' }).first();
if (await dayBtn.count()) { await dayBtn.click(); await pg.waitForTimeout(300); }

const dbRead = () => pg.evaluate(() => JSON.parse(localStorage.getItem('maor_db') || '{}'));
const famNow = async () => ((await dbRead()).families || []).find((f) => f.id === fam.id);
const navTo = async (label) => {
  await pg.evaluate((l) => {
    const els = [...document.querySelectorAll('button,a')];
    const el = els.find((e) => (e.getAttribute('aria-label') === l || (e.textContent || '').trim() === l) && e.closest('nav,header,aside'));
    (el || els.find((e) => (e.textContent || '').includes(l)))?.click();
  }, label);
  await pg.waitForTimeout(600);
};

/* 0 · הזריעה נטענה */
const f0 = await famNow();
check(f0 && Array.isArray(f0.phones) && f0.phones.length === 2, 'המשפחה נטענה עם 2 טלפונים-נוספים', 'הזריעה לא נטענה: ' + JSON.stringify(f0?.phones));

/* א · תיקון טלפונים אוטומטי */
await navTo('הגדרות');
await pg.locator('button', { hasText: '📚 נתונים' }).first().click();
await pg.waitForTimeout(500);
const fixBtn = pg.locator('button', { hasText: '📞 תיקון טלפונים אוטומטי' }).first();
check((await fixBtn.count()), 'כפתור «📞 תיקון טלפונים אוטומטי» מוצג', 'כפתור התיקון חסר');
await fixBtn.scrollIntoViewIfNeeded();
await fixBtn.click();
await pg.waitForTimeout(900); // debounce ההתמדה 500ms
const toastTxt = await pg.evaluate(() => document.body.innerText.match(/נוסף 0 מוביל ל-\d+ טלפונים|לא נמצאו טלפונים חסרי 0/)?.[0] ?? '');
check(/נוסף 0 מוביל ל-\d+ טלפונים/.test(toastTxt), 'טוסט: «' + toastTxt + '»', 'טוסט-התיקון חסר/שגוי: «' + toastTxt + '»');
const f1 = await famNow();
check(f1?.phones?.[0]?.num === '050-1234567', 'הטלפון-הנוסף הישראלי תוקן ⇒ 050-1234567', 'הנוסף לא תוקן: ' + f1?.phones?.[0]?.num);
check(f1?.phones?.[0]?.label === 'עבודה' && f1?.phones?.[0]?.note === 'אבא', 'תווית/הערה של הטלפון נשמרו', 'תווית/הערה אבדו');
check(f1?.phones?.[1]?.num === '+1 212 555 0100', 'מספר זר (+1) לא נגע', 'המספר הזר שונה: ' + f1?.phones?.[1]?.num);
const digits = (x) => String(x || '').replace(/\D/g, '');
check(digits(f1?.phone) === digits(before.phone) && digits(f1?.phone2) === digits(before.phone2), 'phone/phone2 — אותן ספרות כמו לפני', 'phone/phone2 השתנו');

// הרצת בדיקת-התקינות אחרי התיקון + צילום
await pg.locator('button', { hasText: /▶ הרצת בדיקה|↻ רענון הבדיקה/ }).first().click();
await pg.waitForTimeout(700);
mkdirSync(SHOTS, { recursive: true });
await pg.locator('#sec-audit').scrollIntoViewIfNeeded();
await pg.screenshot({ path: join(SHOTS, 'extra-phones-audit.png') });
ok('צילום: e2e/shots/extra-phones-audit.png');

/* ב · ייצוא משפחות כולל «טלפונים נוספים» */
const expBtn = pg.locator('#sec-export button', { hasText: /^⬇ משפחות \(\d+\)$/ }).first();
if (!(await expBtn.count())) fail('כפתור «⬇ משפחות (N)» חסר');
else {
  await expBtn.scrollIntoViewIfNeeded();
  const [dl] = await Promise.all([pg.waitForEvent('download', { timeout: 10000 }), expBtn.click()]);
  const csv = readFileSync(await dl.path(), 'utf8');
  const lines = csv.split(/\r?\n/);
  check(lines[0].includes('טלפונים נוספים'), 'כותרת «טלפונים נוספים» בקובץ', 'הכותרת חסרה: ' + lines[0].slice(-80));
  const row = lines.find((l) => l.includes('050-1234567')) ?? '';
  check(row.includes('050-1234567 (עבודה · אבא)') && row.includes('+1 212 555 0100 (חו״ל · סבתא)'), 'שורת-המשפחה כוללת את שני המספרים עם התוויות', 'שורת-המשפחה חסרה/שגויה: ' + row.slice(-160));
}

check(errors.length === 0, 'אפס שגיאות JS', 'שגיאות: ' + errors.slice(0, 5).join(' | '));
console.log(`\n── סיכום ──\n${passed}/${passed + failed} עברו`);
await browser.close();
server.close();
process.exit(failed ? 1 : 0);
