/**
 * סמוק 📞 חיוג מהדפדפן, מקצה לקצה, **מול מרכזייה מדומה** (SIP על WebSocket + קול אמיתי ב-WebRTC),
 * ענן-בדיקה (אמולטור Firestore+Auth, ה-Rules של הריפו) וליבת-השרת האמיתית (functions/yemotCore.js).
 * המרכזייה כתובה לפי מה שהמדריך של הלקוח אומר על ימות (realm עם ‎.wss‎, אתגר-סיסמה, צליל-תפוס) —
 * היא לא מוכיחה שימות עצמה מתנהגת כך. נתונים מומצאים בלבד. דורש build קודם.
 *  הרצה: npx firebase emulators:exec --only firestore,auth --project demo-maor 'node e2e/yemot-dialer-smoke.mjs'
 */
import { chromium } from 'playwright-core';
import { createServer as http, request } from 'http';
import { createServer as https } from 'https';
import { connect } from 'net';
import { execFileSync } from 'child_process';
import { createHash, randomBytes } from 'crypto';
import { readFileSync, existsSync, statSync, mkdtempSync } from 'fs';
import { tmpdir } from 'os';
import { join, extname, dirname } from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';

const HERE = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const { WebSocketServer } = require('ws');
const { createDialer, DialerError } = require('../functions/yemotCore.js');
const DIST = process.env.DIST_DIR ?? join(HERE, '..', 'dist');
const CHROME = process.env.CHROME_PATH ?? '/opt/pw-browsers/chromium-1194/chrome-linux/chrome';
const SHOTS = process.env.SHOTS_DIR;
const PROJECT = 'demo-maor', ORG = 'testorg', BOSS = 'manager@example.com', DANA = 'dana@example.com', PASS = 'secret-123';
const PORT = 8291, TLS = 8292, TUNNEL = 8293;
const KEY = 'ORG-KEY-SHOULD-NEVER-LEAVE', SIP_PASS = 'sip-pass-should-never-leave';
let bad = 0;
const check = (ok, what) => { console.log((ok ? '✅ ' : '❌ ') + what); if (!ok) bad++; };
const md5 = (s) => createHash('md5').update(s).digest('hex');
const rnd = () => randomBytes(6).toString('hex');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ── זריעה וקריאה דרך REST של האמולטור ──
const BASE = `http://127.0.0.1:8080/v1/projects/${PROJECT}/databases/(default)/documents`;
const val = (v) => v === null || v === undefined ? { nullValue: null } : typeof v === 'string' ? { stringValue: v } : typeof v === 'boolean' ? { booleanValue: v }
  : typeof v === 'number' ? (Number.isInteger(v) ? { integerValue: String(v) } : { doubleValue: v })
    : Array.isArray(v) ? { arrayValue: { values: v.map(val) } } : { mapValue: { fields: Object.fromEntries(Object.entries(v).map(([k, x]) => [k, val(x)])) } };
const plain = (v) => 'arrayValue' in v ? (v.arrayValue.values ?? []).map(plain) : 'mapValue' in v ? obj(v.mapValue.fields) : 'integerValue' in v ? +v.integerValue : Object.values(v)[0];
const obj = (f = {}) => Object.fromEntries(Object.entries(f).map(([k, v]) => [k, plain(v)]));
const own = { Authorization: 'Bearer owner', 'Content-Type': 'application/json' };
const commit = async (docs) => {
  const r = await fetch(BASE + ':commit', { method: 'POST', headers: own, body: JSON.stringify({ writes: docs.map(([p, d]) => ({ update: { name: `projects/${PROJECT}/databases/(default)/documents/${p}`, fields: val(d).mapValue.fields } })) }) });
  if (!r.ok) throw new Error(await r.text());
};
const read = async (p) => { const r = await fetch(BASE + '/' + p, { headers: own }); return r.ok ? obj((await r.json()).fields) : null; };

// ── השרת: הליבה האמיתית, מול כספת-האמולטור ו-API מדומה של ימות ──
const issued = [];
let yemotCalls = 0;
const credentials = createDialer({
  verifyIdToken: async (t) => JSON.parse(Buffer.from(t.split('.')[1], 'base64url').toString()), // אסימון-אמולטור (לא חתום)
  readOrg: (s) => read('platformOrgs/' + s),
  readSecrets: (s) => read('orgSecrets/' + s),
  emailVerified: async (m) => m === BOSS,
  fetchImpl: async (_url, init) => {
    yemotCalls++;
    const ok = init.body.get('token') === KEY;
    return { json: async () => (ok ? { responseStatus: 'OK', accounts: ['1', '2'].map((e) => ({ id: 'acc' + e, customerExtension: e, transport: 'wss', password: SIP_PASS + e, callerid: '0720000000' })) } : { responseStatus: 'ERROR' }) };
  },
});
function dialerFn(req, res) {
  const cors = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'Authorization, Content-Type' };
  if (req.method === 'OPTIONS') { res.writeHead(204, cors); return res.end(); }
  let raw = '';
  req.on('data', (d) => { raw += d; });
  req.on('end', async () => {
    let status = 200, out;
    try {
      const b = JSON.parse(raw);
      out = { ok: true, ...(await credentials({ org: b.org, idToken: (req.headers.authorization ?? '').slice(7), fresh: b.fresh })) };
    } catch (e) {
      status = e instanceof DialerError ? e.status : 500;
      out = { ok: false, code: e.code ?? 'server', error: e.message };
    }
    issued.push(out);
    res.writeHead(status, { ...cors, 'Content-Type': 'application/json' });
    res.end(JSON.stringify(out));
  });
}

// ── המרכזייה המדומה ──
const REALM = 'sip.yemot.co.il.wss';
const trail = []; // לאבחון בכשל
const pbx = { ws: null, contact: '', registers: 0, badAuth: 0, answer: null, offer: null, calls: [], pending: new Map() };
const parse = (text) => {
  const [head, body = ''] = text.split(/\r\n\r\n/);
  const [first, ...lines] = head.split('\r\n');
  const h = {};
  for (const l of lines) { const i = l.indexOf(':'); const k = l.slice(0, i).trim().toLowerCase(); (h[k] ??= []).push(l.slice(i + 1).trim()); }
  return { first, h, body, method: first.split(' ')[0], text };
};
const authOk = (m) => {
  const a = (m.h.authorization ?? m.h['proxy-authorization'] ?? [''])[0];
  const f = Object.fromEntries([...a.matchAll(/(\w+)="?([^",]+)"?/g)].map((x) => [x[1], x[2]]));
  if (!f.response) return null;
  const ext = f.username?.slice(3);
  const ha1 = md5(`${f.username}:sip.yemot.co.il:${SIP_PASS}${ext}`); // לפי המדריך: החתימה בלי ‎.wss‎
  const ha2 = md5(`${m.method}:${f.uri}`);
  const ok = f.realm === REALM && f.response === (f.qop ? md5([ha1, f.nonce, f.nc, f.cnonce, f.qop, ha2].join(':')) : md5(`${ha1}:${f.nonce}:${ha2}`));
  if (!ok) pbx.badAuth++;
  return ok;
};
const respond = (ws, m, code, reason, extra = [], body = '', tag = '') => ws.send([
  `SIP/2.0 ${code} ${reason}`, ...m.h.via.map((v) => 'Via: ' + v), 'From: ' + m.h.from[0], 'To: ' + m.h.to[0] + (tag && !/tag=/.test(m.h.to[0]) ? ';tag=' + tag : ''),
  'Call-ID: ' + m.h['call-id'][0], 'CSeq: ' + m.h.cseq[0], ...extra, ...(body ? ['Content-Type: application/sdp'] : []), 'Content-Length: ' + Buffer.byteLength(body), '', body].join('\r\n'));
const challenge = (ws, m, tag) => respond(ws, m, 401, 'Unauthorized', [`WWW-Authenticate: Digest realm="${REALM}", nonce="${rnd()}", algorithm=MD5, qop="auth"`], '', tag);

async function onSip(ws, m) {
  const id = m.h['call-id']?.[0];
  if (m.first.startsWith('SIP/2.0')) { pbx.pending.get(id)?.(m); return; }
  if (m.method === 'REGISTER') {
    const ok = authOk(m);
    if (!ok) return challenge(ws, m, rnd());
    const off = /expires=0/.test(m.h.contact?.[0] ?? '') || m.h.expires?.[0] === '0';
    pbx.contact = off ? '' : m.h.contact[0].match(/<([^>]+)>/)[1];
    pbx.ws = ws;
    if (!off) pbx.registers++;
    return respond(ws, m, 200, 'OK', off ? [] : [`Contact: <${pbx.contact}>;expires=300`], '', rnd());
  }
  if (m.method === 'INVITE') {
    const ok = authOk(m);
    if (!ok) return challenge(ws, m, rnd());
    const number = m.first.match(/sip:(\d+)@/)[1];
    const call = { id, number, tag: rnd(), m, ws, ended: '' };
    pbx.calls.push(call);
    respond(ws, m, 100, 'Trying');
    if (number === '0500000002') { respond(ws, m, 486, 'Busy Here', [], '', call.tag); call.ended = 'busy'; return; }
    respond(ws, m, 180, 'Ringing', [], '', call.tag);
    await sleep(700);
    if (call.ended) return;
    const sdp = await pbx.answer(m.body, number === '0500000003' ? 'busy' : 'voice');
    if (!call.ended) respond(ws, m, 200, 'OK', ['Contact: <sip:pbx@sip.yemot.co.il;transport=ws>'], sdp, call.tag);
    return;
  }
  const call = pbx.calls.find((c) => c.id === id);
  if (m.method === 'BYE') { if (call) call.ended = 'bye'; return respond(ws, m, 200, 'OK'); }
  if (m.method === 'CANCEL') { respond(ws, m, 200, 'OK'); if (call) { call.ended = 'cancel'; respond(ws, call.m, 487, 'Request Terminated', [], '', call.tag); } }
}
/** שיחה נכנסת אל העובד/ת; מחזיר את הקוד הסופי, ומאשר (ACK). */
async function ringIn(from, offer) {
  const id = rnd(), tag = rnd(), sdp = offer ?? (await pbx.offer());
  const head = (method, seq, to, branch) => [`${method} ${pbx.contact} SIP/2.0`, `Via: SIP/2.0/WSS sip.yemot.co.il;branch=z9hG4bK${branch}`, 'Max-Forwards: 70', `From: <sip:${from}@sip.yemot.co.il>;tag=${tag}`, 'To: ' + to, 'Call-ID: ' + id, `CSeq: ${seq} ${method}`, 'Contact: <sip:pbx@sip.yemot.co.il;transport=ws>'];
  const to = `<sip:acc1@sip.yemot.co.il>`, br = rnd();
  const call = { id, number: from, ended: '', code: 0, incoming: true, sdp };
  pbx.calls.push(call);
  pbx.pending.set(id, async (m) => {
    const code = +m.first.split(' ')[1];
    if (code < 200 || !/INVITE/.test(m.h.cseq[0])) return;
    call.code = code;
    pbx.ws.send([...head('ACK', 1, m.h.to[0], code < 300 ? rnd() : br), 'Content-Length: 0', '', ''].join('\r\n'));
    if (code === 200) await pbx.accept(m.body);
    call.hang = () => { call.ended = 'far'; pbx.ws.send([...head('BYE', 2, m.h.to[0], rnd()), 'Content-Length: 0', '', ''].join('\r\n')); };
  });
  pbx.ws.send([...head('INVITE', 1, to, br), 'Content-Type: application/sdp', 'Content-Length: ' + Buffer.byteLength(sdp), '', sdp].join('\r\n'));
  return call;
}

// ── אתר סטטי + ניתוב כל הכתובות החיצוניות לכאן (שום בקשה לא יוצאת מהמחשב) ──
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png' };
const rootCfg = JSON.stringify({ slug: 'default', orgName: 'בדיקה', theme: 'or-rishon', modules: {}, features: {}, firebase: { apiKey: 'x', authDomain: 'x', projectId: PROJECT, appId: '1:1:web:1' } });
http((req, res) => {
  const path = decodeURIComponent(req.url.split('?')[0]);
  if (path === '/config.json') { res.setHeader('Content-Type', MIME['.json']); return res.end(rootCfg); }
  if (path === '/peer') { res.setHeader('Content-Type', 'text/html'); return res.end('<title>peer</title>'); }
  if (path.startsWith('/c/')) { res.statusCode = 404; return res.end(); }
  let p = join(DIST, path);
  if (!existsSync(p) || !statSync(p).isFile()) p = join(DIST, 'index.html');
  res.setHeader('Content-Type', MIME[extname(p)] ?? 'application/octet-stream');
  res.end(readFileSync(p));
}).listen(PORT);
const dir = mkdtempSync(join(tmpdir(), 'tls-'));
execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=local', '-keyout', join(dir, 'k'), '-out', join(dir, 'c')], { stdio: 'ignore' });
const wss = new WebSocketServer({ noServer: true });
https({ key: readFileSync(join(dir, 'k')), cert: readFileSync(join(dir, 'c')) }, (req, res) => {
  const host = req.headers.host.split(':')[0];
  if (host.endsWith('cloudfunctions.net')) return req.url.startsWith('/yemotDialer') && host === `us-central1-${PROJECT}.cloudfunctions.net` ? dialerFn(req, res) : (res.writeHead(404), res.end());
  const fs = host.startsWith('firestore');
  const up = request({ host: '127.0.0.1', port: fs ? 8080 : 9099, method: req.method, path: fs ? req.url : '/' + host + req.url, headers: { ...req.headers, host: '127.0.0.1' } }, (r) => { res.writeHead(r.statusCode, r.headers); r.pipe(res); r.on('error', () => res.destroy()); });
  up.on('error', () => res.destroy());
  res.on('close', () => up.destroy());
  req.pipe(up);
}).on('upgrade', (req, sock, head) => {
  if (req.headers.host.split(':')[0] !== 'sip.yemot.co.il' || req.url !== '/ws') return sock.destroy();
  wss.handleUpgrade(req, sock, head, (ws) => ws.on('message', (d) => {
    const text = String(d);
    if (!text.trim()) return; // ‏keep-alive
    trail.push(text.split('\r\n')[0]);
    onSip(ws, parse(text)).catch((e) => { bad++; console.log('❌ מרכזייה: ' + e); });
  }));
}).listen(TLS);
http().on('connect', (_req, sock) => {
  const to = connect(TLS, '127.0.0.1', () => { sock.write('HTTP/1.1 200 OK\r\n\r\n'); to.pipe(sock); sock.pipe(to); });
  to.on('error', () => sock.destroy());
  sock.on('error', () => to.destroy());
}).listen(TUNNEL);

await fetch(`http://127.0.0.1:8080/emulator/v1/projects/${PROJECT}/databases/(default)/documents`, { method: 'DELETE' });
await fetch(`http://127.0.0.1:9099/emulator/v1/projects/${PROJECT}/accounts`, { method: 'DELETE', headers: own });
const sup = (id, name, phone) => [`orgs/${ORG}/supporters/${id}`, { id, skey: '_shared_', name, phone, email: '', address: '', city: '', idNum: '', cat: '', forWho: '', notes: '', donations: [], count: 0, ils: 0, usd: 0, first: '', last: '', nextDate: '' }];
const OFF = 'offorg', OFFBOSS = 'other@example.com';
const config = { slug: ORG, orgName: 'בדיקה', theme: 'or-rishon', modules: {}, features: {}, telephony: { enabled: true }, integrations: { phone: { enabled: true } } };
await commit([
  [`platformOrgs/${ORG}`, { orgName: 'בדיקה', provisioned: true, manager: BOSS, members: [BOSS, DANA], memberConfigs: { [DANA]: { displayName: 'דנה' } }, config }],
  // ארגון אחר, בלי החייגן — שום דבר לא אמור להיטען אצלו
  [`platformOrgs/${OFF}`, { orgName: 'אחר', provisioned: true, manager: OFFBOSS, members: [OFFBOSS], config: { slug: OFF, orgName: 'אחר', theme: 'or-rishon', modules: {}, features: {}, telephony: { enabled: true } } }],
  [`orgs/${OFF}/meta/org`, { v: 6, seq: 1, receiptSeq: 0, donationSeq: 0, orgName: 'אחר' }],
  [`orgs/${OFF}/supporters/sA`, sup('sA', 'תורם אלף', '050-0000001')[1]],
  [`orgSecrets/${ORG}`, { yemotToken: KEY }],
  [`orgs/${ORG}/meta/org`, { v: 6, seq: 1, receiptSeq: 0, donationSeq: 0, orgName: 'בדיקה' }],
  sup('sA', 'תורם אלף', '050-0000001'), sup('sB', 'תורמת תפוסה', '050-0000002'), sup('sC', 'תורם צליל', '050-0000003'), sup('sD', 'תורם חול', '+1 718 555 0100'),
]);
for (const email of [BOSS, DANA, OFFBOSS]) await fetch(`http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/projects/${PROJECT}/accounts`, { method: 'POST', headers: own, body: JSON.stringify({ email, password: PASS, emailVerified: true }) });

const b = await chromium.launch({
  executablePath: CHROME, ignoreDefaultArgs: ['--mute-audio'],
  args: ['--no-sandbox', '--ignore-certificate-errors', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--disable-features=WebRtcHideLocalIpsWithMdns', '--autoplay-policy=no-user-gesture-required', '--mute-audio'],
  proxy: { server: `http://127.0.0.1:${TUNNEL}`, bypass: 'localhost' },
});
const open = async () => {
  const c = await b.newContext({ viewport: { width: 1280, height: 900 }, locale: 'he-IL', timezoneId: 'Asia/Jerusalem', ignoreHTTPSErrors: true, serviceWorkers: 'block', permissions: ['microphone'] });
  await c.addInitScript(() => { try { localStorage.debug = 'JsSIP:RTCSession,JsSIP:WARN*,JsSIP:ERROR*'; } catch { /* about:blank */ } }); // יומן-אבחון, מודפס רק בכשל
  const p = await c.newPage();
  p.setDefaultTimeout(10_000);
  p.on('pageerror', (e) => errs.push(String(e)));
  p.on('console', (m) => { logs.push(m.text()); if (process.env.DEBUG) console.log('  ·', m.text().slice(0, 200)); });
  await p.addLocatorHandler(p.getByRole('button', { name: /פתיחת יום/ }), (x) => x.click());
  return p;
};
const errs = [], logs = [];

// ── "הצד השני": דף שמפיק קול אמיתי (צליל-דיבור רציף או צליל-תפוס) ומודד מה הגיע אליו ──
const peer = await (await b.newContext({ permissions: ['microphone'] })).newPage();
await peer.goto(`http://localhost:${PORT}/peer`);
await peer.evaluate(() => {
  const gathered = (pc) => new Promise((r) => { if (pc.iceGatheringState === 'complete') r(); pc.onicegatheringstatechange = () => pc.iceGatheringState === 'complete' && r(); setTimeout(r, 2000); });
  const make = (kind) => {
    window.pc?.close();
    const pc = (window.pc = new RTCPeerConnection());
    const ctx = (window.ctx ??= new AudioContext()), o = ctx.createOscillator(), g = ctx.createGain(), out = ctx.createMediaStreamDestination();
    o.frequency.value = kind === 'busy' ? 400 : 900;
    if (kind === 'busy') for (let i = 0; i < 60; i++) { g.gain.setValueAtTime(0.4, ctx.currentTime + i); g.gain.setValueAtTime(0, ctx.currentTime + i + 0.5); } else g.gain.value = 0.4;
    o.connect(g).connect(out);
    o.start();
    pc.addTrack(out.stream.getAudioTracks()[0], out.stream);
    return pc;
  };
  window.answer = async (sdp, kind) => { const pc = make(kind); await pc.setRemoteDescription({ type: 'offer', sdp }); await pc.setLocalDescription(await pc.createAnswer()); await gathered(pc); return pc.localDescription.sdp; };
  window.offer = async () => { const pc = make('voice'); await pc.setLocalDescription(await pc.createOffer()); await gathered(pc); return pc.localDescription.sdp; };
  window.accept = (sdp) => window.pc.setRemoteDescription({ type: 'answer', sdp });
  window.packets = async () => { let n = 0; (await window.pc.getStats()).forEach((r) => { if (r.type === 'inbound-rtp') n += r.packetsReceived; }); return n; };
});
pbx.answer = (sdp, kind) => peer.evaluate(([s, k]) => window.answer(s, k), [sdp, kind]);
pbx.offer = () => peer.evaluate(() => window.offer());
pbx.accept = (sdp) => peer.evaluate((s) => window.accept(s), sdp);

const page = await open(), mainPage = page;
let shotN = 0;
const shot = async (n) => { if (process.env.SHOTS_LOG) console.log('SHOT ' + n + ' ' + (await page.screenshot({ type: 'jpeg', quality: 45, scale: 'css' })).toString('base64')); return SHOTS ? page.screenshot({ path: join(SHOTS, String(++shotN).padStart(2, '0') + '-' + n + '.png') }) : null; };
const until = async (fn, ms = 15_000) => { const t = Date.now(); for (;;) { if (await fn()) return true; if (Date.now() - t > ms) return false; await sleep(150); } };
const login = async (p, mail, org = ORG) => {
  await p.goto(`http://localhost:${PORT}/?org=${org}`);
  await p.getByText('כניסה', { exact: true }).first().click();
  await p.locator('input[type=email]').first().fill(mail);
  await p.locator('input[type=password]').first().fill(PASS);
  await p.locator('input[type=password]').first().press('Enter');
  return until(async () => (await p.locator('[title*="מסונכרן עם הענן"]').count()) > 0);
};
const openCard = async (name, page = mainPage) => {
  const box = page.getByPlaceholder(/חיפוש לפי שם/).first();
  await page.locator('nav.side-nav button', { hasText: 'תורמים' }).first().click();
  if (!(await box.waitFor({ timeout: 2500 }).then(() => true, () => false))) { await page.getByRole('button', { name: /כל התומכים/ }).first().click(); await box.waitFor(); }
  await box.fill(name);
  await sleep(400);
  await page.getByText(name, { exact: true }).first().click();
  await page.getByText(/— מתי וכמה/).first().waitFor();
};
const bar = page.locator('.phone-bar');
const barSays = (t, ms) => until(async () => (await bar.count()) > 0 && (await bar.innerText()).includes(t), ms);
const btn = (name) => bar.getByRole('button', { name, exact: true }).click();
// מחזיר האם הלחיצה נתפסה (true) או שהקישור נשאר tel: רגיל (false)
const dial = async (p = mainPage) => {
  await p.evaluate(() => { window.tel = null; window.addEventListener('click', (e) => { if (e.target.closest?.('a[href^="tel:"]')) setTimeout(() => { window.tel = e.defaultPrevented; }); }, { capture: true, once: true }); });
  await p.locator('a[href^="tel:"]').first().click();
  return p.evaluate(() => new Promise((r) => setTimeout(() => r(window.tel), 60)));
};

try {
  console.log('— א. לפני שנקבעה שלוחה: הכול כמו היום');
  check(await login(page, BOSS), 'כניסת המנהלת וסנכרון');
  check(await until(() => issued.some((x) => x.code === 'no-ext')), 'השרת ענה: אין שלוחה');
  await openCard('תורם אלף');
  const free = await dial();
  await sleep(800);
  check(free === false && (await bar.count()) === 0 && pbx.registers === 0 && yemotCalls === 0, 'אין סרגל, אין הודעה ואין חיבור — הקישור נשאר tel: רגיל');

  console.log('— ב. המנהלת קובעת שלוחות');
  await page.goto('about:blank');
  await page.goto(`http://localhost:${PORT}/?org=${ORG}#manage`);
  await page.getByText('שלוחות לחיוג מהדפדפן').click();
  const ext = (who) => page.getByLabel('שלוחה ל-' + who);
  await ext(BOSS).fill('1'); await ext(BOSS).press('Enter');
  check(await until(async () => (await read('platformOrgs/' + ORG)).memberConfigs?.[BOSS]?.sipExt === '1'), 'השלוחה נשמרה בענן דרך ה-Rules הקיימים');
  await sleep(600);
  await ext('דנה').fill('1'); await ext('דנה').press('Enter');
  await sleep(800);
  const after = (await read('platformOrgs/' + ORG)).memberConfigs;
  check(!after[DANA].sipExt && after[DANA].displayName === 'דנה', 'שלוחה תפוסה נדחית, והכרטיס של העובדת לא נפגע');
  await shot('manager');

  console.log('— ג. חיבור');
  await page.goto('about:blank');
  await page.goto(`http://localhost:${PORT}/?org=${ORG}`);
  check(await until(() => pbx.registers === 1), 'הדפדפן נרשם במרכזייה עם חתימה בלבד');
  check(pbx.badAuth === 0, 'החתימה התקבלה בפעם הראשונה');
  check(!/should-never-leave/i.test(JSON.stringify(issued)), 'המפתח והסיסמה לא יצאו מהשרת');

  console.log('— ד. שיחה יוצאת');
  await openCard('תורם אלף');
  await dial();
  check(await barSays('מצלצל'), 'לחיצה על 📞 בכרטיס מחייגת מהדפדפן');
  check((await bar.innerText()).includes('0500000001') && (await bar.innerText()).includes('0720000000'), 'מוצגים המספר שחויג והמספר שהצד השני רואה');
  await shot('ringing');
  check(await barSays('בשיחה'), 'השיחה נענתה');
  check(await until(async () => (await peer.evaluate(() => window.packets())) > 30), 'הקול של העובדת מגיע לצד השני');
  await sleep(7000);
  check(!(await bar.innerText()).includes('לא מגיע קול'), 'והקול של הצד השני מגיע לעובדת');
  await btn('השתקה');
  const energy = () => peer.evaluate(async () => { let n = 0; (await window.pc.getStats()).forEach((r) => { if (r.type === 'inbound-rtp') n += r.totalAudioEnergy ?? 0; }); return n; });
  await sleep(1000);
  const e0 = await energy(); await sleep(2500); const quiet = (await energy()) - e0;
  check((await barSays('ביטול השתקה')) && quiet < 1e-4, 'השתקה: שום קול לא יוצא (' + quiet.toExponential(1) + ')');
  await shot('active');
  await page.locator('nav.side-nav button', { hasText: 'תורמים' }).first().click();
  check((await bar.innerText()).includes('בשיחה'), 'מעבר בין מסכים לא מנתק');
  await btn('ניתוק');
  check(await until(() => pbx.calls[0].ended === 'bye'), 'ניתוק מסיים את השיחה גם במרכזייה');
  check(await barSays('השיחה הסתיימה'), 'והסרגל אומר שהסתיימה');

  console.log('— ה. תפוס, צליל-תפוס, ביטול');
  await openCard('תורמת תפוסה');
  await dial();
  check(await barSays('תפוס'), 'מספר תפוס');
  await openCard('תורם צליל');
  await dial();
  check(await barSays('בשיחה'), 'ימות עונה ומשמיעה צליל-תפוס');
  const t0 = Date.now();
  check(await barSays('הצד השני ניתק', 20_000), `הצליל זוהה והשיחה נותקה אחרי ${Math.round((Date.now() - t0) / 1000)} שניות`);
  await openCard('תורם אלף');
  await dial();
  await barSays('מצלצל');
  await btn('ניתוק');
  check(await until(() => pbx.calls.at(-1).ended === 'cancel'), 'ביטול לפני מענה מגיע למרכזייה');

  console.log('— ו. שיחה נכנסת');
  const c1 = await ringIn('0500000001');
  check(await barSays('שיחה נכנסת'), 'הסרגל מצלצל');
  check(await until(async () => (await page.getByRole('dialog').innerText().catch(() => '')).includes('תורם אלף')), 'ונפתח «מי מתקשר?» עם שם התורם');
  await shot('incoming');
  const c2 = await ringIn('0500000009', c1.sdp); // אותה הצעה — שלא יחליף את הצד השני של השיחה הראשונה
  check(await until(() => c2.code === 486), 'שיחה שנייה באותו זמן מקבלת תפוס');
  await btn('מענה');
  check(await barSays('בשיחה') && c1.code === 200, 'מענה');
  check(await until(async () => (await peer.evaluate(() => window.packets())) > 30), 'הקול עובר');
  c1.hang();
  check(await barSays('השיחה הסתיימה'), 'הצד השני ניתק');
  const c3 = await ringIn('0500000003');
  await barSays('שיחה נכנסת');
  await btn('ניתוק');
  check(await until(() => c3.code >= 480), 'דחיית שיחה');

  console.log('— ז. לשונית שנייה, נפילת-רשת, עובדת בלי שלוחה');
  const regs = pbx.registers;
  const tab2 = await page.context().newPage();
  await tab2.goto(`http://localhost:${PORT}/?org=${ORG}`);
  await sleep(4000);
  check(pbx.registers === regs, 'לשונית שנייה לא מתחברת במקביל');
  check((await tab2.locator('[title*="מסונכרן עם הענן"]').count()) > 0, 'והיא מחוברת למערכת כרגיל');
  await tab2.close();
  pbx.ws.terminate();
  check(await until(() => pbx.registers > regs, 20_000), 'אחרי נפילת-רשת החיבור חוזר לבד');
  const calls = yemotCalls, dana = await open();
  check(await login(dana, DANA), 'כניסת עובדת בלי שלוחה');
  await sleep(2500);
  check((await dana.locator('.phone-bar').count()) === 0 && yemotCalls === calls, 'אצלה הכול כמו היום, בלי הודעות');

  console.log('— ז2. ארגון אחר, בלי החייגן');
  const other = await open(), seen = [];
  other.on('request', (r) => seen.push(r.url()));
  const before = issued.length;
  check(await login(other, OFFBOSS, OFF), 'כניסה וסנכרון בארגון האחר');
  await openCard('תורם אלף', other);
  const plainTel = await dial(other);
  await sleep(1500);
  check(plainTel === false && (await other.locator('.phone-bar').count()) === 0 && issued.length === before && !seen.some((u) => /PhoneBar|jssip|yemot/i.test(u)), 'שום קובץ, פנייה או סרגל של החייגן; הקישור נשאר tel:');

  console.log('— ח. מספר בחו"ל (אחרון: הדפדפן פותח לקישור tel: חלון-אישור משלו, שעוצר את הדף)');
  const n = pbx.calls.length;
  await page.keyboard.press('Escape'); // «מי מתקשר?» נשאר פתוח מהשיחה שנדחתה
  await openCard('תורם חול');
  const abroad = await dial();
  await sleep(700);
  check(abroad === false && pbx.calls.length === n, 'מספר בחו"ל לא מחויג דרך ימות');

  check(!logs.some((l) => /should-never-leave/i.test(l) || issued.some((x) => x.ha1 && l.includes(x.ha1))), 'שום פרט-חיבור לא נכתב ליומן הדפדפן');
  check(errs.length === 0, 'אפס שגיאות: ' + errs.join(' | ').slice(0, 300));
} catch (e) { bad++; console.log('❌ ' + String(e).slice(0, 700)); console.log('  sip: ' + trail.slice(-12).join('\n       ')); console.log('  log: ' + logs.slice(-45).map((l) => l.slice(0, 220)).join('\n       ')); await shot('error'); }
await b.close();
console.log(bad ? `\n❌ ${bad} כשלים` : '\n✅ הכול עבר');
process.exit(bad ? 1 : 0);
