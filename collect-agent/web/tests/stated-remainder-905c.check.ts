// גבי עיצוב 25.12 · שארית 905 (ג): 🧾 «לדבריו/ה נשארו 300 ₪» בכרטיס — הסכום מהשרת (stated_remainder_text).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { BADGES, cardBadges, remainderLabel, STATED_REMAINDER_TAG, STATED_REMAINDER_LABEL } from '../src/lib/cardTags.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

test('הצ׳יפ עם הסכום (רווח קשיח); בלי סכום מהשרת ⇒ התווית הכללית; בלי התג ⇒ אין', () => {
  const [b] = cardBadges({ tags: [STATED_REMAINDER_TAG], stated_remainder_text: '300 ₪' });
  assert.equal(b.label, '🧾 לדבריו/ה נשארו 300\u00a0₪');
  assert.equal(b.tone, 'info');
  assert.equal(remainderLabel('$300.00'), '🧾 לדבריו/ה נשארו $300.00');
  assert.equal(cardBadges({ tags: [STATED_REMAINDER_TAG] })[0].label, '🧾 נקב/ה כמה נשאר');
  assert.equal(cardBadges({ tags: [STATED_REMAINDER_TAG], stated_remainder_text: '  ' })[0].label, '🧾 נקב/ה כמה נשאר');
  assert.equal(cardBadges({ tags: ['partial'], stated_remainder_text: '300 ₪' }).length, 0);
  assert.match(BADGES.find(x => x.tag === STATED_REMAINDER_TAG)!.title, /לא אומת ולא אושר ללקוח/);
});

test('/ui: אותה תבנית (NT.remLabel) ואותו מנגנון', () => {
  assert.equal(noticesData().remLabel, STATED_REMAINDER_LABEL);
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(ui, /b\.tag==="stated_remainder"&&String\(d\.stated_remainder_text\|\|""\)\.trim\(\)/);
  assert.match(ui, /NT\.remLabel\.replace\("\{amt\}"/);
});
