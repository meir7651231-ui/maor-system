// גבי עיצוב 8.12 (הכרעת ראש צוות; גבי חיבורים 03d3a268 בצד השרת): שמות ספקי ה-SMS (019 / InforU) לא מוצגים לבעל העסק —
// רק «ספק ה-SMS». הגנת-מקור: אף מחרוזת תצוגה ב-web/src וב-app/ui.html לא נוקבת בהם. מותר רק בקבצי טיפוסים/נתונים/ניקוי
// (לא מוצגים) ובהערות. הבדיקה הדפדפנית המשלימה: e2e/mobile-390.mjs (טקסט כל המסכים).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

const NAMES = /\b019\b|inforu/i;
const SRC = new URL('../src/', import.meta.url).pathname;
// טיפוס SmsProvider · קריאת h.sms_provider מהשרת · נתוני דמו פנימיים · טבלת הניקוי עצמה
const ALLOW = new Set(['lib/domain.ts', 'store.tsx', 'data/demo.ts', 'lib/smsOutage.ts']);
const files = (d: string): string[] => readdirSync(d).flatMap(n => { const p = join(d, n); return statSync(p).isDirectory() ? files(p) : /\.tsx?$/.test(n) ? [p] : []; });
const code = (s: string) => s.replace(/\/\*[\s\S]*?\*\//g, '').split('\n').map(l => l.replace(/(^|\s)\/\/.*$/, '')).join('\n');

test('web/src: אין 019 / InforU במחרוזות שמוצגות', () => {
  const bad = files(SRC).filter(f => !ALLOW.has(f.slice(SRC.length))).filter(f => NAMES.test(code(readFileSync(f, 'utf8'))));
  assert.deepEqual(bad.map(f => f.slice(SRC.length)), []);
});

test('app/ui.html: אין 019 / InforU (חוץ מטבלת הניקוי המוזרקת NOTICES)', () => {
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8').replace(/\/\*NOTICES:BEGIN\*\/[\s\S]*?\/\*NOTICES:END\*\//, '');
  const hits = code(ui).split('\n').filter(l => NAMES.test(l));
  assert.deepEqual(hits, []);
  assert.doesNotMatch(ui, /sms\.provider/, '/ui מציג את sms.provider מהשרת');
});

test('הבדיקה עצמה תופסת', () => {
  assert.match(code('const x = "ספק 019";'), NAMES);
  assert.match(code('<b>InforU</b>'), NAMES);
  assert.doesNotMatch(code('// 019 בהערה'), NAMES);
  assert.doesNotMatch('050-0000019', NAMES);   // טלפון דמו — לא שם ספק
});
