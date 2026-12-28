// גבי עיצוב 26.12 (Grok): (1) «שולם» ⇄ השרת (confirm_full / 409 needsConfirm, backend 1b765589) · (2) צ׳יפים 1014/1015.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { BADGES, cardBadges, PROMISE_FOREIGN_TAG, PROMISE_OVER_TAG } from '../src/lib/cardTags.ts';
import { NEED_FULL_HINT } from '../src/lib/paidClaim.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

const src = (p: string) => readFileSync(new URL(p, import.meta.url), 'utf8');

test('(2) צ׳יפים: ⚠️ הבטחה מעל היתרה · 💱 הבטחה במטבע זר — warn, עם הסבר; גם ב-/ui (NT.badges)', () => {
  assert.deepEqual(cardBadges({ tags: [PROMISE_OVER_TAG] }).map(b => [b.label, b.tone]), [['⚠️ הבטחה מעל היתרה', 'warn']]);
  assert.deepEqual(cardBadges({ tags: [PROMISE_FOREIGN_TAG] }).map(b => [b.label, b.tone]), [['💱 הבטחה במטבע זר', 'warn']]);
  assert.match(BADGES.find(b => b.tag === PROMISE_OVER_TAG)!.title, /גבוה מהיתרה/);
  assert.match(BADGES.find(b => b.tag === PROMISE_FOREIGN_TAG)!.title, /לא ממיר/);
  const tags = noticesData().badges.map(b => b.tag);
  assert.ok(tags.includes(PROMISE_OVER_TAG) && tags.includes(PROMISE_FOREIGN_TAG));
  const ct = src('../../app/inbox.py').split('_CARD_TAGS = (')[1].split(')')[0];
  assert.ok(ct.includes('"promise_over_balance"') && ct.includes('"promise_foreign_currency"'));
});

test('(1) api: תמיד confirm_full; 409 + X-Gabi-Needs-Confirm ⇒ ApiError.needsConfirm', () => {
  const api = src('../src/api.ts');
  assert.match(api, /markPaid: \(iid: number, confirmFull = false\)/);
  assert.match(api, /body: JSON\.stringify\(\{ confirm_full: confirmFull \}\)/);
  assert.match(api, /r\.status === 409 \? r\.headers\.get\('X-Gabi-Needs-Confirm'\) : null/);
});

test('(1) store/מסכים: needsConfirm ⇒ ההודעה חוזרת למסך (לא כשל), והסבב הבא שולח true', () => {
  const store = src('../src/store.tsx'), inv = src('../src/pages/Invoices.tsx'), inbox = src('../src/pages/Inbox.tsx');
  assert.match(store, /if \(e instanceof ApiError && e\.needsConfirm && !confirmFull\) return e\.message;/);
  assert.match(inv, /const full = needFull\?\.id === id;/);
  assert.match(inv, /data-testid="paid-needs-confirm"/);
  assert.match(inbox, /const full = needFor === id;/);   // גבי עיצוב 27.12: שליחה ראשונה false גם אחרי «בדקתי»
  assert.match(inbox, /await markPaid\(id, full\)/);
  assert.match(inbox, /setSrvMsg\(need\)/);
});

test('(1) /ui: confirm_full:false ⇒ 409 needs ⇒ הודעה + «סגירה מלאה למרות היתרה» ⇒ confirm_full:true', () => {
  const ui = src('../../app/ui.html');
  assert.match(ui, /needs:r\.status===409\?r\.headers\.get\("X-Gabi-Needs-Confirm"\):null/);
  assert.match(ui, /body:JSON\.stringify\(\{confirm_full:full\}\)/);
  assert.match(ui, /if\(err\.needs&&!full\)/);
  assert.equal(noticesData().needFull, NEED_FULL_HINT);
});
