import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PAGE_SIZE, pageOf, showMoreLabel } from '../src/lib/paging.ts';

const xs = Array.from({ length: 2007 }, (_, i) => i);

test('מבקר 319: דף ראשון בלבד מתוך 2,007', () => {
  const p = pageOf(xs, PAGE_SIZE);
  assert.equal(p.visible.length, 50);
  assert.equal(p.hidden, 1957);
  assert.equal(p.next, 50);
  assert.deepEqual(p.visible.slice(0, 2), [0, 1]);   // הסדר נשמר (הדחוף ראשון)
});

test('רשימה קטנה מדף ⇒ הכול גלוי, אין «הצג עוד»', () => {
  const p = pageOf([1, 2, 3], PAGE_SIZE);
  assert.deepEqual(p.visible, [1, 2, 3]);
  assert.equal(p.hidden, 0);
  assert.equal(p.next, 0);
});

test('השארית האחרונה קטנה מדף', () => {
  const p = pageOf(xs, 2000);
  assert.equal(p.visible.length, 2000);
  assert.equal(p.hidden, 7);
  assert.equal(p.next, 7);
  assert.equal(showMoreLabel(p.hidden, p.next), 'הצג את 7 הנותרות');
});

test('shown לא תקין ⇒ לפחות דף אחד', () => {
  for (const s of [0, -5, NaN, Infinity, 3.7]) assert.equal(pageOf(xs, s).visible.length, 50, String(s));
});

test('תווית עם מפריד אלפים', () => {
  assert.equal(showMoreLabel(1957, 50), 'הצג עוד 50 (נותרו 1,957)');
});
