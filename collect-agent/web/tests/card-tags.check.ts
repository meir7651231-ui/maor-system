// מנהל 623: ⛔/⚠ בכרטיס — «מסומן, תשובת גבייה לא נוסחה» / «בהשהיה, הטיוטה כוללת גבייה» הופיעו רק בתוך שורת הסיכום.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { BADGE_CLASS, cardBadges, HOLD_TAG, PAUSE_TAG } from '../src/lib/cardTags.ts';

test('cardBadges: רק תגים מוכרים; חסר/null/ריק (שרת ישן) ⇒ אין צ׳יפ', () => {
  assert.deepEqual(cardBadges({}), []);
  assert.deepEqual(cardBadges({ tags: null }), []);
  assert.deepEqual(cardBadges({ tags: [] }), []);
  assert.deepEqual(cardBadges({ tags: ['paid_foreign_currency', 'future_tag'] }), []);
});

test('⛔ מסומן — critical; ⚠ בהשהיה — warn; סדר קבוע חמור-ראשון', () => {
  const [h] = cardBadges({ tags: [HOLD_TAG] });
  assert.equal(h.tone, 'critical'); assert.match(h.label, /^⛔/); assert.match(h.title, /חידוש/);
  const [p] = cardBadges({ tags: [PAUSE_TAG] });
  assert.equal(p.tone, 'warn'); assert.match(p.label, /^⚠/); assert.match(p.title, /בלי גבייה/);
  assert.deepEqual(cardBadges({ tags: [PAUSE_TAG, HOLD_TAG] }).map(b => b.tag), [HOLD_TAG, PAUSE_TAG]);
  assert.match(BADGE_CLASS.critical, /red/); assert.match(BADGE_CLASS.warn, /amber/);
});

test('הגנת-מקור: הכרטיס מרנדר צ׳יפ לכל תג; התגים מותרים בשרת', () => {
  const src = readFileSync(new URL('../src/pages/Inbox.tsx', import.meta.url), 'utf8');
  assert.match(src, /const badges = cardBadges\(d\)/);
  assert.match(src, /data-testid=\{`draft-tag-\$\{b\.tag\}`\}/);
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  const m = py.match(/^_CARD_TAGS = \(([^)]*)\)/m);
  assert.ok(m, '_CARD_TAGS');
  for (const t of [HOLD_TAG, PAUSE_TAG]) assert.ok(m![1].includes(`"${t}"`), t);
});
