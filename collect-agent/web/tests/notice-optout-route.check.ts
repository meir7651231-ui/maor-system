// הכרעת Grok 17.12 (משפט 15.12 §1–§2): כרטיס /owner/inbox של לקוח/ה שביקש/ה שלא יפנו (route=owner_opt_out) ⇒
// «⛔ הסרה (מומלץ)» ככפתור ראשי — כמו בתור הטיוטות ב-/app וב-/ui. בלי route / בלי לקוח ⇒ בלי כפתור.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { systemNotices, type OwnerMsg } from '../src/lib/notices.ts';

const row = (o: Partial<OwnerMsg>): OwnerMsg => ({ id: 1, customer_id: 7, direction: 'system', channel: 'owner', body: 'x',
  intent: 'max_reminders', created_at: '2026-12-17T10:00:00', ...o });

test('route=owner_opt_out עם לקוח ⇒ optOutCustomerId', () => {
  assert.equal(systemNotices([row({ route: 'owner_opt_out' })])[0].optOutCustomerId, 7);
});

test('בלי route / route אחר / בלי לקוח ⇒ בלי כפתור הסרה', () => {
  assert.equal(systemNotices([row({})])[0].optOutCustomerId, undefined);
  assert.equal(systemNotices([row({ route: 'other' })])[0].optOutCustomerId, undefined);
  assert.equal(systemNotices([row({ route: 'owner_opt_out', customer_id: null })])[0].optOutCustomerId, undefined);
});

test('Dashboard ו-/ui מציגים את ההסרה ככפתור ראשי', () => {
  const dash = readFileSync(new URL('../src/pages/Dashboard.tsx', import.meta.url), 'utf8');
  assert.match(dash, /n\.optOutCustomerId != null[\s\S]{0,200}'primary'[\s\S]{0,300}api\.optOut\(n\.optOutCustomerId!\)/);
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(ui, /r\.route==="owner_opt_out"&&r\.cid!=null\)ctl=`<button type="button" class="primary" data-oo=/);
  assert.match(ui, /\/customers\/\$\{encodeURIComponent\(oo\.dataset\.cid\)\}\/opt-out/);
});
