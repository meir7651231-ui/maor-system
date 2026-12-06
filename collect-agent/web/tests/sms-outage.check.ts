import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { SMS_ACCOUNT_TEXT, SMS_OUTAGE_TEXT, smsOutageSince, smsOutageText } from '../src/lib/smsOutage.ts';

const o = { since: '2026-12-05T16:40:00+00:00', last_failure: '2026-12-05T18:00:00+00:00', failures: 7, hours: 1.4, over_threshold: true, alerted: true };

test('2902654a: השבתה ⇒ טקסט הבאנר; null/מתחת לסף ⇒ אין באנר', () => {
  assert.equal(smsOutageText(o), SMS_OUTAGE_TEXT);
  assert.equal(smsOutageText(null), null);
  assert.equal(smsOutageText(undefined), null);
  assert.equal(smsOutageText({ ...o, over_threshold: false }), null);
});

test('בלי שמות ספקים ובלי מונחים טכניים', () => {
  assert.doesNotMatch(SMS_OUTAGE_TEXT, /019|InforU|ספק|API|provider|שגיאה|error/i);
});

test('«מאז» בשעון ישראל', () => {
  assert.equal(smsOutageSince(o), '05.12 18:40');
  assert.equal(smsOutageSince({ since: 'xx' }), null);
  assert.equal(smsOutageSince(null), null);
});

test('הגנת-מקור: /ui מציג את אותו נוסח בדיוק', () => {
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.ok(ui.includes(SMS_OUTAGE_TEXT), '/ui: הנוסח שונה מ-/app/');
  assert.doesNotMatch(ui.match(/id="smsWarn"[\s\S]*?<\/div>/)?.[0] ?? '', /019|InforU/);
});

test('מנהל 657 (HHHHHHH): חשבון חסום ⇒ נוסח ייעודי שלא מבטיח שזה יסתדר לבד; זהה ב-/ui', () => {
  assert.equal(smsOutageText({ ...o, account: true }), SMS_ACCOUNT_TEXT);
  assert.equal(smsOutageText({ ...o, account: false }), SMS_OUTAGE_TEXT);
  assert.equal(smsOutageText({ ...o, account: true, over_threshold: false }), null);
  assert.match(SMS_ACCOUNT_TEXT, /יתרה|הרשאה/);
  assert.doesNotMatch(SMS_ACCOUNT_TEXT, /019|InforU|ספק|API|provider|שגיאה|error|כשהשירות/i);
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.ok(ui.includes(SMS_ACCOUNT_TEXT), '/ui: נוסח החשבון החסום שונה מ-/app/');
});
