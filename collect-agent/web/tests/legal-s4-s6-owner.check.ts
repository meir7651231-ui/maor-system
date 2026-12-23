// גבי עיצוב 23.12 — הצד של בעל העסק בפסיקות משפט 23.12 §4–§6: צ׳יפים בכרטיס + 💸 בתזכורת הבאה (/app + /ui).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { BADGES, WRONG_ACCOUNT_TAG, STANDING_ORDER_TAG, ON_BEHALF_TAG } from '../src/lib/cardTags.ts';
import { wrongAccountChip, wrongAccountNote, WRONG_ACCOUNT_TPL } from '../src/lib/wrongAccount.ts';
import { fromDashboard } from '../src/api.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

const tag = (t: string) => BADGES.find(b => b.tag === t)!;

test('§4/§5/§6: שלושה צ׳יפים בכרטיס — 💸 warn, 🔁/👪 info', () => {
  assert.equal(tag(WRONG_ACCOUNT_TAG).label, '💸 שולם לחשבון שגוי');
  assert.equal(tag(WRONG_ACCOUNT_TAG).tone, 'warn');
  assert.match(tag(WRONG_ACCOUNT_TAG).title, /חשבון ישן או אחר של העסק/, '§6 החריג');
  assert.match(tag(WRONG_ACCOUNT_TAG).title, /אל תבקשו «לשלם שוב»/, '§6 תנאי 2');
  assert.equal(tag(STANDING_ORDER_TAG).tone, 'info');
  assert.equal(tag(ON_BEHALF_TAG).tone, 'info');
  assert.match(tag(ON_BEHALF_TAG).title, /מישהו אחר קורא/);
});

test('§6: הצ׳יפ וההערה בתזכורת הבאה — עם יום הטענה; בלי ⇒ null; נוסח לא מאשים', () => {
  assert.equal(wrongAccountChip('2026-11-08'), '💸 כתב/ה ב-8.11 שהתשלום הועבר לחשבון שגוי — לבדוק לפני האישור');
  assert.match(wrongAccountNote('2026-11-08')!, /^💸 ב-8\.11 /);
  assert.match(wrongAccountNote('2026-11-08')!, /ייתכן שהחוב כבר סולק/);
  for (const bad of [undefined, null, '', 'x']) { assert.equal(wrongAccountChip(bad), null); assert.equal(wrongAccountNote(bad), null); }
  for (const t of Object.values(WRONG_ACCOUNT_TPL)) assert.doesNotMatch(t, /טענת|טוען|לשלם שוב|מחדש|לא נכון שאת/);
});

test('§6: הצנרת — wrong_account_claim ⇒ wrongAccount, Dashboard + MessagePreview + /ui מאותה ספרייה', () => {
  const d = fromDashboard({ today: '2026-11-24', customers: [], invoices: [], kpis: {} } as never,
    [{ id: 7, invoice_id: 3, block_reason: null, wrong_account_claim: '2026-11-08' }]);
  assert.equal(d.pendingBy?.get('3')?.wrongAccount, '2026-11-08');
  assert.deepEqual(noticesData().wrongAccount, WRONG_ACCOUNT_TPL);
  const dash = readFileSync(new URL('../src/pages/Dashboard.tsx', import.meta.url), 'utf8');
  const mp = readFileSync(new URL('../src/components/MessagePreview.tsx', import.meta.url), 'utf8');
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(dash, /data-testid="queue-wrong-account">\{wrongAccountChip\(pendingOf\(i\.id\)\?\.wrongAccount\)\}/);
  assert.match(mp, /data-testid="mp-wrong-account"/);
  assert.match(ui, /NT\.wrongAccount\[k\]/);
  assert.match(ui, /data-testid="ui-wrong-account"/);
  assert.match(ui, /id="waNote"/);
});
