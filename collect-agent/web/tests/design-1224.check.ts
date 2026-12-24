// גבי עיצוב 24.12: משפט 23.12 §3 (חידוש על כתובת משותפת) · מנהל 698→מעצב (רמז שורת ההסרה ב-🌐) · משפט §8 (⚖️).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { sharedResumeNote, phoneKey, joinNames, SHARED_RESUME_TPL } from '../src/lib/sharedResume.ts';
import { footerHint, FOOTER_HINT } from '../src/lib/footerHint.ts';
import { BADGES, LAWYER_TAG } from '../src/lib/cardTags.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

const dana = { backendId: 1, name: 'דנה כהן', phone: '050-1234567', email: 'd@x.com', paused: 'soft_no_contact' };

test('§3: מי שעל אותו מספר ויחזור באמת — בשם; הוסר/ה או מושהה/ית בעצמו/ה ⇒ לא', () => {
  const abi = { backendId: 2, name: 'אבי כהן', phone: '+972-50-123-4567' };
  assert.equal(sharedResumeNote(dana, [dana, abi, abi]), 'התזכורות יחזרו גם לאבי כהן, שעל אותו מספר');
  assert.equal(sharedResumeNote(dana, [dana, { ...abi, optedOut: true }]), null);
  assert.equal(sharedResumeNote(dana, [dana, { ...abi, paused: 'dispute' }]), null);
  assert.equal(sharedResumeNote(dana, [dana, { backendId: 3, name: 'Studio X', email: 'D@X.com ' }]),
    'התזכורות יחזרו גם ל-Studio X, שעל אותה כתובת מייל');
  assert.equal(sharedResumeNote(dana, [dana, abi, { backendId: 3, name: 'רון', phone: '0501234567' }]),
    'התזכורות יחזרו גם לאבי כהן ורון, שעל אותו מספר');
  assert.equal(sharedResumeNote({ ...dana, phone: '', email: '' }, [abi]), null);
  assert.equal(sharedResumeNote(dana, [dana, { backendId: 4, name: 'אחר', phone: '050-7654321' }]), null);
  assert.equal(phoneKey('123'), '');
  assert.equal(joinNames(['א', 'ב', 'Cc']), 'א, ב ו-Cc');
});

test('§3: /app במסך החידוש + /ui ליד «↻ חידוש» מאותו נוסח', () => {
  assert.deepEqual(noticesData().sharedResume, SHARED_RESUME_TPL);
  const dash = readFileSync(new URL('../src/pages/Dashboard.tsx', import.meta.url), 'utf8');
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(dash, /data-testid="resume-shared-note"/);
  assert.match(ui, /↻ חידוש תזכורות<\/button>\$\{shTxt\(x\)\}/);
  assert.match(ui, /NT\.sharedResume/);
});

test('698→מעצב: רמז רק בכרטיס 🌐 שבסוף הטיוטה שלו שורת הסרה עברית', () => {
  const en = ['en_free_text'];
  for (const body of ['Hi, you can pay here\nלהפסקה: https://x.y/o/abc', 'Hi להפסקה השיבו הסר', 'Hi\n\nלהפסקת הודעות: https://x/y',
    'Hi\n\nלהפסקת הודעות השיבו "הסר".']) assert.equal(footerHint(en, body), FOOTER_HINT, body);
  assert.equal(footerHint([], 'Hi\nלהפסקה: https://x.y/o/abc'), null, 'בלי 🌐');
  assert.equal(footerHint(en, 'Hi, Reply STOP to opt out'), null, 'כבר אנגלית');
  assert.equal(footerHint(en, 'להפסקה: https://x\nThanks'), null, 'לא בסוף');
  assert.deepEqual(noticesData().footerHint, FOOTER_HINT);
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(ui, /data-testid="ui-footer-hint"/);
  // אותו regex כמו השרת (_HE_FOOTER ב-inbox.py) — נוסחי `_with_footer`
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  for (const f of ['להפסקה השיבו הסר', 'להפסקת הודעות השיבו \\"הסר\\"']) assert.ok(py.includes(f), f);
});

test('§8: ⚖️ הזכיר/ה עו״ד — warn, ובהסבר: התייעצות ≠ ייצוג', () => {
  const b = BADGES.find(x => x.tag === LAWYER_TAG)!;
  assert.equal(b.label, '⚖️ הזכיר/ה עו״ד');
  assert.equal(b.tone, 'warn');
  assert.match(b.title, /התייעצות אינה ייצוג/);
  assert.match(b.title, /המשיכו מול העו״ד/);
});
