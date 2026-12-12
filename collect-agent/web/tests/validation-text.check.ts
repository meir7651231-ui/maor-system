// מנהל 785: 422 של בדיקת הקלט בשרת (רשימת pydantic) הוצג למשתמש כ-JSON גולמי באנגלית, כולל הקלט שהוקלד.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { INVALID_INPUT, failureText, validationText } from '../src/lib/failure.ts';

const HEBREW_ONLY = /^[^A-Za-z{}[\]"]+$/;
const short = { type: 'string_too_short', loc: ['body', 'note'], msg: 'String should have at least 5 characters', input: 'סודי 050-0001234', ctx: { min_length: 5 } };

test('785: הערה קצרה ⇒ משפט עברי עם המינימום, בלי אנגלית ובלי הקלט', () => {
  const t = validationText([short]);
  assert.equal(t, 'ההערה: קצר מדי (לפחות 5 תווים)');
  assert.match(t, HEBREW_ONLY);
  assert.doesNotMatch(t, /050|סודי/);
});

test('785: ארוך מדי · חסר · ערך לא מוכר · סוג אחר', () => {
  assert.equal(validationText([{ type: 'string_too_long', loc: ['body', 'note'], ctx: { max_length: 500 } }]), 'ההערה: ארוך מדי (עד 500 תווים)');
  assert.equal(validationText([{ type: 'string_too_long', loc: ['body', 'note'] }]), 'ההערה: ארוך מדי');
  assert.equal(validationText([{ type: 'missing', loc: ['body', 'reason'] }]), 'הסיבה: חסר');
  assert.equal(validationText([{ type: 'literal_error', loc: ['body', 'kind'], ctx: { expected: "'access'" } }]), 'סוג הבקשה: ערך לא מוכר');
  assert.equal(validationText([{ type: 'bool_parsing', loc: ['body', 'confirm'] }]), 'האישור: ערך לא תקין');
});

test('785: כמה שדות ⇒ עד 3, מופרדים, בלי כפילות', () => {
  const many = [short, short, { type: 'missing', loc: ['body', 'reason'] }, { type: 'missing', loc: ['body', 'kind'] }, { type: 'missing', loc: ['body', 'email'] }];
  assert.equal(validationText(many), 'ההערה: קצר מדי (לפחות 5 תווים) · הסיבה: חסר · סוג הבקשה: חסר');
});

test('785: שדה לא מוכר / מבנה לא צפוי ⇒ נוסח כללי, בלי מפתח פנימי', () => {
  for (const d of [[{ type: 'missing', loc: ['body', 'confirm_amount_x'] }], [{ type: 'missing', loc: ['query', 7] }], [], [null, 'x', 5],
    { type: 'missing' }, 'x', 7, [{ type: 'missing', loc: ['body', 'constructor'] }], [{ type: 'missing', loc: ['body', '__proto__'] }]]) {
    assert.equal(validationText(d), INVALID_INPUT);
  }
  // שדה מוכר לצד לא מוכר ⇒ רק המוכר
  assert.equal(validationText([{ type: 'missing', loc: ['body', 'zzz'] }, short]), 'ההערה: קצר מדי (לפחות 5 תווים)');
  // ctx לא מספרי לא נכנס לנוסח
  assert.equal(validationText([{ ...short, ctx: { min_length: '<b>9</b>' } }]), 'ההערה: קצר מדי');
});

test('785: api.ts מעביר רשימה דרך validationText, לא JSON.stringify; ההודעה הסופית בלי אנגלית', () => {
  const api = readFileSync(new URL('../src/api.ts', import.meta.url), 'utf8');
  assert.match(api, /b\.detail == null \? '' : validationText\(b\.detail\)/);
  assert.doesNotMatch(api, /JSON\.stringify\(b\.detail\)/);
  assert.match(failureText(422, validationText([short]), true), HEBREW_ONLY);
});
