// גבי עיצוב 25.12 (Grok): (1) מצב אימות שם השולח גם ב-/ui · (2) «שולם» בכרטיס עם יתרה מוצהרת — אזהרה + אישור מפורש.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { isStatedRemainder, REMAINDER_CONFIRM, remainderArmLabel, remainderPaidHead, REMAINDER_TAG } from '../src/lib/paidClaim.ts';
import { SENDER_STATE_TEXT } from '../src/lib/settings.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
const inbox = readFileSync(new URL('../src/pages/Inbox.tsx', import.meta.url), 'utf8');

test('(1) /ui: אותו נוסח כמו /app (NT.sender), שורה מעל הלוח, נטען עם הלוח; שרת בלי השדה ⇒ מוסתר', () => {
  assert.deepEqual(noticesData().sender, SENDER_STATE_TEXT);
  assert.match(ui, /data-testid="ui-sender-status" role="status" hidden/);
  // מנהל 1013: loadSender רק **אחרי** שהלוח נטען ולא נעול — לפני כן נעל את המסך מחדש בכניסה חוזרת אחרי 401
  assert.match(ui, /if\(locked\)return;const t=d\.totals;\n(?:  \/\/[^\n]*\n)*  loadSender\(\);/);
  assert.doesNotMatch(ui, /async function loadDash\(ask\)\{\n  loadSender\(\);/);
  assert.match(ui, /if\(typeof v!=="boolean"\)\{el\.hidden=true;return\}/);
  assert.match(ui, /const k=v\?"verified":ss==="failed"\?"failed":"pending";\n  const T=NT\.sender\[k\]/);   // גבי עיצוב 28.12: + «נכשל»
});

test('(2) אזהרה עם הסכום שנכתב (רווח קשיח), אישור מפורש, חימוש «את כל החשבונית»', () => {
  assert.equal(REMAINDER_TAG, 'stated_remainder');
  assert.ok(isStatedRemainder({ tags: ['partial', 'stated_remainder'] }));
  assert.ok(!isStatedRemainder({ tags: ['partial'] }));
  const h = remainderPaidHead('300 ₪');
  assert.match(h, /נשארו 300\u00a0₪ לתשלום/);
  assert.match(h, /«שולם» סוגר את כל החשבונית/);
  assert.match(h, /עדכנו את היתרה במקור החשבוניות במקום לסגור/);
  assert.match(remainderPaidHead(null), /נשארו עוד לתשלום/);
  assert.match(REMAINDER_CONFIRM, /^בדקתי: נכנס הסכום המלא/);
  assert.equal(remainderArmLabel('2002'), 'לסגור את כל #2002 למרות היתרה שנכתבה?');
});

test('(2) הגנת-מקור: בלי סימון «בדקתי» הכפתורים נעולים וגם הלחיצה לא מחמשת', () => {
  assert.match(inbox, /remainder=\{isStatedRemainder\(d\) \? \(d\.stated_remainder_text \?\? ''\) : null\}/);
  assert.match(inbox, /if \(paying \|\| \(rem && !checked\)\) return;/);
  assert.match(inbox, /disabled=\{paying === i\.id \|\| \(rem && !checked\)\}/);
  assert.match(inbox, /data-testid="paid-claim-confirm"/);
});
