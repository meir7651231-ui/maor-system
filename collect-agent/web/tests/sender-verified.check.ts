// גבי עיצוב 25.12 (Grok · H10 R5): תגית מצב אימות שם השולח ב-SMS בהגדרות. השרת: sms.sender_verified (חיבורים §37).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { senderState, SENDER_STATE_TEXT } from '../src/lib/settings.ts';

test('שרת בלי השדה ⇒ אין תגית (לא מנחשים); מאומת / לא מאומת / נערך ולא נשמר', () => {
  assert.equal(senderState(undefined, 'Studio', 'Studio'), null);
  assert.equal(senderState(null, 'Studio', 'Studio'), null);
  assert.equal(senderState(true, 'Studio', 'Studio'), 'verified');
  assert.equal(senderState(false, 'Studio', ' Studio '), 'pending');
  assert.equal(senderState(true, 'NewName', 'Studio'), 'changed');
  assert.equal(senderState(false, 'NewName', 'Studio'), 'changed');
});

test('נוסחים: ממתין = מייל במקום SMS (רק למי שיש מייל); מאומת = יוצא בשם הזה; בלי שמות ספקים', () => {
  assert.match(SENDER_STATE_TEXT.pending.label, /ממתין לאימות/);
  assert.match(SENDER_STATE_TEXT.pending.note, /במייל במקום ב-SMS\. ללקוחות בלי כתובת מייל הן ממתינות עד האימות/);
  assert.equal(SENDER_STATE_TEXT.pending.tone, 'warn');
  assert.match(SENDER_STATE_TEXT.verified.note, /יוצאות בשם הזה/);
  assert.equal(SENDER_STATE_TEXT.verified.tone, 'ok');
  assert.match(SENDER_STATE_TEXT.changed.note, /אחרי השמירה ספק ה-SMS יצטרך לאשר את השם החדש/);
  for (const t of Object.values(SENDER_STATE_TEXT)) assert.doesNotMatch(t.label + t.note, /019|InforU|inforu/i);
});

test('הגדרות: התגית מתחת לשדה שם השולח, רק במצב חי', () => {
  const src = readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8');
  assert.match(src, /live \? senderState\(server\?\.sms\.sender_verified, f\.sender, orig\.sender\) : null/);
  assert.match(src, /data-testid="sender-status"/);
  assert.ok(src.indexOf('data-testid="sender-status"') > src.indexOf('label="שם השולח ב-SMS"'));
});
