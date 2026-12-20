// גבי עיצוב 20.12 — מחקר H10 (team/research-onboarding-friction.md §4, R1/R2/R3/R7) במסך החיבור בהרשמה.
// באג G1: «בשלב הבא תדביק/י מפתח API» — השלב הבא הוא בחירת ערוצים, והמפתח בכלל לא נקלט מהמסך בבטא.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CSV_ROUTE, KEY_GUIDE, KEY_WHEN, SAFETY_LINE } from '../src/lib/connectCopy.ts';

const su = readFileSync(new URL('../src/pages/Signup.tsx', import.meta.url), 'utf8');
const settings = readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8');

test('R1: בלי «בשלב הבא»; אומר «אחרי ההרשמה, בהגדרות» וכנה שהקליטה עוד לא זמינה (כמו מסך ההגדרות)', () => {
  assert.ok(!su.includes('בשלב הבא תדביק'));
  assert.match(KEY_WHEN, /אחרי ההרשמה, בהגדרות/);
  assert.match(KEY_WHEN, /לקריאה בלבד/);
  assert.match(KEY_WHEN, /לא יוצר ולא משנה מסמכים/);
  // אם מסך ההגדרות יתחיל לקלוט מפתח — לעדכן גם כאן
  assert.ok(settings.includes('עדיין לא זמין'), 'ההגדרות כבר קולטות מפתח? לעדכן את KEY_WHEN');
  assert.match(KEY_WHEN, /עוד לא זמינה/);
});

test('R2: מדריך 3 צעדים — נתיב ב-morning, «מוצג פעם אחת בלבד», מה עושים אם פספסו', () => {
  assert.equal(KEY_GUIDE.length, 3);
  assert.match(KEY_GUIDE[0], /כלים למפתחים ← מפתחות API/);
  assert.match(KEY_GUIDE[1], /מוצג פעם אחת בלבד/);
  assert.match(KEY_GUIDE[1], /מפתח חדש/);
  assert.match(KEY_GUIDE[2], /כשהקליטה תיפתח/);
});

test('R3: מסלול CSV בלי מפתח — «חיובים פתוחים», ייבוא בהגדרות; הערת המסלול של מאיר נשארת כמו שהיא', () => {
  assert.match(CSV_ROUTE, /חיובים פתוחים/);
  assert.match(CSV_ROUTE, /CSV/);
  assert.ok(su.includes('ייתכן שנדרש מסלול Best ומעלה ב-morning; יש לאמת מול הספק'));
});

test('R7: ההגנות שקיימות בקוד — רענון לפני שליחה, CSV 24 שעות, חלון 08–20, שישי/שבת/חג', () => {
  for (const w of ['בודק שוב', '24 השעות', '08:00 ל-20:00', 'שישי אחה״צ', 'שבת', 'חג']) assert.ok(SAFETY_LINE.includes(w), w);
  const svc = readFileSync(new URL('../../app/service.py', import.meta.url), 'utf8');
  assert.ok(svc.includes('def _refresh_before_send') && svc.includes('CSV (אין API) ⇒ תקף 24 שעות'));
});

test('הגנת-מקור: ארבעת הרכיבים מרונדרים בשלב «חיבור חשבוניות»; המדריך רק ל-morning', () => {
  for (const id of ['gi-key-when', 'gi-key-guide', 'gi-csv-route', 'gi-safety']) assert.ok(su.includes(`data-testid="${id}"`), id);
  assert.match(su, /f\.gi === 'greeninvoice' && \(\s*<details/);
});
