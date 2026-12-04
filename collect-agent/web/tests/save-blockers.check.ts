// מנהל 624: «שמירה» כבויה — למה. הבהוב live.mjs שלב 25 (323ℹ️, 623) הראה כפתור כבוי + «יש שינויים» בלי שגיאה גלויה.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { saveBlockers, validate, type SettingsForm } from '../src/lib/settings.ts';

const base = { busy: false, dirty: true, ownerOnly: false, errs: {} };
test('saveBlockers: ריק ⇒ זמינה; כל סיבה בנפרד', () => {
  assert.deepEqual(saveBlockers(base), []);
  assert.deepEqual(saveBlockers({ ...base, busy: true }), ['busy']);
  assert.deepEqual(saveBlockers({ ...base, dirty: false }), ['clean']);
  assert.deepEqual(saveBlockers({ ...base, ownerOnly: true }), ['owner']);
  assert.deepEqual(saveBlockers({ ...base, errs: { sender: 'x', pay_url: 'y' } }), ['err:pay_url', 'err:sender']);
  assert.deepEqual(saveBlockers({ busy: true, dirty: false, ownerOnly: true, errs: { vat_id: 'x' } }), ['busy', 'clean', 'owner', 'err:vat_id']);
});

test('saveBlockers מול validate: שם שולח/קישור לא תקינים חוסמים', () => {
  const f: SettingsForm = { business_name: 'עסק', owner_name: '', vat_id: '', reply_email: 'a@b.co', sender: 'עם רווח', pay_provider: 'bit', pay_url: 'http://x', source_system: 'csv' } as SettingsForm;
  assert.deepEqual(saveBlockers({ ...base, errs: validate(f) }), ['err:pay_url', 'err:sender']);
});

test('הגנת-מקור: הכפתור נשען על saveBlockers וחושף data-block; sender/pay_url מסמנים aria-invalid; saveDiag מדווח block', () => {
  const src = readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8');
  assert.match(src, /disabled=\{blockers\.length > 0\}[^>]*data-testid="settings-save"[^>]*data-block=/);
  assert.match(src, /set\('sender'[^>]*aria-invalid=\{!!errs\.sender\}/);
  assert.match(src, /set\('pay_url'[^>]*aria-invalid=\{!!errs\.pay_url\}/);
  const lib = readFileSync(new URL('../e2e/lib.mjs', import.meta.url), 'utf8');
  assert.match(lib, /block: btn\.getAttribute\('data-block'\)/);
  const live = readFileSync(new URL('../e2e/live.mjs', import.meta.url), 'utf8');
  const i = live.indexOf("'office151@example.co.il'"), j = live.lastIndexOf('data-loaded="1"', i);
  assert.ok(j > 0 && i - j < 600, 'שלב 25 לא מחכה לטעינת הטופס לפני העריכה');
});
