// גבי עיצוב 8.12 (Grok): כרטיסי «דורש טיפול שלך» ב-/ui + כרטיס תקלת SMS בלי שמות ספקים.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { block, BEGIN, END, noticesData } from '../scripts/sync-ui-notices.ts';
import { BADGES } from '../src/lib/cardTags.ts';
import { KIND, systemNotices, UI_DECIDE_IN_APP } from '../src/lib/notices.ts';
import { OWNER_ONLY_NOTICES } from '../src/lib/roles.ts';

const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
const svc = readFileSync(new URL('../../app/service.py', import.meta.url), 'utf8');

test('סנכרון: טבלת הכרטיסים ב-/ui זהה ל-notices.ts (אחרת: node --experimental-strip-types scripts/sync-ui-notices.ts)', () => {
  const a = ui.indexOf(BEGIN), b = ui.indexOf(END);
  assert.ok(a >= 0 && b > a, 'הסמנים חסרים ב-app/ui.html');
  assert.equal(ui.slice(a, b + END.length), block());
});

test('כרטיס תקלת SMS: כותרת משלו (לא «הודעה מגבי»), וכל כרטיס של בעל-העסק-בלבד מכוסה ב-/ui', () => {
  assert.ok(KIND.sms_outage && !/019|InforU|ספק/.test(KIND.sms_outage.title));
  for (const k of OWNER_ONLY_NOTICES) assert.ok(k in KIND, k);
  assert.deepEqual(noticesData().ownerOnly, [...OWNER_ONLY_NOTICES]);
  assert.ok(UI_DECIDE_IN_APP.has('email_bounce_review') && UI_DECIDE_IN_APP.has('send_error'));
});

test('הגנת-מקור: נוסח השרת (check_sms_outage) בלי שמות ספקים', () => {
  const fn = svc.slice(svc.indexOf('def check_sms_outage'), svc.indexOf('\n    def ', svc.indexOf('def check_sms_outage') + 10));
  assert.ok(fn.includes('ספק ה-SMS'), 'check_sms_outage לא נמצא / השתנה');
  assert.doesNotMatch(fn, /019|InforU/i, 'השרת חזר לנקוב בשמות ספקים');
});

// גבי עיצוב 9.12: כרטיס ישן מהמאגר מנוקה בשרת (owner_safe_card, tests/test_design_owner_inbox_provider_names.py);
// הממשק מציג את הגוף כמו שהוא — אין טבלת שמות בצד הלקוח.
test('systemNotices: כרטיס sms_outage ב-/app — הכותרת מ-KIND והגוף כפי שהשרת שלח', () => {
  const body = 'ה-SMS לא יוצאים: ספק ה-SMS וגם ערוץ הגיבוי נכשלים מאז 05.12 18:40 (7 ניסיונות).';
  const [n] = systemNotices([{ id: 1, customer_id: null, direction: 'system', channel: 'owner', body, intent: 'sms_outage', created_at: '' }]);
  assert.equal(n.title, KIND.sms_outage.title);
  assert.equal(n.body, body);
});

test('הגנת-מקור /ui: רשימות עם «הצגת עוד» (lpage) ולא map על כל הפריטים', () => {
  for (const k of ['ol', 'cm', 'ds', 'pl', 'ni']) assert.ok(ui.includes(`id="${k}More"`), `#${k}More חסר`);
  assert.doesNotMatch(ui, /\$\("#(ol|cm|ds|pl)List"\)\.innerHTML=(olItems|cmItems|dsItems|plItems)\.map/);
  assert.match(ui, /function niOf\(rows\)/);
  assert.doesNotMatch(ui, /smsRewrites/, '/ui חזר להחזיק טבלת שמות ספקים — הניקוי בשרת');
});

// גבי עיצוב 9.12: תגי הכרטיס ב-/ui (כרטיסי «הודעות מלקוחות») — מאותה טבלה של /app, ובשימוש ברינדור
test('/ui: NT.badges ≡ BADGES של cardTags.ts (סדר, נוסח, גוון) ומוצגים בכרטיס — צ׳יפ + שורת הסבר', () => {
  const nt = JSON.parse(ui.match(/const NT=(\{[\s\S]*?\});\n\/\*NOTICES:END/)![1]);
  assert.deepEqual(nt.badges, BADGES.map(({ tag, label, title, tone }) => ({ tag, label, title, tone })));
  assert.match(ui, /const cmTags=d=>Array\.isArray\(d\.tags\)\?\(NT\.badges/);
  assert.match(ui, /view\.map\(d=>\{const tg=cmTags\(d\)/);
  assert.match(ui, /class="tag \$\{b\.tone\}" data-tag=/);
  assert.match(ui, /class="tagwhy"/);
});

test('/ui (מנהל 785): vText ≡ validationText של /app/ — אותה טבלה (NT.validation) ואותו פלט על קלטים רגילים ועוינים', async () => {
  const { validationText, INVALID_INPUT, VALIDATION_FIELD_HE } = await import('../src/lib/failure.ts');
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  const nt = JSON.parse(ui.match(/const NT=(\{.*\});\n/)![1]);
  assert.deepEqual(nt.validation, { fields: VALIDATION_FIELD_HE, generic: INVALID_INPUT });
  const src = ui.slice(ui.indexOf('function vText('), ui.indexOf('\n// כשל של פעולת כתיבה'));
  const vText = new Function('NT', `${src};return vText`)(nt) as (d: unknown) => string;
  const cases: unknown[] = [
    [{ type: 'string_too_short', loc: ['body', 'note'], msg: 'String should have at least 5 characters', input: '👍👍👍', ctx: { min_length: 5 } }],
    [{ type: 'missing', loc: ['body', 'reason'] }, { type: 'string_too_long', loc: ['body', 'body'], ctx: { max_length: 4000 } }, { type: 'enum', loc: ['body', 'kind'] }, { type: 'x', loc: ['body', 'email'] }],
    [{ type: 'missing', loc: ['body', 'note'] }, { type: 'missing', loc: ['body', 'note'] }],
    [{ type: 'string_too_short', loc: ['body', 'note'], ctx: { min_length: '5' } }],
    [{ type: 'missing', loc: ['body', 'constructor'] }, { type: 'missing', loc: ['body', '__proto__'] }],
    [{ type: 'missing', loc: ['body', 'secret_field'] }], [], 'oops', null, [null, 7, 'x'], [{ loc: 'note' }],
  ];
  for (const c of cases) assert.equal(vText(c), validationText(c), JSON.stringify(c));
  assert.equal(vText(cases[0]), 'ההערה: קצר מדי (לפחות 5 תווים)');
  assert.doesNotMatch(vText(cases[0]), /👍|String should|string_too_short/);
  // החיווט: רק 422 עם רשימה; טקסט (גם 422 של ההגדרות) נשאר כמו שהוא
  assert.match(ui, /typeof j\.detail==="string"\?j\.detail:r\.status===422&&Array\.isArray\(j\.detail\)\?vText\(j\.detail\):""/);
});
