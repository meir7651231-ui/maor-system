// גבי עיצוב 26.12 (Grok): (1) R5/H3 — «🚫 העלייה לאוויר חסומה עד האימות» בהגדרות וב-/ui · (2) §19 — אין מחרוזת UI מקומית
// שאומרת «נשלח קישור» בכרטיס רצפת-מגן (הנוסח מגיע מהשרת: owner_summary).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { SENDER_GOLIVE_BLOCK, senderGoliveBlocked } from '../src/lib/settings.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

const src = (p: string) => readFileSync(new URL(p, import.meta.url), 'utf8');

test('(1) חסימת העלייה לאוויר: ממתין / שם חדש ⇒ כן; אומת / אין שדה ⇒ לא', () => {
  assert.equal(senderGoliveBlocked('pending'), true);
  assert.equal(senderGoliveBlocked('changed'), true);
  assert.equal(senderGoliveBlocked('verified'), false);
  assert.equal(senderGoliveBlocked(null), false);
  assert.match(SENDER_GOLIVE_BLOCK, /^🚫 העלייה לאוויר חסומה עד האימות/);
  assert.doesNotMatch(SENDER_GOLIVE_BLOCK, /019|InforU/);
});

test('(1) מחווט ב-/app (Settings) וב-/ui (NT.senderGolive, רק כשלא אומת)', () => {
  assert.match(src('../src/pages/Settings.tsx'), /\{senderGoliveBlocked\(st\) && <div className="mt-1\.5 font-bold" data-testid="sender-golive-block">\{SENDER_GOLIVE_BLOCK\}<\/div>\}/);
  assert.equal(noticesData().senderGolive, SENDER_GOLIVE_BLOCK);
  assert.match(src('../../app/ui.html'), /\$\{k==="verified"\?"":` — \$\{esc\(T\.note\)\}[^`]*data-testid="ui-sender-golive">\$\{esc\(NT\.senderGolive\)\}/);
});

test('(2) §19: כרטיס /app ו-/ui מציגים owner_summary מהשרת; «נשלח קישור» מקומי רק כ-fallback בסימולטור', () => {
  const hits = ['../src/pages/Inbox.tsx', '../src/lib/cardTags.ts', '../../app/ui.html'].filter(p => /נשלח קישור/.test(src(p)));
  assert.deepEqual(hits, []);
  assert.match(src('../src/pages/Dashboard.tsx'), /r\.owner_summary \?\? INTENT_LABEL\[r\.intent\]/);
});

// גבי עיצוב 26.12 (⚖️ §15): כותרת כרטיס ספק-בתשלום
import { intentLabelOf, PAYMENT_DOUBT_LABEL } from '../src/lib/cardTags.ts';
test('§15: unknown + payment_doubt ⇒ «שאל/ה אם כבר שילם/ה (לא בטוח/ה)»; אחרת התווית הרגילה', () => {
  const base = { unknown: 'לא ברור', paid_claim: 'טוען/ת ששילם/ה' };
  assert.equal(intentLabelOf('unknown', ['payment_doubt'], base), PAYMENT_DOUBT_LABEL);
  assert.equal(intentLabelOf('unknown', [], base), 'לא ברור');
  assert.equal(intentLabelOf('paid_claim', ['payment_doubt'], base), 'טוען/ת ששילם/ה');
  assert.equal(intentLabelOf('x', null, base), 'x');
  assert.equal(noticesData().doubtLabel, PAYMENT_DOUBT_LABEL);
  assert.match(src('../../app/ui.html'), /d\.intent==="unknown"&&\(d\.tags\|\|\[\]\)\.includes\("payment_doubt"\)\?NT\.doubtLabel:/);
  assert.match(src('../src/pages/Inbox.tsx'), /\{intentLabelOf\(d\.intent, d\.tags, INTENT\)\}/);
});

// גבי עיצוב 26.12 (שארית 1035 (ה)): צ׳יפ «❔ «תשלום כפול» — לברר»
import { cardBadges, DOUBLE_PAYMENT_TAG } from '../src/lib/cardTags.ts';
test('1035 (ה): promise_double_payment ⇒ צ׳יפ warn עם הסבר; ב-/ui דרך NT.badges; ב-_CARD_TAGS', () => {
  const [b] = cardBadges({ tags: [DOUBLE_PAYMENT_TAG] });
  assert.equal(b.label, '❔ «תשלום כפול» — לברר');
  assert.equal(b.tone, 'warn');
  assert.match(b.title, /סכום כפול או לשני תשלומים/);
  assert.ok(noticesData().badges.some(x => x.tag === DOUBLE_PAYMENT_TAG));
  assert.ok(src('../../app/inbox.py').split('_CARD_TAGS = (')[1].split(')')[0].includes('"promise_double_payment"'));
});

// גבי עיצוב 27.12 (§15 מומלץ): כותרת טענה רכה
import { PAID_HEDGED_LABEL } from '../src/lib/cardTags.ts';
test('§15 רך: paid_claim + paid_hedged ⇒ «כתב/ה שאולי שילם/ה (לא בטוח/ה)»; paid_claim רגיל ללא שינוי', () => {
  const base = { unknown: 'לא ברור', paid_claim: 'טוען/ת ששילם/ה' };
  assert.equal(intentLabelOf('paid_claim', ['paid_hedged'], base), PAID_HEDGED_LABEL);
  assert.equal(intentLabelOf('paid_claim', ['partial'], base), 'טוען/ת ששילם/ה');
  assert.equal(intentLabelOf('unknown', ['paid_hedged'], base), 'לא ברור');
  assert.equal(noticesData().hedgedLabel, PAID_HEDGED_LABEL);
  assert.match(src('../../app/ui.html'), /d\.intent==="paid_claim"&&\(d\.tags\|\|\[\]\)\.includes\("paid_hedged"\)\?NT\.hedgedLabel:INTENT\[d\.intent\]/);
});
