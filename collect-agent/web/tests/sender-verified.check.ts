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
  assert.match(src, /live \? senderState\(server\?\.sms\.sender_verified, f\.sender, orig\.sender, server\?\.sms\.sender_status\) : null/);
  assert.match(src, /data-testid="sender-status"/);
  assert.ok(src.indexOf('data-testid="sender-status"') > src.indexOf('label="שם השולח ב-SMS"'));
});

// גבי עיצוב 28.12 (הכרעת Grok: מאומת / ממתין / נכשל): «נכשל» רק מ-sender_status:"failed"; חסר ⇒ ביט-זהה
import { senderGoliveBlocked as gb28, senderState as ss28, SENDER_STATE_TEXT as T28 } from '../src/lib/settings.ts';
test('28.12: נכשל — רק כשהשרת מחזיר sender_status:"failed"; אומת גובר; שם ששונה ⇒ «חדש»; חסום לעלייה לאוויר', () => {
  assert.equal(ss28(false, 'Gabi', 'Gabi', 'failed'), 'failed');
  assert.equal(ss28(false, 'Gabi', 'Gabi'), 'pending');
  assert.equal(ss28(false, 'Gabi', 'Gabi', 'whatever'), 'pending');
  assert.equal(ss28(true, 'Gabi', 'Gabi', 'failed'), 'verified');
  assert.equal(ss28(false, 'Gabi2', 'Gabi', 'failed'), 'changed');
  assert.equal(ss28(undefined, 'Gabi', 'Gabi', 'failed'), null);
  assert.equal(T28.failed.label, '❌ אימות שם השולח נכשל');
  assert.equal(T28.failed.tone, 'bad');
  assert.match(T28.failed.note, /בחרו שם אחר ושמרו/);
  assert.doesNotMatch(T28.failed.note, /019|InforU/);
  assert.equal(gb28('failed'), true);
  const st = readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8');
  assert.match(st, /t\.tone === 'bad' \? 'bg-red-50 text-red-900 ring-red-200'/);
  assert.match(readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8'), /\.snd\.bad\{background:var\(--crit-bg\);color:var\(--crit-ink\)\}/);
});
