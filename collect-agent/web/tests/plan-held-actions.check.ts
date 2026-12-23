// גבי עיצוב 23.12 (מנהל 686 → מעצב): שורת הסדר שהוחמץ והתזכורות לא חזרו — גלולות לפעולה, לא רק רמז אפור.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { heldActions, HELD_NO_RESUME, HELD_RESUME_LABEL, HELD_AUDIT_LABEL, MISSED_HELD_HINT } from '../src/lib/plans.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

test('heldActions: רק «הוחמץ» עם reminders_held; חידוש רק כשיש מה לחדש', () => {
  assert.equal(heldActions({ status: 'missed' }), null, 'התזכורות חזרו ⇒ אין גלולות');
  assert.equal(heldActions({ status: 'approved', reminders_held: 'paused' }), null);
  assert.deepEqual(heldActions({ status: 'missed', reminders_held: 'paused' }), { resume: true, audit: true });
  assert.deepEqual(heldActions({ status: 'missed', reminders_held: 'disputed_new_value' }), { resume: true, audit: true }, 'ערך לא מוכר ⇒ כמו paused');
  for (const h of ['opted_out', 'promise', 'exhausted']) assert.deepEqual(heldActions({ status: 'missed', reminders_held: h }), { resume: false, audit: true }, h);
  // כל ערך עם רמז ידוע מכוסה: או ניתן לחידוש (paused) או ברשימת «בלי חידוש»
  for (const k of Object.keys(MISSED_HELD_HINT)) assert.ok(k === 'paused' || HELD_NO_RESUME.includes(k), k);
});

test('/ui מקבל את אותם נוסחים ואותה רשימה (NT.planHeld) ומצייר גלולות בשורת ההסדר', () => {
  assert.deepEqual(noticesData().planHeld, { noResume: HELD_NO_RESUME, resume: HELD_RESUME_LABEL, audit: HELD_AUDIT_LABEL });
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(ui, /\$\{plActs\(p\)\}<\/li>/);
  assert.match(ui, /data-testid="ui-plan-resume"/);
  assert.match(ui, /data-testid="ui-plan-audit" href="\/app\/#\/audit\?c=\$\{cid\}"/);
  const dash = readFileSync(new URL('../src/pages/Dashboard.tsx', import.meta.url), 'utf8');
  assert.match(dash, /const ha = heldActions\(p\)/);
  assert.match(dash, /data-testid="plan-act-resume"/);
  assert.match(dash, /data-testid="plan-act-audit"/);
});
