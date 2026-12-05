// מנהל 650: פס «תשובות ממתינות» במסך הראשי — אותו קריטריון «דחוף» כמו סיכום הבוקר והמייל הדחוף בשרת.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { URGENT_ORPHAN_CARDS, URGENT_OWNER_INTENTS, replySummary, replySummaryText } from '../src/lib/draftQueue.ts';

test('ספירה: רק סטטוסים פתוחים; דחוף = escalate=urgent או כוונה ברשימה', () => {
  const s = replySummary([
    { status: 'pending_approval', escalate: 'none', intent: 'opt_out' },     // «הסר» — דחוף לפי כוונה
    { status: 'needs_owner', escalate: 'urgent', intent: 'cant_pay' },       // פטירה/חדלות — דחוף לפי escalate
    { status: 'pending_approval', escalate: 'normal', intent: 'promise' },   // רגיל
    { status: 'approved', escalate: 'urgent', intent: 'distress' },          // כבר אושר — לא נספר
    { status: 'rejected', escalate: 'none', intent: 'opt_out' },
  ]);
  assert.deepEqual(s, { replies: 3, urgent: 2, orphans: 0 });
});

test('ריק / רק סגורים ⇒ אין פס', () => {
  assert.equal(replySummaryText(replySummary([])), null);
  assert.equal(replySummaryText(replySummary([{ status: 'sent_dry_run', escalate: 'urgent' }])), null);
});

test('נוסח: יחיד/רבים, עם ובלי דחופים', () => {
  assert.equal(replySummaryText({ replies: 1, urgent: 0 }), 'תשובה אחת של לקוח/ה ממתינה לך');
  assert.equal(replySummaryText({ replies: 1, urgent: 1 }), 'תשובה אחת של לקוח/ה ממתינה לך · אחת דחופה');
  assert.equal(replySummaryText({ replies: 4, urgent: 2 }), '4 תשובות של לקוחות ממתינות לך · 2 דחופות');
});

test('הגנת-מקור: רשימת הכוונות הדחופות זהה ל-inbox._URGENT_OWNER_ALERT בשרת', () => {
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  const m = py.match(/^_URGENT_OWNER_ALERT = \{([^}]*)\}/m);
  assert.ok(m, '_URGENT_OWNER_ALERT לא נמצא ב-app/inbox.py');
  const server = [...m![1].matchAll(/"([a-z_]+)"/g)].map(x => x[1]).sort();
  assert.deepEqual([...URGENT_OWNER_INTENTS].sort(), server);
});

test('הגנת-מקור: המסך הראשי מציג את הפס ומקשר לתשובות', () => {
  const src = readFileSync(new URL('../src/pages/Dashboard.tsx', import.meta.url), 'utf8');
  assert.match(src, /replySummary\(drafts, notices\)/);
  assert.match(src, /data-testid="replies-waiting"/);
  assert.match(src, /'#\/inbox'/);
});

// מנהל 653 (מבקר 422 · CCCCCCC): מצוקה מטלפון משותף / ממספר זר ⇒ כרטיס בלי טיוטה. המייל הדחוף אמר 1, הפס היה ריק.
test('כרטיס דחוף בלי לקוח נספר ב-urgent ומוצג גם בלי תשובות', () => {
  const notices = [{ intent: 'shared_contact_urgent' }, { intent: 'unknown_sender' }, { intent: 'trial_ending' }];
  const s = replySummary([], notices);
  assert.deepEqual(s, { replies: 0, urgent: 1, orphans: 1 });
  assert.equal(replySummaryText(s), 'פנייה דחופה אחת ממספר שלא שויך ללקוח');
  const both = replySummary([{ status: 'pending_approval', escalate: 'none', intent: 'opt_out' },
    { status: 'pending_approval', escalate: 'normal', intent: 'promise' }],
  [{ intent: 'unknown_sender_urgent' }, { intent: 'shared_contact_urgent' }]);
  assert.deepEqual(both, { replies: 2, urgent: 3, orphans: 2 });
  assert.equal(replySummaryText(both), '2 תשובות של לקוחות ממתינות לך · אחת דחופה · 2 פניות דחופות ממספרים שלא שויכו ללקוח');
});

test('הגנת-מקור: כרטיסי הדחוף-בלי-לקוח זהים ל-service.URGENT_ORPHAN_CARDS ול-notices.ts', () => {
  const py = readFileSync(new URL('../../app/service.py', import.meta.url), 'utf8');
  const m = py.match(/URGENT_ORPHAN_CARDS = \(([^)]*)\)/);
  assert.ok(m, 'URGENT_ORPHAN_CARDS לא נמצא ב-app/service.py');
  const server = [...m![1].matchAll(/"([a-z_]+)"/g)].map(x => x[1]).sort();
  assert.deepEqual([...URGENT_ORPHAN_CARDS].sort(), server);
  const nt = readFileSync(new URL('../src/lib/notices.ts', import.meta.url), 'utf8');
  const n = nt.match(/const URGENT_ORPHANS = new Set\(\[([^\]]*)\]\)/);
  assert.ok(n);
  assert.deepEqual([...n![1].matchAll(/'([a-z_]+)'/g)].map(x => x[1]).sort(), server);
});
