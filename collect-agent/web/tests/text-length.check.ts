// גבי עיצוב 15.12 (הכרעת Grok, המשך 785): אורך טקסט בממשק = code points, כמו השרת (Python len / pydantic).
// היה: «👍👍👍» = 6 בדפדפן ⇒ «סגירת הבקשה» נפתחה ⇒ 3 בשרת ⇒ 422. הבדיקה המשלימה בדפדפן: e2e/emoji-length.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { cpClamp, cpLen } from '../src/lib/textLength.ts';
import { dsrCanClose } from '../src/lib/dsr.ts';
import { holdCanRelease } from '../src/lib/restoreHold.ts';
import { validate } from '../src/lib/settings.ts';

const E3 = '👍👍👍', E5 = '👍👍👍👍👍', SKIN = '👍🏽';   // 👍🏽 = 2 code points, כמו len() בפייתון
test('cpLen / cpClamp: code points, לא UTF-16; חיתוך לא שובר זוג surrogate', () => {
  assert.equal(cpLen(E3), 3); assert.equal(E3.length, 6);
  assert.equal(cpLen(SKIN), 2); assert.equal(cpLen('שלום'), 4); assert.equal(cpLen(''), 0);
  assert.equal(cpClamp(E5, 3), E3);
  assert.equal(cpClamp('ab😀cd', 3), 'ab😀');
  assert.equal(cpClamp('😀'.repeat(500) + 'x', 500), '😀'.repeat(500));
  assert.equal(cpClamp('קצר', 500), 'קצר');
});

test('סף 5 תווים (בקשת פרטיות, תיעוד אחרי שחזור) — כמו השרת', () => {
  for (const ok of [dsrCanClose, holdCanRelease]) {
    assert.equal(ok(E3), false, '3 אימוג׳י = 3 תווים בשרת');
    assert.equal(ok('👍👍👍👍'), false);
    assert.equal(ok(E5), true);
    assert.equal(ok('  abcd  '), false);
    assert.equal(ok('abcde'), true);
  }
});

test('שם העסק 2–40 ושם בעל העסק ≥2 — כמו SettingsIn', () => {
  const base = { business_name: 'סטודיו', owner_name: '', vat_id: '', reply_email: '', sender: 'Gabi', pay_url: '' } as never;
  const v = (patch: Record<string, string>) => validate({ ...(base as object), ...patch } as never);
  assert.ok(v({ business_name: '😀' }).business_name, 'אימוג׳י אחד = תו אחד בשרת');
  assert.equal(v({ business_name: '😀😀' }).business_name, undefined);
  assert.equal(v({ business_name: 'סטודיו ' + '😀'.repeat(33) }).business_name, undefined, '40 תווים בשרת (73 ב-UTF-16)');
  assert.ok(v({ business_name: 'סטודיו ' + '😀'.repeat(34) }).business_name, '41 תווים');
  assert.ok(v({ owner_name: '😀' }).owner_name);
  assert.equal(v({ owner_name: '😀😀' }).owner_name, undefined);
});

const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
test('/ui: cpLen/cpClamp זהים ל-textLength.ts, וכל בדיקת סף/maxlength עוברת דרכם', () => {
  const src = ui.match(/const cpLen=.*?;\n/)![0];
  const f = new Function(`${src}return {cpLen,cpClamp}`)() as { cpLen: (s: string) => number; cpClamp: (s: string, m: number) => string };
  for (const s of ['', E3, E5, SKIN, 'שלום', 'ab😀cd', '😀'.repeat(501)]) {
    assert.equal(f.cpLen(s), cpLen(s), s);
    for (const m of [0, 3, 500]) assert.equal(f.cpClamp(s, m), cpClamp(s, m));
  }
  assert.doesNotMatch(ui, /\.trim\(\)\.length\s*<\s*(?:DSR|RH)_MIN|note\.length\s*<\s*(?:DSR|RH)_MIN/);
  assert.doesNotMatch(ui, /maxlength="500"/);
  assert.equal((ui.match(/cpLen\(.*?\)<(?:DSR|RH)_MIN/g) ?? []).length, 4);
});

const SRC = new URL('../src/', import.meta.url).pathname;
const files = (d: string): string[] => readdirSync(d).flatMap(n => { const p = join(d, n); return statSync(p).isDirectory() ? files(p) : /\.tsx?$/.test(n) ? [p] : []; });
test('הגנת-מקור /app/: אין maxLength={500} ואין השוואת .length של טקסט מוקלד לסף של השרת', () => {
  const hits = files(SRC).flatMap(f => readFileSync(f, 'utf8').split('\n').map((l, n) => [`${f.slice(SRC.length)}:${n + 1}`, l] as const))
    // Login.tsx: קוד הגישה (OWNER_API_TOKEN) — ASCII בלבד, שם יחידות UTF-16 = תווים
    .filter(([w]) => !w.startsWith('pages/Login.tsx:'))
    .filter(([, l]) => /maxLength=\{500\}|trim\(\)\.length\s*[<>]=?\s*(?:\d|[A-Z_]+_MIN)|name\.length\s*[<>]/.test(l)).map(([w]) => w);
  assert.deepEqual(hits, []);
});
