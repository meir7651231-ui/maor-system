// גבי עיצוב 24.12: ⏭ promise_after_date (שארית 947 (ח)) · ⚠️ conditional_promise (מנהל 976/979) — צ׳יפים בכרטיס.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BADGES, AFTER_DATE_TAG, CONDITIONAL_TAG } from '../src/lib/cardTags.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

test('⏭ info + ⚠️ warn; ההסבר אומר מה מצב התזכורות ומה לעשות; /ui מאותה טבלה', () => {
  const a = BADGES.find(b => b.tag === AFTER_DATE_TAG)!, c = BADGES.find(b => b.tag === CONDITIONAL_TAG)!;
  assert.equal(a.label, '⏭ אחרי מועד — עוד בלי תאריך');
  assert.equal(a.tone, 'info');
  assert.match(a.title, /לא נשלחות תזכורות לפני המועד שנאמר/);
  assert.equal(c.label, '⚠️ ישלם/תשלם רק בתנאי');
  assert.equal(c.tone, 'warn');
  assert.match(c.title, /התנאי מופיע בסיכום/);
  assert.match(c.title, /לטפל בתנאי ולעדכן את הלקוח, או לענות שאין שינוי/);
  const nt = noticesData().badges as { tag: string }[];
  for (const t of [AFTER_DATE_TAG, CONDITIONAL_TAG]) assert.ok(nt.some(b => b.tag === t), t);
});
