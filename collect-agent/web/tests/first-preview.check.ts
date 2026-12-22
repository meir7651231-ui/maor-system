// R6 (Grok 21.12): מסך ראשון = תצוגה מקדימה, בלי שליחה. מתי הכרטיס מוצג, איזו הודעה מוצגת כדוגמה,
// ושהכרטיס עצמו לא שולח (אין בו קריאה ל-approve/dispatch — רק preview לקריאה).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { FIRST_PREVIEW_HEAD, FIRST_PREVIEW_PROMISE, firstPreviewMode, pickSample } from '../src/lib/firstPreview.ts';

test('R6: מוצג רק במצב חי וכל עוד לא יצאה אף תזכורת', () => {
  assert.equal(firstPreviewMode({ live: true, remindersSent: 0, queueLen: 3 }), 'preview');
  assert.equal(firstPreviewMode({ live: true, remindersSent: 1, queueLen: 3 }), null);
  assert.equal(firstPreviewMode({ live: false, remindersSent: 0, queueLen: 3 }), null);
  // שרת ישן בלי השדה — לא מנחשים «עוד לא נשלח»
  assert.equal(firstPreviewMode({ live: true, remindersSent: undefined, queueLen: 3 }), null);
});

test('R6: אין תור אבל רשימת פתוחות ממתינה ⇒ הסבר; אין כלום ⇒ לא מוצג', () => {
  assert.equal(firstPreviewMode({ live: true, remindersSent: 0, queueLen: 0, openUnreviewed: 4 }), 'waiting');
  assert.equal(firstPreviewMode({ live: true, remindersSent: 0, queueLen: 0, openUnreviewed: 0 }), null);
  assert.equal(firstPreviewMode({ live: true, remindersSent: 0, queueLen: 0 }), null);
});

test('R6: הדוגמה — SMS קודם, אחרת מייל, הודעה ריקה לא נחשבת', () => {
  const sms = { channel: 'sms' as const, to: '050', body: 'שלום' };
  const mail = { channel: 'email' as const, to: 'a@b', body: 'שלום במייל' };
  assert.equal(pickSample([mail, sms]), sms);
  assert.equal(pickSample([mail]), mail);
  assert.equal(pickSample([{ ...sms, body: '  ' }, mail]), mail);
  assert.equal(pickSample([]), null);
  assert.equal(pickSample(undefined), null);
});

test('R6: נוסח ההבטחה כמו במחקר', () => {
  assert.match(FIRST_PREVIEW_HEAD, /ככה ייראו התזכורות/);
  assert.match(FIRST_PREVIEW_PROMISE, /אף תזכורת לא נשלחת עד שתאשר\/י אותה/);
  assert.doesNotMatch(FIRST_PREVIEW_PROMISE, /שום דבר|כלום|אף הודעה/);   // ⚖️ משפט 22.12
});

test('R6 הגנת-מקור: הכרטיס רק קורא תצוגה — לא מאשר ולא שולח', () => {
  const src = readFileSync(new URL('../src/components/FirstPreviewCard.tsx', import.meta.url), 'utf8');
  assert.match(src, /api\.preview\(/);
  assert.doesNotMatch(src, /api\.(approve|dispatch|send|bulk)\w*\(/);
  const dash = readFileSync(new URL('../src/pages/Dashboard.tsx', import.meta.url), 'utf8');
  assert.match(dash, /<FirstPreviewCard /);
});
