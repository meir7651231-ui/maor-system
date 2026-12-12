// גבי עיצוב 8.12 → 9.12 (Grok, דיווח גבי חיבורים): שמות ספקי ה-SMS (019 / InforU) לא מופיעים בקוד הממשק שבעל העסק
// מקבל — לא בטקסט, לא בהערות ולא בטבלאות. app/ui.html נסרק **כולו** (כולל טבלת NOTICES המוזרקת והערות), וכך גם כל
// web/src חוץ משלושה קבצי טיפוס/נתונים שמחזיקים את המזהה הטכני של השרת ('019' | 'inforu') ולא מוצגים.
// הניקוי של כרטיסים ישנים מהמאגר — בשרת (app/channels.py owner_safe_card, בקריאת /owner/inbox).
// הבדיקה הדפדפנית המשלימה: e2e/mobile-390.mjs (טקסט כל המסכים).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

const NAMES = /\b019\b|inforu|אינפורו/i;   // 12.12: גם הכתיב העברי, כמו 03d3a268 (tests/test_owner_no_sms_provider_names.py)
const SRC = new URL('../src/', import.meta.url).pathname;
// טיפוס SmsProvider · קריאת h.sms_provider מהשרת · נתוני דמו פנימיים — מזהה טכני, לא מוצג (store לא מעביר אותו למסך)
const ALLOW = new Set(['lib/domain.ts', 'store.tsx', 'data/demo.ts']);
const files = (d: string): string[] => readdirSync(d).flatMap(n => { const p = join(d, n); return statSync(p).isDirectory() ? files(p) : /\.tsx?$/.test(n) ? [p] : []; });

test('web/src: אין 019 / InforU — גם לא בהערות (חוץ מקבצי הטיפוס/הנתונים)', () => {
  const hits = files(SRC).filter(f => !ALLOW.has(f.slice(SRC.length)))
    .flatMap(f => readFileSync(f, 'utf8').split('\n').map((l, n) => [`${f.slice(SRC.length)}:${n + 1}`, l] as const))
    .filter(([, l]) => NAMES.test(l)).map(([w]) => w);
  assert.deepEqual(hits, []);
});

test('MessagePreview.tsx (דיווח גבי חיבורים): אפס שמות ספקים בקובץ כולו', () => {
  assert.doesNotMatch(readFileSync(join(SRC, 'components/MessagePreview.tsx'), 'utf8'), NAMES);
});

test('קבצי הטיפוס/הנתונים המותרים לא מציגים את השם: smsProvider לא נקרא מחוץ להם', () => {
  const users = files(SRC).filter(f => !ALLOW.has(f.slice(SRC.length)) && /smsProvider/.test(readFileSync(f, 'utf8')));
  assert.deepEqual(users.map(f => f.slice(SRC.length)), []);
});

test('app/ui.html: אפס 019 / InforU בקובץ כולו — כולל טבלת NOTICES המוזרקת והערות', () => {
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  const hits = ui.split('\n').map((l, n) => [n + 1, l] as const).filter(([, l]) => NAMES.test(l)).map(([n]) => n);
  assert.deepEqual(hits, []);
  assert.doesNotMatch(ui, /smsRewrites/, 'טבלת שמות חזרה ל-/ui');
  assert.doesNotMatch(ui, /sms\.provider/, '/ui מציג את sms.provider מהשרת');
});

test('הבדיקה עצמה תופסת', () => {
  assert.match('const x = "ספק 019";', NAMES);
  assert.match('<b>InforU</b>', NAMES);
  assert.match('דרך אינפורו', NAMES);
  assert.match('// 019 בהערה', NAMES);              // מאז 9.12 גם הערה נתפסת
  assert.match('["(?:InforU|\\b019\\b)","ספק ה-SMS"]', NAMES);   // טבלת ניקוי מוזרקת נתפסת
  assert.doesNotMatch('050-0000019', NAMES);   // טלפון דמו — לא שם ספק
});
