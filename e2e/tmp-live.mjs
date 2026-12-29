import { chromium } from 'playwright-core';
import { createHash } from 'crypto';
import { readFileSync } from 'fs';
import { mkdtempSync } from 'fs';
const B = 'https://orbit-il.com';
const after = process.env.PHASE === 'after';
let bad = 0; const ok = (n, c, x = '') => { if (!c) bad++; console.log((c ? '✅ ' : '❌ ') + n + ' ' + x); };
const sha = (b) => createHash('sha256').update(b).digest('hex').slice(0, 12);
const v = await (await fetch(B + '/version.json?x=' + Date.now())).text(); console.log('version', v);
const profile = mkdtempSync('/tmp/live-');
const launch = () => chromium.launchPersistentContext(profile, { executablePath: process.env.CHROME_PATH, viewport: { width: 800, height: 1280 }, hasTouch: true, locale: 'he-IL', timezoneId: 'Asia/Jerusalem', args: ['--no-sandbox'] });
let ctx = await launch(); let pg = ctx.pages()[0];
const errs = []; pg.on('pageerror', (e) => errs.push(e.message));
for (const p of ['/', '/?org=demo', '/?org=maor-hachesed', '/orbit/store/', '/orbit/kitchen/', '/orbit/orbit-news.html']) {
  errs.length = 0;
  const r = await pg.goto(B + p, { waitUntil: 'load' }); await pg.waitForTimeout(5000);
  const t = (await pg.locator('body').innerText()).replace(/\s+/g, ' ').trim();
  console.log('ORBIT', p, r.status(), 'len', t.length, 'sha', sha(t), 'errors', errs.length, JSON.stringify(errs.slice(0, 2)), '|', t.slice(0, 110));
  ok('נטען ' + p, r.status() === 200 && t.length > 40);
  if (/shetach|רישום שטח/.test(await pg.content())) ok('אין זכר לדף החדש ב' + p, false);
}
if (after) {
  for (const f of ['index.html', 'app.js', 'style.css', 'sw.js', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png']) {
    const r = await fetch(`${B}/shetach/${f}?x=${Date.now()}`); const b = Buffer.from(await r.arrayBuffer());
    ok('קובץ חי זהה למה שנבדק: ' + f, r.status === 200 && sha(b) === sha(readFileSync('public/shetach/' + f)));
  }
  const keys = () => pg.evaluate(async () => JSON.stringify([Object.keys(localStorage).sort(), (await indexedDB.databases()).map((d) => d.name).filter((n) => n !== 'fieldlog').sort()]));
  await pg.goto(B + '/'); await pg.waitForTimeout(3000); const k0 = await keys();
  const out = []; const post = [];
  errs.length = 0;
  const r = await pg.goto(B + '/shetach/'); ok('הדף נפתח', r.status() === 200);
  ctx.on('request', (q) => { if (q.method() !== 'GET') post.push(q.url()); if (!q.url().startsWith(B + '/shetach/') && !q.url().startsWith('blob:')) out.push(q.url()); });
  await pg.getByText('✓ הדף שמור במכשיר').waitFor({ timeout: 40000 }); ok('✓ הדף שמור במכשיר מופיע', true);
  ok('noindex', /noindex/.test(await pg.locator('meta[name=robots]').getAttribute('content')));
  const tap = (n) => pg.locator('.dialog:visible, #app').last().getByRole('button', { name: n, exact: true }).first().tap();
  await tap('הוצאה'); await pg.getByLabel('מה קנית', { exact: true }).fill('בדיקה מומצאת'); await pg.getByLabel('סכום בשקלים', { exact: true }).fill('12.50'); await tap('מזומן'); await tap('שמירה');
  await pg.locator('.row').first().waitFor();
  const has = async () => (await pg.locator('.row').count()) === 1 && (await pg.locator('.row').innerText()).includes('בדיקה מומצאת');
  ok('רישום מומצא נשמר', await has());
  await pg.reload(); await pg.locator('.row').first().waitFor(); ok('נשאר אחרי רענון', await has());
  await ctx.close(); ctx = await launch(); await ctx.setOffline(true); pg = ctx.pages()[0];
  await pg.goto(B + '/shetach/'); await pg.locator('.row').first().waitFor({ timeout: 15000 }); ok('אחרי סגירת הדפדפן ובלי אינטרנט: נפתח והרישום שם', await has());
  await ctx.setOffline(false);
  await pg.locator('.row').getByRole('button', { name: 'מחיקה', exact: true }).tap(); await pg.locator('.dialog:visible').getByRole('button', { name: 'מחיקה', exact: true }).tap().catch(() => {});
  await pg.waitForTimeout(1500); ok('הרישום המומצא נמחק', (await pg.locator('.row').count()) === 0);
  ok('שום דבר לא נשלח ולא יצא החוצה', post.length === 0 && out.length === 0, JSON.stringify([post, out].flat().slice(0, 4)));
  ok('בלי שגיאות', errs.length === 0, JSON.stringify(errs));
  await pg.goto(B + '/'); await pg.waitForTimeout(3000); ok('מה שאורביט שומר בדפדפן לא השתנה', (await keys()) === k0, k0);
  const m = await fetch('https://meorhachessed.com/?x=' + Date.now()); console.log('meorhachessed', m.status, sha(Buffer.from(await m.arrayBuffer())));
}
console.log(bad ? 'נכשלו ' + bad : 'הכול עבר'); await ctx.close(); process.exit(bad ? 1 : 0);
