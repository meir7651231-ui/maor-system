/**
 * סמוק 🧿 שמות/כמות/הערה פר-אדם (בקשת מירי, 24.12.2026). דורש build קודם. נתוני-דמה בלבד.
 *  א. מעבר מכרטיס לכרטיס דרך החיפוש — מה שנכתב אצל אחד לא מופיע ולא נשמר אצל השני.
 *  ב. כמה שמות באותו כרטיס — שם/כמות/הערה/מחיקה נוגעים בשורה אחת בלבד, גם אחרי רענון.
 *  ג. אחרי "הושלם" אפשר להוסיף עוד שמות באותו יום, והשמות הקודמים נשארים בהיסטוריה.
 *  ד. החייגן: טיוטת-שם של אדם אחד לא עוברת לאדם הבא בתור.
 */
import { chromium } from 'playwright-core';
import { createServer } from 'http';
import { readFileSync, existsSync, statSync } from 'fs';
import { join, extname, dirname } from 'path';
import { fileURLToPath } from 'url';

const HERE = dirname(fileURLToPath(import.meta.url));
const DIST = process.env.DIST_DIR ?? join(HERE, '..', 'dist');
const PORT = +(process.env.PORT ?? 8273);
const CHROME = process.env.CHROME_PATH ?? '/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
const SHOTS = process.env.SHOTS_DIR;
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png' };
const server = createServer((req, res) => {
  let p = join(DIST, decodeURIComponent(req.url.split('?')[0].split('#')[0]));
  if (!existsSync(p) || !statSync(p).isFile()) p = join(DIST, 'index.html');
  res.setHeader('Content-Type', MIME[extname(p)] ?? 'application/octet-stream');
  res.end(readFileSync(p));
});
await new Promise((r) => server.listen(PORT, r));
const cfg = JSON.parse(readFileSync(join(DIST, 'config.json'), 'utf8'));
delete cfg.firebase;
const sup = (id, name, phone) => ({ id, name, phone, email: '', address: '', idNum: '', cat: '', donations: [], count: 0, ils: 0, usd: 0, first: '', last: '', nextDate: '' });
const db = { v: 6, seq: 1, receiptSeq: 0, donationSeq: 0, families: [], enrollments: [], courses: [], events: [], rooms: [],
  supporters: [sup('sp1', 'דוגמה אלף', '050-1111111'), sup('sp2', 'דוגמה בית', '050-2222222')] };
const b = await chromium.launch({ executablePath: CHROME, args: ['--no-sandbox'] });
const ctx = await b.newContext({ viewport: { width: 1280, height: 1100 } });
const pg = await ctx.newPage();
const errs = [];
pg.on('pageerror', (e) => errs.push(e.message));
let passed = 0;
let failed = 0;
const check = (c, m, got) => { if (c) { passed++; console.log('✅ ' + m); } else { failed++; console.log('❌ ' + m + (got === undefined ? '' : ' — בפועל: ' + JSON.stringify(got))); } };
await pg.addInitScript(([c, d]) => {
  if (!sessionStorage.getItem('seeded')) {
    localStorage.setItem('maor_org_config', JSON.stringify(c));
    localStorage.setItem('maor_db', JSON.stringify(d));
    sessionStorage.setItem('seeded', '1');
  }
}, [cfg, db]);
const stored = async () => { await pg.waitForTimeout(900); return pg.evaluate(() => JSON.parse(localStorage.getItem('maor_db') || '{}').supporters); };
const spOf = async (id) => (await stored()).find((s) => s.id === id);
const start = async () => {
  await pg.goto('http://localhost:' + PORT + '/');
  await pg.waitForSelector('main', { timeout: 20000 });
  const day = pg.locator('button', { hasText: 'פתיחת יום' }).first();
  if (await day.count()) { await day.click(); await pg.waitForTimeout(300); }
};
const viaList = async (name) => {
  await pg.locator('nav button, .side-link', { hasText: 'תורמים' }).first().click();
  await pg.locator('main table tbody tr', { hasText: name }).first().click();
  await pg.waitForTimeout(400);
};
const viaSearch = async (name) => {
  await pg.keyboard.press('Control+k');
  await pg.waitForTimeout(250);
  await pg.keyboard.type(name);
  await pg.waitForTimeout(400);
  await pg.keyboard.press('Enter');
  await pg.waitForTimeout(500);
};
const addRow = () => pg.locator('div:has(> button:text-is("+ הוספה"))').filter({ has: pg.locator('input[dir="ltr"]') }).first();
const addName = async (n, q) => {
  const row = addRow();
  await row.locator('input').nth(0).fill(n);
  if (q) await row.locator('input').nth(1).fill(q);
  await row.getByRole('button', { name: '+ הוספה' }).click();
  await pg.waitForTimeout(200);
};
const next = () => pg.locator('textarea[placeholder^="למשל: לעדכן"]').first();

await start();
// ── א. מעבר בין כרטיסים דרך החיפוש ──
await viaList('דוגמה אלף');
await next().fill('הערה של אלף');
await addRow().locator('input').nth(0).fill('טיוטת-שם של אלף');
await addRow().locator('input').nth(1).fill('7');
await pg.locator('input[placeholder="תשובה / הערה חדשה…"]').fill('תשובה של אלף');
await viaSearch('דוגמה בית');
check(await pg.locator('main', { hasText: 'דוגמה בית' }).count() > 0 && !(await pg.locator('main h1, main h2', { hasText: 'דוגמה אלף' }).count()), 'החיפוש פתח את הכרטיס השני');
if (SHOTS) await pg.screenshot({ path: join(SHOTS, 'card-b-after-search.png'), fullPage: true });
check((await next().inputValue()) === '', 'ההערה של אלף לא מופיעה בכרטיס של בית', await next().inputValue());
check((await addRow().locator('input').nth(0).inputValue()) === '', 'טיוטת-השם של אלף לא מופיעה אצל בית', await addRow().locator('input').nth(0).inputValue());
check((await addRow().locator('input').nth(1).inputValue()) === '', 'הכמות של אלף לא מופיעה אצל בית', await addRow().locator('input').nth(1).inputValue());
check((await pg.locator('input[placeholder="תשובה / הערה חדשה…"]').inputValue()) === '', 'התשובה של אלף לא מופיעה אצל בית', await pg.locator('input[placeholder="תשובה / הערה חדשה…"]').inputValue());
await next().click();
await pg.locator('h3', { hasText: 'קשר הבא' }).first().click();
check(!(await spOf('sp2')).nextNote, 'לחיצה בשדה ויציאה ממנו לא שומרת אצל בית את ההערה של אלף', (await spOf('sp2')).nextNote);
check((await spOf('sp1')).nextNote === 'הערה של אלף', 'ההערה נשמרה אצל אלף', (await spOf('sp1')).nextNote);

// ── ב. כמה שמות באותו כרטיס ──
for (const [n, q] of [['שם-אחד', '3'], ['שם-שתיים', ''], ['שם-שלוש', '5'], ['שם-ארבע', '']]) await addName(n, q);
const rowsNotes = pg.locator('input[title="הערת-טקסט חופשית"]');
check((await rowsNotes.count()) === 4, 'ארבעה שמות נוספו באותו יום', await rowsNotes.count());
await rowsNotes.nth(1).fill('הערה רק לשתיים');
await pg.locator('input[style*="width: 56px"]').nth(1).fill('8');
await start();
await viaList('דוגמה בית');
let names = (await spOf('sp2')).ayin.names;
check(JSON.stringify(names.map((n) => [n.name, n.eyes, n.note ?? ''])) === JSON.stringify([['שם-אחד', 3, ''], ['שם-שתיים', 8, 'הערה רק לשתיים'], ['שם-שלוש', 5, ''], ['שם-ארבע', '', '']]), 'אחרי רענון: כמות והערה נשארו רק בשורה שלהן', names);
await pg.locator('button[title="הסרה"]').nth(0).click();
names = (await spOf('sp2')).ayin.names;
check(names.length === 3 && names[0].name === 'שם-שתיים' && names[0].eyes === 8, 'מחיקת שם אחד השאירה את האחרים', names.map((n) => n.name));

// ── ג. אחרי "הושלם" ──
const paid = pg.locator('button', { hasText: 'סמן שולם' });
if (await paid.count()) await paid.first().click(); // שער-התשלום (כשהוא דלוק) חוסם את "הושלם"
for (let i = 0; i < 6; i++) {
  if ((await spOf('sp2')).ayin.stage === 'done') break;
  await pg.locator('button[title^="הכפתור החכם"]').first().click();
  await pg.waitForTimeout(250);
}
{ const s = (await spOf('sp2')).ayin.stage; check(s === 'done', 'הטיפול הגיע ל"הושלם"', s); }
if (SHOTS) await pg.screenshot({ path: join(SHOTS, 'after-done.png'), fullPage: true });
check((await addRow().count()) > 0, 'אחרי "הושלם" עדיין יש איפה להוסיף שם');
if (await addRow().count()) {
  await addName('שם-חמש', '2');
  await addName('שם-שש', '');
  const a = (await spOf('sp2')).ayin;
  check(JSON.stringify(a.names.map((n) => n.name)) === JSON.stringify(['שם-חמש', 'שם-שש']), 'שני שמות חדשים באותו יום נכנסו לסבב חדש', a.names.map((n) => n.name));
}
const restart = pg.locator('button', { hasText: 'מחזור חדש' });
if (await restart.count()) { await restart.first().click(); await pg.waitForTimeout(300); }
const card = await pg.locator('main').innerText();
for (const n of ['שם-שתיים', 'שם-שלוש', 'שם-ארבע']) check(card.includes(n), 'אחרי מחזור חדש ' + n + ' עדיין בהיסטוריה');
check(card.includes('הערה רק לשתיים'), 'גם ההערה של השם נשמרה בהיסטוריה');
if (SHOTS) await pg.screenshot({ path: join(SHOTS, 'history.png'), fullPage: true });

// ── ד. החייגן ──
await pg.evaluate(() => {
  const d = JSON.parse(localStorage.getItem('maor_db'));
  d.ui = { ...d.ui, dialer: { name: 'סבב', startedAt: '2026-12-24T08:00:00.000Z', queue: ['sp1', 'sp2'], total: 2, log: [] } };
  d.savedAt = new Date().toISOString();
  sessionStorage.setItem('dialerDb', JSON.stringify(d));
});
await pg.addInitScript(() => { const d = sessionStorage.getItem('dialerDb'); if (d) { localStorage.setItem('maor_db', d); sessionStorage.removeItem('dialerDb'); } });
await start();
await pg.locator('.dialer-chip').first().click();
await pg.waitForTimeout(500);
const dlg = pg.locator('[role="dialog"]').last();
await dlg.locator('button', { hasText: '🕯' }).first().click();
await dlg.locator('input[placeholder="הערה חופשית…"]').fill('הערה של אלף');
await dlg.locator('input[inputmode="numeric"]').fill('4');
await dlg.locator('button', { hasText: 'לא ענה' }).first().click();
await pg.waitForTimeout(300);
const dn = await dlg.locator('input[placeholder="הערה חופשית…"]').inputValue();
const dq = await dlg.locator('input[inputmode="numeric"]').inputValue();
check(dn === '' && dq === '', 'החייגן: הכמות וההערה לא עוברות לאדם הבא', [dq, dn]);
if (SHOTS) await pg.screenshot({ path: join(SHOTS, 'dialer-next.png') });

check(errs.length === 0, 'אפס שגיאות-דף', errs);
console.log('\n' + passed + ' עברו · ' + failed + ' נכשלו');
await b.close();
server.close();
process.exit(failed ? 1 : 0);
