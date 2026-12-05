// מנהל 546 (מבקר 348ℹ️): ב-360px עמודת הסכום בטבלת החשבוניות נחתכה והפעולות היו מחוץ למסך בלי רמז שיש גלילה.
// שמירה: (1) הרמז טהור ומחושב נכון ב-RTL (scrollLeft שלילי); (2) הטבלה מחווטת לרמז + תאים צפופים במובייל.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { hiddenAhead, showScrollHint } from '../src/lib/scrollHint.ts';

test('אין גלילה ⇒ אין רמז', () => {
  assert.equal(hiddenAhead(360, 360, 0), 0);
  assert.equal(showScrollHint(300, 360, 0), false);
});
test('טבלה רחבה בתחילת הגלילה ⇒ רמז, עם הכמות המוסתרת', () => {
  assert.equal(hiddenAhead(740, 328, 0), 412);
  assert.equal(showScrollHint(740, 328, 0), true);
});
test('RTL: scrollLeft שלילי עד הסוף ⇒ הרמז נעלם; באמצע ⇒ נשאר', () => {
  assert.equal(showScrollHint(740, 328, -200), true);
  assert.equal(showScrollHint(740, 328, -412), false);
  assert.equal(showScrollHint(740, 328, -410), false, 'סף 4px — עיגול תת-פיקסלי לא משאיר רמז תקוע');
});
test('דפדפן ישן עם scrollLeft חיובי ב-RTL ⇒ אותה תוצאה', () => {
  assert.equal(showScrollHint(740, 328, 412), false);
  assert.equal(showScrollHint(740, 328, 100), true);
});
test('הגנת-מקור: Invoices מחווט לרמז ולתאים צפופים במובייל', () => {
  const src = readFileSync(new URL('../src/pages/Invoices.tsx', import.meta.url), 'utf8');
  assert.match(src, /showScrollHint\(/);
  assert.match(src, /data-testid="inv-scroll-hint"/);
  assert.match(src, /onScroll=/);
  assert.doesNotMatch(src, /className="px-4 py-3 font-bold whitespace-nowrap">\{h\}/, 'כותרות בלי px-3 במובייל');
});
