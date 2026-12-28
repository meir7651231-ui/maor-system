/**
 * סמוק 💳 חיוב-אשראי ⇒ כרטיס-התורם, **מול ענן-בדיקה אמיתי** (אמולטור Firestore+Auth, ה-Rules של הריפו).
 * מאור, 28.12.2026: «תרם באשראי ולא רואים אצלו». נתונים מומצאים בלבד. דורש build קודם.
 *  הרצה: npx firebase emulators:exec --only firestore,auth --project demo-maor \
 *         'node e2e/card-charges-cloud-smoke.mjs'
 *  א. חיוב שהגיע כשהתוכנה סגורה · ב. חיוב שהגיע כשהיא פתוחה · ג. סולה / שם-בלבד ⇒ מוצג בכרטיס, רישום בלחיצה
 *  ד. חיוב שנעלם בעבר (מסומן טופל, לא בכרטיס) ⇒ מאותר ומוחזר באישור.
 */
import { chromium } from 'playwright-core';
import { createServer as http, request } from 'http';
import { createServer as https } from 'https';
import { connect } from 'net';
import { execFileSync } from 'child_process';
import { readFileSync, existsSync, statSync, mkdtempSync } from 'fs';
import { tmpdir } from 'os';
import { join, extname, dirname } from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';

const HERE = dirname(fileURLToPath(import.meta.url));
const { mapPaymentCallback } = createRequire(import.meta.url)('../functions/paymentMap.js');
const DIST = process.env.DIST_DIR ?? join(HERE, '..', 'dist');
const CHROME = process.env.CHROME_PATH ?? '/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
const SHOTS = process.env.SHOTS_DIR;
const PROJECT = 'demo-maor', ORG = 'testorg', MAIL = 'manager@example.com', PASS = 'secret-123';
const PORT = 8291, TLS = 8292, TUNNEL = 8293;
let bad = 0;
const check = (ok, what) => { console.log((ok ? '✅ ' : '❌ ') + what); if (!ok) bad++; };

// ── אתר סטטי, עם קונפיג שמצביע לפרויקט-הבדיקה ──
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png' };
const rootCfg = JSON.stringify({ slug: 'default', orgName: 'בדיקה', theme: 'or-rishon', modules: {}, features: {}, firebase: { apiKey: 'x', authDomain: 'x', projectId: PROJECT, appId: '1:1:web:1' } });
http((req, res) => {
  const path = decodeURIComponent(req.url.split('?')[0]);
  if (path === '/config.json') { res.setHeader('Content-Type', MIME['.json']); return res.end(rootCfg); }
  if (path.startsWith('/c/')) { res.statusCode = 404; return res.end(); }
  let p = join(DIST, path);
  if (!existsSync(p) || !statSync(p).isFile()) p = join(DIST, 'index.html');
  res.setHeader('Content-Type', MIME[extname(p)] ?? 'application/octet-stream');
  res.end(readFileSync(p));
}).listen(PORT);
// ── הכתובות של גוגל ⇒ האמולטורים (TLS עצמי, רק בדפדפן הזה) ──
const dir = mkdtempSync(join(tmpdir(), 'tls-'));
execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=local', '-keyout', join(dir, 'k'), '-out', join(dir, 'c')], { stdio: 'ignore' });
https({ key: readFileSync(join(dir, 'k')), cert: readFileSync(join(dir, 'c')) }, (req, res) => {
  const host = req.headers.host.split(':')[0];
  const fs = host.startsWith('firestore');
  const up = request({ host: '127.0.0.1', port: fs ? 8080 : 9099, method: req.method, path: fs ? req.url : '/' + host + req.url, headers: { ...req.headers, host: '127.0.0.1' } }, (r) => { res.writeHead(r.statusCode, r.headers); r.pipe(res); r.on('error', () => res.destroy()); });
  up.on('error', () => res.destroy());
  res.on('close', () => up.destroy());
  req.pipe(up);
}).listen(TLS);
// כל חיבור החוצה מהדפדפן מנותב לכאן ⇒ שום בקשה לא יוצאת מהמחשב
http().on('connect', (_req, sock) => {
  const to = connect(TLS, '127.0.0.1', () => { sock.write('HTTP/1.1 200 OK\r\n\r\n'); to.pipe(sock); sock.pipe(to); });
  to.on('error', () => sock.destroy());
  sock.on('error', () => to.destroy());
}).listen(TUNNEL);

// ── זריעה דרך REST של האמולטור ──
const BASE = `http://127.0.0.1:8080/v1/projects/${PROJECT}/databases/(default)/documents`;
const val = (v) => v === null || v === undefined ? { nullValue: null } : typeof v === 'string' ? { stringValue: v } : typeof v === 'boolean' ? { booleanValue: v }
  : typeof v === 'number' ? (Number.isInteger(v) ? { integerValue: String(v) } : { doubleValue: v })
    : Array.isArray(v) ? { arrayValue: { values: v.map(val) } } : { mapValue: { fields: Object.fromEntries(Object.entries(v).map(([k, x]) => [k, val(x)])) } };
const plain = (v) => 'arrayValue' in v ? (v.arrayValue.values ?? []).map(plain) : 'mapValue' in v ? obj(v.mapValue.fields) : 'integerValue' in v ? +v.integerValue : Object.values(v)[0];
const obj = (f = {}) => Object.fromEntries(Object.entries(f).map(([k, v]) => [k, plain(v)]));
const own = { Authorization: 'Bearer owner', 'Content-Type': 'application/json' };
const commit = async (docs) => {
  for (let i = 0; i < docs.length; i += 400) {
    const r = await fetch(BASE + ':commit', { method: 'POST', headers: own, body: JSON.stringify({ writes: docs.slice(i, i + 400).map(([p, d]) => ({ update: { name: `projects/${PROJECT}/databases/(default)/documents/${p}`, fields: val(d).mapValue.fields } })) }) });
    if (!r.ok) throw new Error(await r.text());
  }
};
const read = async (p) => { const r = await fetch(BASE + '/' + p, { headers: own }); return r.ok ? obj((await r.json()).fields) : null; };
const day = (n) => { const d = new Date(Date.now() - n * 864e5); return `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`; };
/** חיוב כמו שהשרת כותב אותו מה-CallBack של נדרים. */
const charge = (tid, amount, who, extra = {}, daysAgo = 0) => {
  const raw = { ClientName: who.name, Phone: who.phone ?? '', Amount: amount.toFixed(2), Currency: '1', TransactionTime: day(daysAgo) + ' 01:16:54', TransactionId: tid, LastNum: '0000' };
  const m = mapPaymentCallback({ ...raw, org: ORG });
  return [`orgs/${ORG}/incomingPayments/nedarim-${tid}`, { ...m, txnId: tid, raw, at: new Date(Date.now() - daysAgo * 864e5).toISOString(), status: 'pending', ...extra }];
};
const sup = (id, name, phone) => [`orgs/${ORG}/supporters/${id}`, { id, skey: '_shared_', name, phone, email: '', address: '', city: '', idNum: '', cat: '', forWho: '', notes: '', donations: [], count: 0, ils: 0, usd: 0, first: '', last: '', nextDate: '' }];
const A = { name: 'תורם אלף', phone: '050-0000001' }, B = { name: 'תורמת בית', phone: '050-0000002' };
// ריצה חוזרת מול אותו אמולטור מתחילה נקייה
await fetch(`http://127.0.0.1:8080/emulator/v1/projects/${PROJECT}/databases/(default)/documents`, { method: 'DELETE' });
await fetch(`http://127.0.0.1:9099/emulator/v1/projects/${PROJECT}/accounts`, { method: 'DELETE', headers: own });
await commit([
  [`platformOrgs/${ORG}`, { orgName: 'בדיקה', provisioned: true, manager: MAIL, members: [MAIL], config: { slug: ORG, orgName: 'בדיקה', theme: 'or-rishon', modules: {}, features: {}, integrations: { payments: { enabled: true } } } }],
  [`orgs/${ORG}/meta/org`, { v: 6, seq: 1, receiptSeq: 0, donationSeq: 0, orgName: 'בדיקה' }],
  sup('sA', A.name, '0500000001'), sup('sB', B.name, '0500000002'),
  ...Array.from({ length: 3000 }, (_, i) => sup('x' + i, 'תורם מספר ' + i, '0521' + String(i).padStart(6, '0'))),
  [`orgs/${ORG}/families/f1`, { id: 'f1', name: 'משפחת בדיקה', father: 'אב', mother: 'אם', fatherId: '', motherId: '', phone: '0500000009', phone2: '', email: '', city: '', address: '', community: '', maritalStatus: '', language: '', tzedaka: '', fullSefach: false, discount: '', status: 'active', notes: '', members: [{ id: 'm1', first: 'ילד', gender: 'm', birth: '2015-01-01', idNum: '', phone: '', phone2: '', school: '', grade: '', health: '', mSefach: false }] }],
  [`orgs/${ORG}/courses/c1`, { id: 'c1', name: 'חוג בדיקה', teacherId: '', roomId: '', description: '', price: 100, price1: 0, price2: 0, price1Name: '', price2Name: '', model: 'monthly', size: 0, start: '2026-09-01', end: '2027-06-30', weekday: 1, time: '16:00', maxStudents: 20, gender: 'all', ageMin: 0, ageMax: 99, sessions: [], groups: [] }],
  [`orgs/${ORG}/enrollments/e1`, { id: 'e1', memberId: 'm1', courseId: 'c1', plan: 'monthly', purchased: 0, used: 0, group: '', absences: [], payments: [], totalDue: 500, dueDate: '', status: 'active', note: '', enrolledAt: '2026-09-01' }],
  charge('9001', 180, A),
  charge('9002', 90, A, { status: 'handled', handledAt: new Date().toISOString() }, 40),
]);
await fetch(`http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/projects/${PROJECT}/accounts`, { method: 'POST', headers: own, body: JSON.stringify({ email: MAIL, password: PASS, emailVerified: true }) });

const b = await chromium.launch({ executablePath: CHROME, args: ['--no-sandbox', '--ignore-certificate-errors'], proxy: { server: `http://127.0.0.1:${TUNNEL}`, bypass: 'localhost' } });
const ctx = await b.newContext({ viewport: { width: 1280, height: 950 }, locale: 'he-IL', timezoneId: 'Asia/Jerusalem', ignoreHTTPSErrors: true, serviceWorkers: 'block' });
const page = await ctx.newPage();
page.setDefaultTimeout(8000);
// חלון «פתיחת יום עבודה» קופץ כשיש משפחות
await page.addLocatorHandler(page.getByRole('button', { name: /פתיחת יום/ }), (b) => b.click());
const errs = [];
page.on('pageerror', (e) => errs.push(String(e)));
if (process.env.DEBUG) { page.on('response', async (r) => { if (r.status() >= 400) console.log('  !!', r.status(), r.url().slice(0, 150), (await r.text().catch(() => '')).slice(0, 300)); }); page.on('console', (m) => console.log('  ·', m.text().slice(0, 300))); page.on('requestfailed', (r) => console.log('  ✗', r.url().slice(0, 160), r.failure()?.errorText)); }
const shot = (n) => (SHOTS ? page.screenshot({ path: join(SHOTS, n + '.png') }) : null);
const until = async (fn, ms = 20_000) => { const t = Date.now(); for (;;) { if (await fn()) return true; if (Date.now() - t > ms) return false; await page.waitForTimeout(250); } };
const synced = () => until(async () => (await page.locator('[title*="מסונכרן עם הענן"]').count()) > 0, 15_000);
// לחיצה על «תורמים» כשכרטיס פתוח משאירה את הכרטיס — אז חוזרים ממנו לרשימה בכפתור «כל התומכים».
const gotoDonors = async () => {
  const list = () => page.getByPlaceholder(/חיפוש לפי שם/).first().waitFor({ timeout: 2500 }).then(() => true, () => false);
  await page.locator('nav.side-nav button', { hasText: 'תורמים' }).first().click();
  if (await list()) return;
  await page.getByRole('button', { name: /כל התומכים/ }).first().click();
  if (!(await list())) throw new Error('רשימת-התורמים לא נפתחה');
};
const openCard = async (name) => {
  await gotoDonors();
  await page.getByPlaceholder(/חיפוש לפי שם/).first().fill(name);
  await page.waitForTimeout(500);
  await page.getByText(name, { exact: true }).first().click();
  await page.getByText(/— מתי וכמה/).first().waitFor({ timeout: 8000 });
};
const history = () => page.locator('.card', { hasText: '— מתי וכמה' }).last().innerText();
const histOf = async (id) => ((await read(`orgs/${ORG}/supporters/${id}`))?.hist ?? []).map((h) => h.txn);
const status = async (tid) => (await read(`orgs/${ORG}/incomingPayments/nedarim-${tid}`))?.status;

try {
  await page.goto(`http://localhost:${PORT}/?org=${ORG}`);
  await page.getByText('כניסה', { exact: true }).first().click();
  await page.locator('input[type=email]').first().fill(MAIL);
  await page.locator('input[type=password]').first().fill(PASS);
  await page.locator('input[type=password]').first().press('Enter');
  check(await synced(), 'כניסה וסנכרון מול ענן-הבדיקה');
  await page.waitForTimeout(3000);

  console.log('— א. חיוב שהגיע כשהתוכנה הייתה סגורה');
  await openCard(A.name);
  await shot('a-card');
  check((await history()).includes('180'), 'החיוב מופיע בכרטיס');
  check((await histOf('sA')).includes('9001'), 'החיוב שמור בענן, בכרטיס של התורם');
  check(await until(async () => (await status('9001')) === 'handled', 6000), 'החיוב ירד מרשימת-הממתינים');

  console.log('— א2. חזרה יומיומית: הכרטיסים כבר שמורים במחשב, החיוב הגיע כשהתוכנה סגורה');
  await page.goto('about:blank');
  await commit([charge('9005', 65, A)]);
  await page.goto(`http://localhost:${PORT}/?org=${ORG}`);
  check(await synced(), 'סנכרון אחרי פתיחה מחדש');
  await page.waitForTimeout(3000);
  await openCard(A.name);
  await shot('a2-card');
  const [inCard, inCloud, st] = [(await history()).includes('65'), (await histOf('sA')).includes('9005'), await status('9005')];
  check(inCard && inCloud && st === 'handled', `החיוב בכרטיס (${inCard}), בענן (${inCloud}), מצב ברשימה: ${st}`);
  if (process.env.ONLY_A) throw new Error('stop');
  check((await page.getByTestId('last-donation').innerText()).includes('180'), 'שורת "תרומה אחרונה" עם תאריך וסכום: ' + (await page.getByTestId('last-donation').innerText()));

  console.log('— ב. חיוב שהגיע כשהתוכנה פתוחה');
  await commit([charge('9003', 75, A)]);
  check(await until(async () => (await history()).includes('75')), 'החיוב נוסף לכרטיס הפתוח');
  check(await until(async () => (await status('9003')) === 'handled'), 'וירד מרשימת-הממתינים');

  console.log('— ג. סולה, ושם בלי טלפון');
  await commit([charge('9004', 54, { name: 'בית תורמת' }), [`orgs/${ORG}/incomingPayments/sola-77`, { amount: 36, currency: '$', name: B.name, phone: B.phone, email: '', reference: '77', txnId: '77', provider: 'sola', d: '2026-12-20', at: new Date().toISOString(), status: 'pending' }]]);
  await openCard(B.name);
  const box = page.getByTestId('card-pending-charges');
  check(await until(async () => (await box.count()) > 0 && (await box.innerText()).includes('54') && (await box.innerText()).includes('36')), 'שני החיובים מוצגים בכרטיס כממתינים');
  await page.getByTestId('card-pending-charges').scrollIntoViewIfNeeded();
  await shot('c-pending');
  const add = box.getByRole('button', { name: 'לרשום בכרטיס' });
  await add.last().click();
  await until(async () => (await box.innerText()).includes('$36') === false, 5000);
  await add.first().click();
  await box.getByRole('button', { name: 'זה התורם הנכון?' }).click();
  check(await until(async () => (await box.count()) === 0), 'אחרי הרישום אין ממתינים בכרטיס');
  check(await until(async () => (await histOf('sB')).length === 2 && (await status('9004')) === 'handled' && (await read(`orgs/${ORG}/incomingPayments/sola-77`)).status === 'handled'), 'שניהם שמורים בענן וסומנו טופל');
  await shot('c-card');

  console.log('— ד. חיוב שנעלם בעבר');
  await gotoDonors();
  await page.getByRole('button', { name: /תשלומים נכנסים/ }).first().click();
  const lost = page.getByTestId('lost-charges');
  await lost.getByRole('button', { name: /חיפוש חיובים חסרים/ }).click();
  check(await until(async () => /חיוב אחד חסר/.test(await lost.innerText())), 'נמצא בדיוק החיוב החסר');
  await shot('d-lost');
  check(!(await histOf('sA')).includes('9002'), 'בלי אישור לא נכתב כלום');
  await lost.getByRole('button', { name: /לסמן הכול/ }).click();
  await lost.getByRole('button', { name: /להחזיר את המסומנים/ }).click();
  await lost.getByRole('button', { name: /לאשר החזרה/ }).click();
  check(await until(async () => (await histOf('sA')).includes('9002')), 'אחרי אישור החיוב בכרטיס ובענן');

  console.log('— ה. סגירה ופתיחה מחדש');
  await page.reload();
  check(await synced(), 'מסונכרן');
  await openCard(A.name);
  await page.locator('.card', { hasText: '— מתי וכמה' }).last().scrollIntoViewIfNeeded();
  await shot('e-card');
  const all = await history();
  check(['180', '65', '75', '90'].every((x) => all.includes(x)), 'ארבע התרומות בכרטיס');
  const ids = await histOf('sA');
  check(ids.length === 4 && new Set(ids).size === 4, 'אף חיוב לא נרשם פעמיים');

  console.log('— ו. חיוב שנרשם כתשלום חוג, לא כתרומה');
  await commit([charge('9010', 100, { name: 'משפחת בדיקה', phone: '050-0000009' })]);
  await page.waitForTimeout(1500);
  await gotoDonors();
  await page.getByRole('button', { name: /תשלומים נכנסים/ }).first().click();
  await page.getByRole('button', { name: /מזג לכרטיס/ }).first().click();
  await page.getByRole('button', { name: /תשלום.*משפחה/ }).first().click();
  await page.getByRole('button', { name: /רשום תשלום/ }).first().click();
  await page.getByRole('button', { name: /לאשר רישום/ }).first().click();
  check(await until(async () => (await status('9010')) === 'handled'), 'החיוב ירד מהרשימה');
  check(await until(async () => ((await read(`orgs/${ORG}/enrollments/e1`))?.payments ?? []).length === 1), 'ונרשם תשלום אחד בלבד בחוג');
  await shot('f-course');
  check(errs.length === 0, 'אפס שגיאות: ' + errs.join(' | ').slice(0, 300));
} catch (e) {
  if (String(e).includes('Error: stop')) { /* ONLY_A */ } else { bad++; console.log('❌ ' + String(e).slice(0, 600)); await shot('error'); }
}
await b.close();
console.log(bad ? `\n❌ ${bad} כשלים` : '\n✅ הכול עבר');
process.exit(bad ? 1 : 0);
