/**
 * סמוק 🧬 מזהים כפולים (בקשות מירי, 13.12.2026). דורש build קודם.
 * DB מקומי עם תורם ששלושת שמות-הטיפול שלו חולקים מזהה (כמו בנתונים מהקובץ הישן) ⇒ כרטיס-התורם:
 * הקלדת הערה/כמות בשורה אחת לא משנה את האחרות; הוספת שם נוסף מופיעה כשורה חדשה; נשמר עם מזהים ייחודיים.
 */
import { chromium } from 'playwright-core';
import { createServer } from 'http';
import { readFileSync, existsSync, statSync } from 'fs';
import { join, extname, dirname } from 'path';
import { fileURLToPath } from 'url';

const HERE = dirname(fileURLToPath(import.meta.url));
const DIST = join(HERE, '..', 'dist');
const CHROME = process.env.CHROME_PATH ?? '/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png' };
const server = createServer((req, res) => {
  let p = join(DIST, decodeURIComponent(req.url.split('?')[0].split('#')[0]));
  if (!existsSync(p) || !statSync(p).isFile()) p = join(DIST, 'index.html');
  res.setHeader('Content-Type', MIME[extname(p)] ?? 'application/octet-stream');
  res.end(readFileSync(p));
});
await new Promise((r) => server.listen(8271, r));
const cfg = JSON.parse(readFileSync(join(HERE, '..', 'public', 'config.json'), 'utf8'));
delete cfg.firebase;
const names = [['ראובן', 3], ['שמעון', 3], ['לוי', 3]].map(([name, eyes]) => ({ id: 'an5', name, eyes, done: false }));
const sp = {
  id: 'sp1', name: 'משפחת טווין', phone: '050-1111111', email: '', address: '', idNum: '', cat: '', donations: [], count: 0, ils: 0, usd: 0, first: '', last: '', nextDate: '',
  ayin: { stage: 'eyes', names, log: [], answers: [], note: '', nextTalk: '', nextTalkTime: '', paid: false, lastTouch: '2026-12-13' },
};
const db = { v: 6, seq: 1, receiptSeq: 0, donationSeq: 0, families: [], enrollments: [], courses: [], events: [], rooms: [], supporters: [sp] };
const b = await chromium.launch({ executablePath: CHROME, args: ['--no-sandbox'] });
const pg = await b.newPage({ viewport: { width: 1280, height: 1000 } });
const errs = [];
pg.on('pageerror', (e) => errs.push(e.message));
let passed = 0;
let failed = 0;
const ok = (m) => { passed++; console.log('✅ ' + m); };
const fail = (m) => { failed++; console.log('❌ ' + m); };
await pg.addInitScript(([c, d]) => {
  if (!sessionStorage.getItem('seeded')) {
    localStorage.setItem('maor_org_config', JSON.stringify(c));
    localStorage.setItem('maor_db', JSON.stringify(d));
    sessionStorage.setItem('seeded', '1');
  }
}, [cfg, db]);
await pg.goto('http://localhost:8271/');
await pg.waitForSelector('main', { timeout: 20000 });
const dayBtn = pg.locator('button', { hasText: 'פתיחת יום' }).first();
if (await dayBtn.count()) { await dayBtn.click(); await pg.waitForTimeout(400); }
await pg.locator('nav button, .side-link', { hasText: 'תורמים' }).first().click();
await pg.waitForTimeout(700);
await pg.locator('main table tbody tr', { hasText: 'משפחת טווין' }).first().click();
await pg.waitForTimeout(900);

const notes = pg.locator('input[placeholder="הערה"]');
(await notes.count()) === 3 ? ok('שלושת השמות מוצגים (3 שורות)') : fail('שורות-שמות: ' + (await notes.count()));
await notes.nth(0).fill('רק לראובן');
await pg.waitForTimeout(300);
const vals = await notes.evaluateAll((els) => els.map((e) => e.value));
vals[0] === 'רק לראובן' && vals[1] === '' && vals[2] === '' ? ok('הערה בשורה אחת לא הופיעה בשאר') : fail('הערות: ' + JSON.stringify(vals));

const rowEyes = await pg.$$('input[style*="width: 56px"]');
if (rowEyes.length >= 3) {
  await rowEyes[1].fill('8');
  await pg.waitForTimeout(300);
  const ev = await Promise.all(rowEyes.map((e) => e.inputValue()));
  ev[0] === '3' && ev[1] === '8' && ev[2] === '3' ? ok('כמות בשורה אחת לא שינתה את האחרות') : fail('כמויות: ' + JSON.stringify(ev));
} else fail('לא נמצאו שדות-כמות: ' + rowEyes.length);

// שדה-השם שליד «+ הוספה» (ה-placeholder משתנה לפי המונחים)
const addBtn = pg.getByRole('button', { name: '+ הוספה' }).first();
await addBtn.locator('xpath=..').locator('input').first().fill('יהודה');
await addBtn.click();
await pg.waitForTimeout(500);
(await pg.locator('input[placeholder="הערה"]').count()) === 4 ? ok('הוספת שם נוסף באותו יום — מופיע כשורה רביעית') : fail('אחרי הוספה: ' + (await pg.locator('input[placeholder="הערה"]').count()));
const saved = await pg.evaluate(() => JSON.parse(localStorage.getItem('maor_db') || '{}').supporters?.[0]?.ayin?.names?.map((n) => n.id));
saved && saved.length === 4 && new Set(saved).size === 4 ? ok('נשמר עם מזהים ייחודיים: ' + saved.join(', ')) : fail('מזהים שמורים: ' + JSON.stringify(saved));
errs.length === 0 ? ok('אפס שגיאות-דף') : fail('שגיאות: ' + errs.join(' | '));
console.log(`\n${passed} עברו · ${failed} נכשלו`);
await b.close();
server.close();
process.exit(failed ? 1 : 0);
