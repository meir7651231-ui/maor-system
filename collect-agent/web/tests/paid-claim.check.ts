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
  assert.match(src, /<PaidClaimActions customerId=\{d\.customer_id\} foreign=\{foreign\} /);
  assert.match(src, /armLabel\(i\.number, foreign/);
});

// גבי עיצוב 16.12 (מנהל 839 א): «שילמתי 2400» על 1,200 ₪ — הכרטיס היה זהה לתשלום מדויק והכפתור הציע לסגור.
import { isOverPaid, OVER_TAG, PAID_HEAD_OVER } from '../src/lib/paidClaim.ts';
import { cardBadges, OVER_TAG as BADGE_OVER_TAG } from '../src/lib/cardTags.ts';

test('839: isOverPaid רק על התג; חסר/null ⇒ false', () => {
  assert.equal(OVER_TAG, BADGE_OVER_TAG);
  assert.equal(isOverPaid({ tags: [OVER_TAG] }), true);
  assert.equal(isOverPaid({ tags: ['partial'] }), false);
  assert.equal(isOverPaid({}), false);
  assert.equal(isOverPaid({ tags: null }), false);
});

test('839: כותרת וחימוש אומרים «סכום החשבונית בלבד»; בלי התג — ביט-זהה', () => {
  assert.equal(paidClaimHead(false, true), PAID_HEAD_OVER);
  assert.match(PAID_HEAD_OVER, /גבוה מהחוב/);
  assert.match(PAID_HEAD_OVER, /רק את סכום החשבונית/);
  assert.equal(armLabel('1001', false, true), 'לאשר: #1001 שולם — סכום החשבונית בלבד?');
  assert.equal(paidClaimHead(false, false), PAID_HEAD);
  assert.equal(armLabel('1001', false, false), 'לאשר: #1001 שולם?');
  assert.match(paidClaimHead(true, true), /אחרי ההמרה/);   // מטבע זר קודם
});

test('839: צ׳יפ ⚠️ warn בכרטיס (טבלה משותפת ל-/ui)', () => {
  const [b] = cardBadges({ tags: [OVER_TAG] });
  assert.equal(b.tone, 'warn');
  assert.match(b.label, /^⚠️ סכום גבוה מהחוב$/);
  assert.match(b.title, /בדקו בבנק/);
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(ui, /"tag":"overpaid_claim","label":"⚠️ סכום גבוה מהחוב"/);
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  assert.match(py.match(/^_CARD_TAGS = \(([^)]*)\)/m)![1], /"overpaid_claim"/);
});

test('839 הגנת-מקור: הכרטיס מעביר over לאזור הסימון', () => {
  const src = readFileSync(new URL('../src/pages/Inbox.tsx', import.meta.url), 'utf8');
  assert.match(src, /const over = isOverPaid\(d\)/);
  assert.match(src, /<PaidClaimActions customerId=\{d\.customer_id\} foreign=\{foreign\} over=\{over\} repaid=\{repaid\}[\s\S]{0,120}?\/>/);
  assert.match(src, /paidClaimHead\(foreign, over, repaid\)/);
  assert.match(src, /armLabel\(i\.number, foreign, over, repaid\)/);
});

// גבי עיצוב 23.12 (מנהל 860 → עיצוב): חלק חזר ושולם מחדש — צ׳יפ 🔁 + כותרת וחימוש «כולל התשלום החוזר»
test('860: paid_part_repaid ⇒ צ׳יפ warn, כותרת וחימוש ייעודיים; בלי התג ⇒ ביט-זהה; מותר בשרת; מוזרק ל-/ui', async () => {
  const { REPAID_TAG, isRepaid, PAID_HEAD_REPAID, PAID_HEAD, paidClaimHead, armLabel } = await import('../src/lib/paidClaim.ts');
  const { REPAID_TAG: BT } = await import('../src/lib/cardTags.ts');
  assert.equal(REPAID_TAG, BT);
  assert.equal(isRepaid({ tags: [REPAID_TAG] }), true);
  assert.equal(isRepaid({ tags: [] }), false); assert.equal(isRepaid({ tags: null }), false);
  const [b] = cardBadges({ tags: [REPAID_TAG] });
  assert.equal(b.tone, 'warn'); assert.match(b.label, /^🔁/); assert.match(b.title, /התשלום החוזר באמת נכנס/);
  assert.equal(paidClaimHead(false, false, true), PAID_HEAD_REPAID);
  assert.equal(paidClaimHead(false, false, false), PAID_HEAD);
  assert.equal(armLabel('2002', false, false, true), 'לאשר: #2002 שולם — כולל התשלום החוזר?');
  assert.equal(armLabel('2002', false, false, false), 'לאשר: #2002 שולם?');
  assert.equal(armLabel('2002', true, false, true), 'לאשר: #2002 שולם במלואו (אחרי המרה)?', 'מטבע זר קודם');
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  assert.ok(py.match(/^_CARD_TAGS = \(([^)]*)\)/m)![1].includes(`"${REPAID_TAG}"`));
  assert.ok(readFileSync(new URL('../../app/conversation.py', import.meta.url), 'utf8').includes(`PAID_PART_REPAID_TAG = "${REPAID_TAG}"`));
  assert.match(readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8'), /"tag":"paid_part_repaid","label":"🔁 חלק חזר ושולם מחדש"/);
});
