/**
 * התקפה על «רישום שטח» בכרום אמיתי. לשים ב-e2e/ (ליד shetach-smoke.mjs) אחרי build, ולהריץ:
 *   CHROME_PATH=/usr/bin/google-chrome node e2e/shetach-attack.mjs
 * ✅ = עמד בהתקפה · ❌ = נשבר · ⚪ = לא הצלחנו ליצור את התנאי (לא מוכיח כלום).
 * [F..] = מספר הממצא בדוח. ❌ עם [F..] הוא באג ידוע; ❌ בלי מספר הוא חדש. יוצא לבד תוך פחות מ-60 שניות.
 */
import { chromium } from 'playwright-core';
import { createServer } from 'http';
import { execFileSync } from 'child_process';
import { readFileSync, existsSync, statSync, mkdtempSync } from 'fs';
import { join, extname, dirname } from 'path';
import { tmpdir } from 'os';
import { fileURLToPath } from 'url';

const DIST = process.env.DIST_DIR ?? join(dirname(fileURLToPath(import.meta.url)), '..', 'dist');
const CHROME = process.env.CHROME_PATH ?? '/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
const TABLET = { width: 800, height: 1280 };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let passed = 0, failed = 0, unknown = 0;
const ok = (name, cond, extra = '') => { if (cond) { passed++; console.log('✅ ' + name); } else { failed++; console.log('❌ ' + name + (extra ? '  ← ' + String(extra).replace(/\s+/g, ' ').slice(0, 300) : '')); } };
const skip = (name, why) => { unknown++; console.log('⚪ ' + name + '  ← ' + why); };
const finish = () => { console.log(`\n${passed} עמדו · ${failed} נשברו · ${unknown} לא נבדקו`); process.exit(failed ? 1 : 0); };
setTimeout(() => { console.log('❌ ההרצה נקטעה אחרי 55 שניות, מה שלא הודפס לא נבדק'); failed++; finish(); }, 55000);

/** שרת עם כותרות כמו ב-GitHub Pages. drop = קבצים שהחיבור נופל באמצעם. ver=2 = גרסה חדשה של הדף. */
function site(port) {
  const s = { url: `http://localhost:${port}/shetach/`, origin: `http://localhost:${port}`, drop: new Set(), ver: 1 };
  s.server = createServer((req, res) => {
    const path = decodeURIComponent(req.url.split('?')[0]), p = join(DIST, path.endsWith('/') ? path + 'index.html' : path);
    if ([...s.drop].some((d) => path.endsWith(d))) { req.socket.destroy(); return; }
    if (!existsSync(p) || !statSync(p).isFile()) { res.statusCode = 404; res.end('404'); return; }
    let body = readFileSync(p);
    if (s.ver === 2 && path.endsWith('/shetach/sw.js')) {
      const f = (n) => readFileSync(join(DIST, 'shetach', n), 'utf8'), t = f('index.html') + f('app.js') + '\nwindow.__ver = 2;\n' + f('style.css') + f('manifest.webmanifest');
      let h = 0x811c9dc5; for (let i = 0; i < t.length; i++) h = Math.imul(h ^ t.charCodeAt(i), 0x01000193);
      body = body.toString().replace(/var V = '[^']+'/, `var V = 'shetach-${(h >>> 0).toString(16).padStart(8, '0')}'`);
    }
    if (s.ver === 2 && path.endsWith('/shetach/app.js')) body = body.toString() + '\nwindow.__ver = 2;\n';
    res.setHeader('Content-Type', MIME[extname(p)] ?? 'application/octet-stream');
    res.setHeader('Cache-Control', 'max-age=600');
    res.setHeader('Vary', 'Accept-Encoding');
    res.end(body);
  });
  s.up = new Promise((r) => s.server.listen(port, r));
  s.down = () => new Promise((r) => { s.server.close(r); s.server.closeAllConnections(); });
  return s;
}

/** אותם עוזרים כמו בסמוק, לכל לשונית בנפרד. */
function hands(pg) {
  pg.setDefaultTimeout(6000);
  const h = { pg };
  h.text = async () => (await pg.locator('body').innerText()).replace(/[\u2068\u2069]/g, '').replace(/ +/g, ' ');
  h.tap = (name, nth = 0) => pg.locator('.dialog:visible, #app').last().getByRole('button', { name, exact: true }).nth(nth).tap();
  h.inp = (label) => pg.getByLabel(label, { exact: true });
  h.count = () => pg.locator('.row').count();
  h.picks = (name) => pg.locator('.options').getByRole('button', { name, exact: true }).tap();
  h.time = async (a, b) => { await pg.locator('.dialog .cells button', { hasText: new RegExp(`^${a}$`) }).first().tap(); await pg.locator('.dialog .cells button', { hasText: new RegExp(`^${b}$`) }).last().tap(); await h.tap('אישור'); };
  h.expense = async (what, amount) => { await h.tap('הוצאה'); await h.inp('מה קנית').fill(what); if (amount) await h.inp('סכום בשקלים').fill(amount); await h.tap('שמירה'); await pg.locator('.row', { hasText: what }).first().waitFor(); };
  h.shift = async (a, b, c, d) => { await h.tap('שעות עבודה'); await h.tap('בחירת עובד  ▼'); await h.picks('דימי'); await h.tap('שעת כניסה: --:--'); await h.time(a, b); await h.tap('שעת יציאה: --:--'); await h.time(c, d); };
  h.form = () => pg.locator('h1').count();
  h.dialog = () => pg.locator('.dialog').count();
  /** מה שבאמת בדיסק, לא מה שמוצג */
  h.disk = (store = 'entries') => pg.evaluate((s) => new Promise((res, rej) => {
    const r = indexedDB.open('fieldlog');
    r.onerror = () => rej(r.error);
    r.onsuccess = () => { const db = r.result; if (!db.objectStoreNames.contains(s)) { db.close(); res([]); return; } const q = db.transaction(s).objectStore(s).getAll(); q.onsuccess = () => { db.close(); res(q.result); }; };
  }), store);
  /** מדמה מעבר לאפליקציה אחרת וחזרה */
  h.vis = (hidden) => pg.evaluate((v) => { Object.defineProperty(document, 'hidden', { value: v, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }, hidden);
  h.dbl = async (loc) => { await pg.waitForFunction(() => !document.body.className); const b = await loc.boundingBox(); const x = b.x + b.width / 2, y = b.y + b.height / 2; await pg.touchscreen.tap(x, y); await pg.touchscreen.tap(x, y); await sleep(250); };
  return h;
}

const S1 = site(8251), S2 = site(8252), S3 = site(8253), S4 = site(8254);
await Promise.all([S1.up, S2.up, S3.up, S4.up]);
const browser = await chromium.launch({ executablePath: CHROME, args: ['--no-sandbox'] });
const context = (o = {}) => browser.newContext({ viewport: TABLET, hasTouch: true, locale: 'he-IL', timezoneId: 'Asia/Jerusalem', acceptDownloads: true, ...o });
async function open(ctx, url, init, arg) { const pg = await ctx.newPage(); if (init) await pg.addInitScript(init, arg); const h = hands(pg); await pg.goto(url); await pg.locator('.head').first().waitFor(); return h; }

const tests = {
  async 'עדכון גרסה עם לשונית ישנה פתוחה'() {
    const ctx = await context(), old = await open(ctx, S1.url);
    await old.pg.getByText('✓ הדף שמור במכשיר').waitFor({ timeout: 15000 });
    await old.expense('לפני העדכון', '100');
    await old.tap('הוצאה'); await old.inp('מה קנית').fill('באמצע הקלדה');
    const before = await old.pg.evaluate(async () => (await caches.keys()).find((n) => n.startsWith('shetach-')));
    S1.ver = 2;
    const neu = await open(ctx, S1.url);
    for (let i = 0; i < 40 && !(await neu.pg.evaluate(async (v) => { const k = (await caches.keys()).filter((n) => n.startsWith('shetach-')); return k.length === 1 && k[0] !== v; }, before)); i++) await sleep(200);
    await neu.pg.reload(); await neu.pg.locator('.row').first().waitFor();
    ok('עדכון: הגרסה החדשה נטענה והרישום הישן שם', await neu.pg.evaluate(() => window.__ver) === 2 && (await neu.disk()).length === 1);
    await old.tap('שמירה'); await old.pg.locator('.row', { hasText: 'באמצע' }).waitFor();
    ok('עדכון: הלשונית הישנה עוד שומרת', (await old.disk()).length === 2);
    await S1.down();
    await old.pg.reload(); await old.pg.locator('.row').nth(1).waitFor();
    ok('עדכון: טעינה בלי שרת אחרי העדכון, עם כותרות כמו ב-GitHub Pages', await old.pg.evaluate(() => window.__ver) === 2);
    // גרסה עתידית של מסד הנתונים נפתחת בלשונית אחרת
    await old.tap('הוצאה'); await old.inp('מה קנית').fill('אחרי שדרוג המסד');
    const up = await neu.pg.evaluate(() => new Promise((r) => { const q = indexedDB.open('fieldlog', 2); q.onupgradeneeded = () => {}; q.onsuccess = () => { q.result.close(); r('ok'); }; q.onerror = () => r('error'); q.onblocked = () => setTimeout(() => r('blocked'), 1500); }));
    ok('מסד גרסה 2: לשונית ישנה לא חוסמת את השדרוג', up === 'ok', up);
    await old.tap('שמירה'); await old.pg.locator('.dialog').waitFor();
    const msg = await old.pg.locator('.dialog').innerText();
    ok('[F8] מסד גרסה 2: הלשונית הישנה אומרת לטעון מחדש, ולא "אין מקום"', !msg.includes('אין מקום') && /מחדש|לרענן/.test(msg), msg);
    await old.tap('אישור'); ok('מסד גרסה 2: מה שהוקלד נשאר בטופס', await old.inp('מה קנית').inputValue() === 'אחרי שדרוג המסד');
    await neu.pg.reload(); await neu.pg.locator('.loading').waitFor(); await sleep(500);
    const t = await neu.text(); ok('[F8] מסד שלא נפתח: לא אומרים שהדפדפן לא מאפשר לשמור כשיש רישומים', !t.includes('לא מאפשר לשמור'), t);
    await ctx.close();
  },

  async 'החיבור נופל בהתקנה הראשונה'() {
    const ctx = await context(); S2.drop.add('style.css');
    const h = await open(ctx, S2.url); await sleep(1500); S2.drop.clear();
    ok('התקנה שנקטעה: לא טוענים שהדף מוכן', !(await h.text()).includes('✓ הדף שמור'));
    const ready = await h.pg.getByText('✓ הדף שמור במכשיר').waitFor({ timeout: 18000 }).then(() => true, () => false);
    ok('[F6] התקנה שנקטעה: החיבור חזר, ומי שמשאיר את הדף פתוח (כמו שכתוב לו) מקבל דף מוכן', ready, 'אחרי 18 שניות עדיין לא מוכן');
    await h.pg.reload(); ok('התקנה שנקטעה: פתיחה נוספת מתקנת', await h.pg.getByText('✓ הדף שמור במכשיר').waitFor({ timeout: 8000 }).then(() => true, () => false));
    await ctx.close();
  },

  async 'sw.js לא ירד'() {
    const ctx = await context(); S3.drop.add('/shetach/sw.js');
    const h = await open(ctx, S3.url); await sleep(1500);
    const t = await h.text(); ok('[F6] חיבור שנפל לא מוצג כ"הדפדפן הזה לא שומר את הדף"', !t.includes('הדפדפן הזה לא שומר'), t.slice(-160));
    S3.drop.clear(); await ctx.close();
  },

  async 'שתי לשוניות'() {
    const ctx = await context(), a = await open(ctx, S4.url);
    await a.expense('דלק'); await a.expense('צבע', '70');
    const b = await open(ctx, S4.url);
    const edit = (h, w) => h.pg.locator('.row', { hasText: w }).getByRole('button', { name: 'עריכה' }).tap();
    await edit(a, 'דלק'); await a.vis(true);
    await edit(b, 'דלק'); await b.inp('סכום בשקלים').fill('500'); await b.tap('שמירה'); await b.pg.getByText('500 ₪').waitFor();
    await a.vis(false); await sleep(300); await a.inp('ספק').fill('פז'); await a.tap('שמירה'); await sleep(500);
    const fuel = (await a.disk()).find((e) => e.what === 'דלק');
    ok('[F1] שתי לשוניות: סכום שהושלם בלשונית אחת לא נמחק בשמירה מהשנייה', fuel.value === 50000 || await a.dialog() > 0, 'בדיסק: ' + JSON.stringify(fuel));
    await a.vis(true); await a.pg.reload(); await a.inp('ספק').waitFor(); await a.tap('שמירה'); await a.pg.getByText('הרישום השתנה בינתיים').waitFor();
    ok('[F1] גם אחרי טעינה מחדש של הטיוטה לא דורסים', (await a.disk()).find((e) => e.what === 'דלק').value === 50000);
    await a.tap('לפתוח את מה ששמור'); ok('[F1] נפתח מה ששמור', await a.inp('סכום בשקלים').inputValue() === '500'); await a.tap('ביטול');
    await edit(a, 'צבע'); await a.vis(true); await b.vis(true); await b.vis(false); await sleep(300);
    await b.pg.locator('.row', { hasText: 'צבע' }).getByRole('button', { name: 'מחיקה' }).tap(); await b.tap('מחיקה'); await sleep(300);
    ok('שתי לשוניות: נמחק מהדיסק', (await b.disk()).length === 1);
    await a.vis(false); await sleep(300); await a.tap('שמירה'); await sleep(500);
    ok('[F1] שתי לשוניות: רישום שנמחק לא חוזר בלי לומר', (await a.disk()).length === 1 || await a.dialog() > 0, 'חזר לדיסק');
    await ctx.close();
  },

  async 'טיוטה ישנה אחרי נפילה'() {
    const ctx = await context(), a = await open(ctx, S4.url);
    await a.tap('הוצאה'); await a.inp('מה קנית').fill('מלט'); await a.inp('סכום בשקלים').fill('300');
    await a.vis(true); const draft = await a.pg.evaluate(() => sessionStorage.getItem('fieldlog.draft')); await a.vis(false);
    await a.tap('שמירה'); await a.pg.locator('.row', { hasText: 'מלט' }).waitFor();
    // הטאבלט כבה לפני שמחיקת הטיוטה הגיעה לדיסק: הלשונית משוחזרת עם הטיוטה הישנה
    const b = await open(ctx, S4.url, (d) => { if (!sessionStorage.getItem('fieldlog.draft')) sessionStorage.setItem('fieldlog.draft', d); }, draft);
    if (await b.form()) { await b.tap('שמירה'); await sleep(500); }
    const n = (await b.disk()).filter((e) => e.what === 'מלט').length;
    ok('[F3] טיוטה של רישום שכבר נשמר לא יוצרת כפילות', n === 1, 'בדיסק ' + n + ' רישומים זהים');
    const c = await open(ctx, S4.url, () => sessionStorage.setItem('fieldlog.draft', '{"v":2,"tab":0}'));
    ok('[F8] טיוטה במבנה של גרסה אחרת לא משביתה את הדף', await c.pg.getByRole('button', { name: 'קבלת כסף', exact: true }).isVisible(), await c.text());
    await ctx.close();
  },

  async 'אין מקום במכשיר'() {
    const ctx = await context(), h = await open(ctx, S4.url), cdp = await ctx.newCDPSession(h.pg);
    await h.expense('q-first', '1');
    await cdp.send('Storage.overrideQuotaForOrigin', { origin: S4.origin, quotaSize: 1 });
    let saved = 1, hit = false;
    for (let i = 0; i < 14 && !hit; i++) {
      await h.tap('הוצאה'); await h.inp('מה קנית').fill('q' + i); await h.inp('ספק').fill('ש'.repeat(200)); await h.tap('שמירה');
      await h.pg.locator('.dialog, .big').first().waitFor();
      if (await h.dialog()) hit = true; else { saved++; await sleep(500); }
    }
    ok('אין מקום: מספר הרישומים בדיסק שווה למספר ההודעות "נשמר"', (await h.disk()).length === saved, `${(await h.disk()).length} / ${saved}`);
    if (!hit) skip('אין מקום: הודעה ושמירה חוזרת', 'כרום לא החזיר QuotaExceeded למרות המגבלה');
    else {
      ok('אין מקום: מוצג "לא נשמר"', (await h.text()).includes('לא נשמר')); await h.tap('אישור');
      ok('אין מקום: הטופס נשאר', (await h.inp('מה קנית').inputValue()).startsWith('q'));
      await cdp.send('Storage.overrideQuotaForOrigin', { origin: S4.origin });
      let again = false;
      for (let i = 0; i < 12 && !again; i++) { await h.tap('שמירה'); await h.pg.locator('.dialog, .big').first().waitFor(); if (await h.dialog()) { await h.tap('אישור'); await sleep(500); } else again = true; }
      if (again) ok('אין מקום: אחרי שהתפנה נשמר פעם אחת בדיוק', (await h.disk()).length === saved + 1); else skip('אין מקום: שמירה חוזרת', 'כרום עוד מחזיק את המגבלה במטמון');
    }
    await ctx.close();
  },

  async 'הנתונים נמחקו כשהדף פתוח'() {
    const ctx = await context(), h = await open(ctx, S4.url), cdp = await ctx.newCDPSession(h.pg);
    await h.expense('היה כאן', '100');
    await cdp.send('Storage.clearDataForOrigin', { origin: S4.origin, storageTypes: 'indexeddb' }); await sleep(500);
    await h.vis(true); await h.vis(false); await sleep(700);
    const t = await h.text(); ok('[F9] נתונים שנמחקו: הדף אומר שמשהו חסר, ולא סתם "אין רישומים"', t.includes('הנתונים נמחקו מהדפדפן'), t);
    await h.tap('להחזיר'); await h.pg.getByText('היה כאן').waitFor(); ok('[F9] והרישומים חזרו לדיסק', (await h.disk()).length === 1);
    await h.expense('אחרי מחיקה', '5'); ok('נתונים שנמחקו: אפשר להמשיך לרשום', (await h.disk()).length === 2);
    await ctx.close();
  },

  async 'שיתוף'() {
    const ctx = await context(), h = await open(ctx, S4.url);
    await h.expense('לשיתוף', '9');
    // כמו בכרום: שיתוף שני בזמן שהראשון פתוח נדחה
    await h.pg.evaluate(() => { let busy = false; navigator.canShare = () => true; navigator.share = () => { if (busy) return Promise.reject(new DOMException('An earlier share has not yet completed.', 'InvalidStateError')); busy = true; return new Promise(() => {}); }; });
    await h.dbl(h.pg.getByRole('button', { name: 'ייצוא כל הרישומים ושיתוף', exact: true })); await sleep(300);
    ok('[F7] נגיעה כפולה בייצוא לא אומרת "השיתוף לא נפתח" בזמן שהוא פתוח', !(await h.text()).includes('השיתוף לא נפתח'));
    const ctx2 = await context(), g = await open(ctx2, S4.url); await g.expense('לשיתוף', '9');
    await g.pg.evaluate(() => { navigator.canShare = () => true; navigator.share = () => Promise.resolve(); }); // באנדרואיד: נפתר כשנבחרה אפליקציה, גם אם לא נשלח דבר
    await g.tap('ייצוא כל הרישומים ושיתוף'); await sleep(400);
    ok('[F7] בחירת אפליקציה בחלון השיתוף לא נרשמת לבדה כ"ייצוא אחרון"', !(await g.text()).includes('ייצוא אחרון'), 'נרשם בלי לשאול אם הקובץ נשלח');
    await ctx.close(); await ctx2.close();
  },

  async 'זמנים'() {
    const at = async (iso) => { const ctx = await context(), pg = await ctx.newPage(); await pg.clock.setFixedTime(new Date(iso)); const h = hands(pg); await pg.goto(S4.url); await pg.locator('.filter').waitFor(); h.end = () => ctx.close(); return h; };
    const il = (e) => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jerusalem' }).format(new Date(e.time));
    let h = await at('2026-12-29T22:10:00Z'); // 00:10 בישראל
    await h.shift(14, '00', 23, '30'); const hint = await h.text(); await h.tap('שמירה'); await h.pg.locator('.row').first().waitFor();
    ok('[F2] 00:10, משמרת 14:00–23:30 שהסתיימה הרגע נרשמת על אתמול', il((await h.disk())[0]) === '2026-12-29' || hint.includes('אתמול'), 'נרשמה על ' + il((await h.disk())[0])); await h.end();
    h = await at('2026-12-29T21:59:50Z'); await h.shift(8, '00', 16, '00'); const shown = (await h.text()).match(/יום \S+ (\d+)\.12\.2026/g)?.pop();
    await h.pg.clock.setFixedTime(new Date('2026-12-29T22:00:04Z')); await h.tap('שמירה'); await h.pg.locator('.dialog, .row').first().waitFor();
    const e = (await h.disk())[0]; ok('[F2] שמירה שניות אחרי חצות: נשמר התאריך שהוצג בטופס', !e || il(e) === '2026-12-29', `הוצג ${shown}, נשמר ${e && il(e)}`); await h.end();
    h = await at('2027-03-26T04:00:00Z'); await h.shift(22, '00', 6, '00'); let t = await h.text();
    ok('[F5] ליל המעבר לשעון קיץ: 22:00–06:00 הן 7 שעות', t.includes('סך הכול 7:00') || t.includes('שעון'), t.match(/סך הכול[^\n]*/)?.[0]); await h.end();
    h = await at('2027-10-31T05:00:00Z'); await h.shift(22, '00', 6, '00'); t = await h.text();
    ok('[F5] ליל המעבר לשעון חורף: 22:00–06:00 הן 9 שעות', t.includes('סך הכול 9:00') || t.includes('שעון'), t.match(/סך הכול[^\n]*/)?.[0]); await h.end();
    h = await at('2026-12-29T10:00:00Z'); await h.tap('שעות עבודה'); await h.tap('בחירת עובד  ▼'); await h.picks('דימי'); await h.tap('מספר שעות'); await h.inp('מספר שעות').fill('8.30');
    t = await h.text(); ok('[F4] "8.30": לפני השמירה רואים מה יירשם (8 שעות ו-18 דקות)', /18|8:30/.test(t.split('עובד')[1] ?? ''), 'אין שום רמז שזה לא שמונה וחצי'); await h.end();
    h = await at('2019-01-01T06:00:00Z'); await h.tap('הוצאה'); await h.pg.locator('button', { hasText: /^יום / }).first().tap();
    ok('[F5] שעון שהתאפס ל-2019: אפשר לבחור את התאריך האמיתי, או שמוצגת אזהרה', !(await h.pg.locator('.dialog').getByRole('button', { name: 'הבא' }).isDisabled()) || (await h.text()).includes('שעון'), 'התאריך חסום ואין אזהרה'); await h.end();
  },

  async 'נגיעות כפולות'() {
    for (const vp of [TABLET, { width: 1280, height: 800 }, { width: 600, height: 960 }]) {
      const ctx = await context({ viewport: vp }), h = await open(ctx, S4.url), bad = [], pg = h.pg;
      const calm = async (n) => { if (await h.dialog()) { bad.push(n + ': נפתח חלון «' + (await pg.locator('.dialog h2').innerText()) + '»'); await pg.locator('.dialog .foot button').last().tap(); } if (!(await h.form())) bad.push(n + ': הטופס נסגר'); if ((await h.disk()).length) bad.push(n + ': נשמר רישום'); };
      const button = (name) => pg.locator('.dialog:visible, #app').last().getByRole('button', { name, exact: true }).first();
      await h.dbl(button('שעות עבודה')); await calm('פתיחת טופס');
      await h.tap('בחירת עובד  ▼'); await h.dbl(pg.locator('.options button').first()); await calm('בחירת עובד');
      if (!(await h.text()).includes('דימי ▼')) { bad.push('העובד השתנה'); }
      await h.tap('בלי אתר  ▼'); await h.dbl(pg.locator('.options button').first()); await calm('בחירת אתר');
      await h.tap('שעת כניסה: --:--'); await h.dbl(button('אישור')); await calm('אישור שעת כניסה');
      if (!(await h.text()).includes('שעת כניסה: 07:00')) bad.push('שעת הכניסה השתנתה');
      await h.tap('שעת יציאה: --:--'); await h.dbl(button('אישור')); await calm('אישור שעת יציאה');
      if (!(await h.text()).includes('שעת יציאה: 16:00')) bad.push('שעת היציאה השתנתה');
      await pg.locator('button', { hasText: /^יום / }).first().tap(); await h.dbl(pg.locator('.dialog .cells .on')); await calm('בחירת תאריך');
      if (!(await h.form())) { bad.push('הטופס אבד, שאר הנגיעות לא נבדקו'); } else {
        await h.dbl(button('שמירה')); await sleep(300);
        if ((await h.disk()).length !== 1) bad.push('שמירה כפולה: ' + (await h.disk()).length);
        if (await h.dialog()) { bad.push('אחרי שמירה נפתח «' + (await pg.locator('.dialog h2').innerText()) + '»'); await pg.locator('.dialog .foot button').last().tap(); }
        if (await h.form()) { bad.push('אחרי שמירה נפתח טופס'); await h.tap('ביטול'); }
        await h.expense('א', '1'); await h.expense('ב', '2');
        await h.dbl(button('מחיקה')); if ((await h.disk()).length !== 3) bad.push('נגיעה כפולה במחיקה מחקה בלי אישור');
        if (!(await h.dialog())) await h.tap('מחיקה');
        await h.dbl(button('מחיקה')); if ((await h.disk()).length !== 2) bad.push('אישור מחיקה כפול: נשארו ' + (await h.disk()).length);
        if (await h.dialog()) await pg.locator('.dialog .foot button').last().tap();
      }
      ok(`נגיעה כפולה בכל כפתור ${vp.width}×${vp.height}`, bad.length === 0, bad.join(' · '));
      await ctx.close();
    }
  },

  async 'מקלדת פתוחה, דפדפן ישן, אלפי רישומים'() {
    let ctx = await context(), h = await open(ctx, S4.url);
    for (const [w, ht] of [[1280, 340], [1024, 300], [800, 560], [600, 420]]) {
      const bad = [], pg = h.pg; await pg.setViewportSize(TABLET);
      await h.tap('הוצאה'); await h.inp('סכום בשקלים').tap(); await pg.setViewportSize({ width: w, height: ht }); await sleep(150);
      const seen = (loc) => loc.evaluate((n) => { n.scrollIntoView({ block: 'nearest' }); const r = n.getBoundingClientRect(), t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return r.top >= 0 && r.bottom <= innerHeight + 1 && (t === n || n.contains(t)); });
      if (!(await seen(h.inp('סכום בשקלים')))) bad.push('שדה הסכום');
      if (!(await seen(pg.getByRole('button', { name: 'שמירה', exact: true })))) bad.push('כפתור שמירה');
      await pg.locator('.bar', { hasText: 'בלי אתר' }).getByRole('button', { name: 'הוספה' }).tap(); await sleep(450);
      if (!(await seen(pg.locator('.dialog input')))) bad.push('שדה בחלון הוספה');
      if (!(await seen(pg.locator('.dialog').getByRole('button', { name: 'הוספה', exact: true })))) bad.push('כפתור הוספה בחלון');
      await h.tap('ביטול'); await h.tap('ביטול');
      ok(`מקלדת פתוחה, נשאר ${w}×${ht}: אפשר להגיע לכל השדות והכפתורים`, bad.length === 0, bad.join(' · '));
    }
    await ctx.close();

    ctx = await context(); h = await open(ctx, S4.url, () => { // קירוב לכרום 50: חסרים שיתוף, storage ו-File
      for (const k of ['share', 'canShare', 'storage']) Object.defineProperty(Navigator.prototype, k, { value: undefined, configurable: true });
      window.File = undefined; delete Array.prototype.flat; delete Array.prototype.flatMap; delete Object.entries; delete Object.values; delete Promise.prototype.finally; delete String.prototype.padStart;
      const tx = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (a, b) { return tx.call(this, a, b); };
    });
    const errs = []; h.pg.on('pageerror', (e) => errs.push(e.message));
    await h.expense('דפדפן ישן', '5');
    const [dl] = await Promise.all([h.pg.waitForEvent('download'), h.tap('ייצוא כל הרישומים ושיתוף')]);
    ok('דפדפן ישן: שמירה, והייצוא יורד כקובץ', readFileSync(await dl.path(), 'utf8').includes('דפדפן ישן') && errs.length === 0, errs.join());
    await ctx.close();

    ctx = await context(); h = await open(ctx, S4.url);
    await h.pg.evaluate(() => new Promise((res) => { const r = indexedDB.open('fieldlog'); r.onsuccess = () => { const db = r.result, tx = db.transaction('entries', 'readwrite'), s = tx.objectStore('entries'), now = Date.now(); for (let i = 0; i < 4000; i++) s.add({ type: 1 + i % 3, time: now - i * 18e5, value: i % 5 ? 833 : null, start: -1, end: -1, site: 'בויאן', worker: 'דימי', what: 'ברגים ' + i, supplier: 'ספק', from: 'משה', payment: 'מזומן' }); tx.oncomplete = () => { db.close(); res(); }; }; }));
    await (await ctx.newCDPSession(h.pg)).send('Emulation.setCPUThrottlingRate', { rate: 6 });
    let t0 = Date.now(); await h.pg.reload(); await h.pg.locator('.row').first().waitFor({ timeout: 15000 }); const opened = Date.now() - t0;
    t0 = Date.now(); await h.expense('חדש בין אלפים', '7'); const save = Date.now() - t0;
    const [big] = await Promise.all([h.pg.waitForEvent('download'), h.tap('שמירה בטאבלט')]);
    const lines = readFileSync(await big.path(), 'utf8').trim().split('\r\n').length - 1;
    ok(`4,000 רישומים במעבד איטי פי 6: פתיחה ${opened}ms, טופס+שמירה ${save}ms, בקובץ ${lines}`, opened < 6000 && save < 5000 && lines === 4001);
    await ctx.close();
  },

  async 'הסוללה נגמרת מיד אחרי "נשמר"'() {
    const profile = mkdtempSync(join(tmpdir(), 'shetach-kill-'));
    const start = async () => { const c = await chromium.launchPersistentContext(profile, { executablePath: CHROME, viewport: TABLET, hasTouch: true, timezoneId: 'Asia/Jerusalem', args: ['--no-sandbox'] }); return [c, await open(c, S4.url)]; };
    let [c, h] = await start();
    for (let i = 0; i < 5; i++) await h.expense('כיבוי' + i, '10');
    try { execFileSync('pkill', ['-9', '-f', profile]); } catch { /* נבדק למטה */ }
    await Promise.race([c.close().catch(() => {}), sleep(1500)]);
    [c, h] = await start(); await h.pg.locator('.row').first().waitFor().catch(() => {});
    ok('הדפדפן נהרג (kill -9) אחרי "נשמר": כל חמשת הרישומים שם', (await h.disk()).length === 5, (await h.disk()).length);
    await Promise.race([c.close().catch(() => {}), sleep(1500)]);
  },
};

// ארבעה מסלולים במקביל, כדי לסיים בזמן
const queue = Object.entries(tests);
await Promise.all([0, 1, 2, 3].map(async () => {
  while (queue.length) { const [name, run] = queue.shift(); try { await run(); } catch (e) { ok('התרחיש «' + name + '» רץ עד הסוף', false, 'נעצר: ' + e.message.split('\n').slice(0, 3).join(' ')); } }
}));
await Promise.race([browser.close(), sleep(2000)]);
finish();
