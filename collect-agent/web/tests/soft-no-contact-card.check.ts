// גבי עיצוב 22.12 (שארית 861 → עיצוב): «אל תפנו אליי» מכתובת משותפת ⇒ `shared_contact_urgent` עם urgent=soft_no_contact.
// היה: כותרת «פנייה דחופה…» כללית, ולעובד/ת כפתורי שיוך פעילים שמחזירים 403. עכשיו: כותרת 🔕 ייעודית ונעילה לעובד/ת.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { isSoftNoContactCard, systemNotices, SOFT_NO_CONTACT_KIND, SOFT_NO_CONTACT_STAFF_HINT, KIND } from '../src/lib/notices.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

const src = (p: string) => readFileSync(new URL(p, import.meta.url), 'utf8');
const PL = (urgent: string) => JSON.stringify({ urgent, linked_customers: [{ id: 1, name: 'דנה' }, { id: 3, name: 'אבי' }] });
const row = (urgent: string, extra = {}) => ({ id: 7, direction: 'in', customer_id: null, intent: 'shared_contact_urgent', body: 'אני מעדיפה שלא תפנו אליי', payload: PL(urgent), ...extra });

test('זיהוי: רק shared_contact_urgent עם urgent=soft_no_contact; payload פגום ⇒ לא', () => {
  assert.equal(isSoftNoContactCard('shared_contact_urgent', PL('soft_no_contact')), true);
  assert.equal(isSoftNoContactCard('shared_contact_urgent', PL('distress')), false);
  assert.equal(isSoftNoContactCard('shared_contact_promise', PL('soft_no_contact')), false);
  for (const bad of ['{', '', null, undefined, '[]', '"x"']) assert.equal(isSoftNoContactCard('shared_contact_urgent', bad as string), false);
});

test('כרטיס: כותרת 🔕 ייעודית + ownerAssignOnly; כרטיס דחוף אחר — כמו קודם', () => {
  const [soft] = systemNotices([row('soft_no_contact')] as never);
  assert.equal(soft.title, SOFT_NO_CONTACT_KIND.title);
  assert.equal(soft.icon, '🔕');
  assert.equal(soft.ownerAssignOnly, true);
  assert.equal(soft.linked?.length, 2, 'הלקוחות המקושרים נשארים (גם לבעל העסק)');
  assert.doesNotMatch(soft.title, /פנייה דחופה/);
  const [other] = systemNotices([row('distress')] as never);
  assert.equal(other.title, KIND.shared_contact_urgent.title);
  assert.equal('ownerAssignOnly' in other, false);
});

test('/ui מקבל את אותו נוסח (sync ⇒ NT.softNoContact) ומציג 🔒 לעובד/ת', () => {
  assert.deepEqual(noticesData().softNoContact, { ...SOFT_NO_CONTACT_KIND, staffHint: SOFT_NO_CONTACT_STAFF_HINT });
  const ui = src('../../app/ui.html');
  assert.ok(ui.includes(JSON.stringify(SOFT_NO_CONTACT_KIND.title)), 'הריצו scripts/sync-ui-notices.ts');
  assert.match(ui, /JSON\.parse\(p\|\|"\{\}"\)\.urgent==="soft_no_contact"/);
  assert.match(ui, /r\.soft&&isStaff\(\)\)ctl=.*ui-notice-staff-hint.*OWNER_BADGE/);
});

test('מקור /app: ענף הנעילה לעובד/ת לפני ענף השיוך, בלי כפתור פעיל', () => {
  const d = src('../src/pages/Dashboard.tsx');
  const lock = d.indexOf('n.linked?.length && n.ownerAssignOnly && isStaff(me)'), open = d.indexOf(') : n.linked?.length ? (');
  assert.ok(lock > 0 && open > lock, 'הנעילה חייבת לבוא לפני ענף השיוך');
  const branch = d.slice(lock, open);
  assert.match(branch, /data-testid="notice-assign-locked"/);
  assert.match(branch, /OWNER_ONLY_TAG/);
  assert.match(branch, /SOFT_NO_CONTACT_STAFF_HINT/);
  assert.doesNotMatch(branch, /api\.assignShared|onClick/);
  assert.equal((branch.match(/<Button /g) ?? []).length, (branch.match(/ disabled /g) ?? []).length, 'כל כפתור בענף מושבת');
});
