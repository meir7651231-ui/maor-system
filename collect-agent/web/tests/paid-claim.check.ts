// מנהל 562: אות 💱 בכרטיס «טוען/ת ששילם/ה» — «שילמתי 300 דולר» על 1,200 ₪ הציג «✓ שולם · 1,200 ₪» בלי אזהרה.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { armLabel, FOREIGN_TAG, isForeignPaid, PAID_HEAD, paidClaimHead } from '../src/lib/paidClaim.ts';

test('isForeignPaid: רק התג המפורש; חסר/ריק/null (שרת ישן) ⇒ false', () => {
  assert.equal(isForeignPaid({ tags: [FOREIGN_TAG] }), true);
  assert.equal(isForeignPaid({ tags: ['partial'] }), false);
  assert.equal(isForeignPaid({ tags: [] }), false);
  assert.equal(isForeignPaid({}), false);
  assert.equal(isForeignPaid({ tags: null }), false);
});

test('ללא מטבע זר — הנוסח הקיים ביט-זהה', () => {
  assert.equal(paidClaimHead(false), 'בדקת והכסף נכנס? סמנו «שולם» — החשבונית נסגרת והתזכורות שלה מתבטלות.');
  assert.equal(PAID_HEAD, paidClaimHead(false));
  assert.equal(armLabel('1001', false), 'לאשר: #1001 שולם?');
});

test('מטבע זר — כותרת וחימוש מזכירים המרה', () => {
  assert.match(paidClaimHead(true), /אחרי ההמרה/);
  assert.match(armLabel('1001', true), /#1001.*במלואו.*המרה/);
});

test('הגנת-מקור: הכרטיס מציג תווית+הערה ומעביר foreign לאזור הסימון', () => {
  const src = readFileSync(new URL('../src/pages/Inbox.tsx', import.meta.url), 'utf8');
  assert.match(src, /const foreign = isForeignPaid\(d\)/);
  assert.match(src, /data-testid="draft-foreign"/);
  assert.match(src, /data-testid="draft-foreign-note"/);
  assert.match(src, /<PaidClaimActions customerId=\{d\.customer_id\} foreign=\{foreign\} \/>/);
  assert.match(src, /armLabel\(i\.number, foreign\)/);
});
