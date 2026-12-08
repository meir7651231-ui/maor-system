// מנהל 681: CI נפל פעמיים ברצף (1b27035b, a3851a1e) על live.mjs «הסינון שלח 7 בקשות לשרת» — שבע הכתובות היו
// בדיוק החצי השני של load() (אחרי GET /dashboard): הרענון של מעבר המסך ל-#/invoices?f=paused עוד היה באוויר.
// `page.waitForLoadState('networkidle')` אחרי ניווט hash חוזר מיד (אירוע מחזור-חיים של המסמך שכבר התרחש),
// ולכן «מחכים לשקט ברשת» (הפעלה 189, מבקר 286) לא חיכה לכלום. trackApi (e2e/lib.mjs) סופר בקשות פתוחות באמת.
import test from 'node:test';
import assert from 'node:assert/strict';
import { EventEmitter } from 'node:events';
import { readFileSync } from 'node:fs';
// @ts-expect-error — מודול JS בלי טיפוסים
import { trackApi } from '../e2e/lib.mjs';

const BASE = 'http://127.0.0.1:1';
const req = (path: string, method = 'GET') => ({ url: () => BASE + path, method: () => method });
const sleep = (ms: number) => new Promise(r => setTimeout(r, ms));

test('מנהל 681: quiet() מחכה לבקשה שבאוויר ולבקשות שיוצאות מיד אחריה (dashboard ⇒ 7 בקשות)', async () => {
  const page = new EventEmitter();
  const net = trackApi(page as never, BASE);
  const dash = req('/dashboard');
  page.emit('request', dash);
  let done = false;
  const q = net.quiet(120, 3000).then(() => { done = true; });
  await sleep(200);
  assert.equal(done, false, 'quiet חזר כש-/dashboard עוד פתוח');
  assert.deepEqual(net.inFlight(), ['GET /dashboard']);
  const tail = ['/reminders?status=pending_approval&view=summary', '/outbox?limit=6', '/settings'].map(p => req(p));
  page.emit('requestfinished', dash);
  for (const r of tail) page.emit('request', r);          // כמו ב-load(): מיד אחרי התשובה של /dashboard
  await sleep(200);
  assert.equal(done, false, 'quiet חזר ברווח שבין /dashboard לבקשות שאחריו');
  for (const r of tail) page.emit('requestfinished', r);
  await sleep(60);
  assert.equal(done, false, 'quiet חזר לפני שעבר חלון השקט');
  await q;
  assert.deepEqual(net.inFlight(), []);
});

test('מנהל 681: נכסי /app/ ומקור אחר לא נספרים; תשובה / כישלון / טעינת מסמך סוגרים בקשה', async () => {
  const page = new EventEmitter();
  const net = trackApi(page as never, BASE);
  page.emit('request', req('/app/assets/index.js'));
  page.emit('request', { url: () => 'https://other.example/x', method: () => 'GET' });
  assert.deepEqual(net.inFlight(), []);
  const a = req('/auth/login', 'POST'), b = req('/plans'), c = req('/outbox');
  for (const r of [a, b, c]) page.emit('request', r);
  page.emit('response', { request: () => a });             // 401 בשער: לא תמיד מגיע requestfinished
  page.emit('requestfailed', b);
  assert.deepEqual(net.inFlight(), ['GET /outbox']);
  page.emit('domcontentloaded');                           // reload: מה שהיה פתוח בדף הקודם בוטל
  assert.deepEqual(net.inFlight(), []);
  await net.quiet(30, 1000);
});

test('מנהל 681: רשת שלא נרגעת ⇒ שגיאה עם הכתובות הפתוחות, לא המתנה אינסופית', async () => {
  const page = new EventEmitter();
  const net = trackApi(page as never, BASE);
  page.emit('request', req('/dashboard'));
  await assert.rejects(net.quiet(30, 150), /הרשת לא נרגעה.*GET \/dashboard/);
});

test('מנהל 681 (מגן מקור): live.mjs סופר «0 בקשות» רק אחרי net.quiet(), בלי waitForLoadState(networkidle)', () => {
  const live = readFileSync(new URL('../e2e/live.mjs', import.meta.url), 'utf8');
  assert.ok(!/waitForLoadState\(\s*['"]networkidle['"]\s*\)/.test(live), 'networkidle אחרי ניווט hash חוזר מיד — להשתמש ב-net.quiet()');
  assert.match(live, /const net = trackApi\(p, base\)/);
  // מונה «0 בקשות» = מונה שהבדיקה משווה ל-0 (reqs === 0 / req174 === 0); מקליט גוף ה-PUT בשלב 9 איננו מונה כזה
  const zeroChecks = [...live.matchAll(/ok\((\w+) === 0, `[^`]*בקשות לשרת/g)];
  assert.equal(zeroChecks.length, 2, 'מספר בדיקות «0 בקשות» ב-live.mjs השתנה — לעדכן את המגן');
  for (const m of zeroChecks) {
    const decl = live.lastIndexOf(`let ${m[1]} = 0`, m.index!);
    assert.ok(decl > 0, `לא נמצאה הכרזת המונה ${m[1]}`);
    assert.ok(live.slice(Math.max(0, decl - 300), decl).includes('await net.quiet()'), `המונה ${m[1]} מתחיל לספור בלי net.quiet() לפניו`);
  }
});
