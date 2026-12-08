// גבי עיצוב 8.12 (Grok): כרטיסי «דורש טיפול שלך» ב-/ui + כרטיס תקלת SMS בלי שמות ספקים.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { block, BEGIN, END, noticesData } from '../scripts/sync-ui-notices.ts';
import { KIND, systemNotices, UI_DECIDE_IN_APP } from '../src/lib/notices.ts';
import { OWNER_ONLY_NOTICES } from '../src/lib/roles.ts';
import { neutralSmsProviders } from '../src/lib/smsOutage.ts';

const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
const svc = readFileSync(new URL('../../app/service.py', import.meta.url), 'utf8');
const NAMES = /019|InforU|ספקי ה-SMS|הספקים/i;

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

/** הגוף הישן (לפני 03d3a268 של גבי חיבורים) — כרטיסים כאלה כבר שמורים ב-DB של לקוחות קיימים, ולכן הניקוי נשאר. */
const LEGACY = 'ה-SMS לא יוצאים: שני ספקי ה-SMS (019 והגיבוי InforU) נכשלים מאז 05.12 18:40 (7 ניסיונות). התזכורות שאישרתם לא נשלחות ב-SMS וממתינות — הן ייצאו לבד כשהספקים יחזרו. מיילים ממשיכים לצאת כרגיל. אם זה נמשך — בדקו את חשבון ה-SMS (יתרה/הרשאה) או פנו לספק.';

test('הגנת-מקור: נוסח השרת (check_sms_outage) בלי שמות ספקים, והניקוי לא משנה אותו', () => {
  const fn = svc.slice(svc.indexOf('def check_sms_outage'), svc.indexOf('\n    def ', svc.indexOf('def check_sms_outage') + 10));
  assert.ok(fn.includes('ספק ה-SMS'), 'check_sms_outage לא נמצא / השתנה');
  assert.doesNotMatch(fn, /019|InforU/i, 'השרת חזר לנקוב בשמות ספקים');
  for (const m of fn.matchAll(/f?"([^"]*ה-SMS לא יוצאים[^"]*)"/g)) assert.equal(neutralSmsProviders(m[1]), m[1]);
});

test('כרטיס ישן (שמור ב-DB) עם שמות ספקים ⇒ התצוגה מנקה — «ספק ה-SMS» בלבד', () => {
  const out = neutralSmsProviders(LEGACY);
  assert.doesNotMatch(out, NAMES);
  assert.match(out, /^ה-SMS לא יוצאים: ספק ה-SMS נכשל מאז 05\.12 18:40 \(7 ניסיונות\)\./);
  assert.match(out, /ייצאו לבד כשספק ה-SMS יחזור\./);
  assert.doesNotMatch(out, / {2}|\( *\)/, 'רווחים כפולים / סוגריים ריקים');
  const acct = 'ה-SMS לא יוצאים: ספק ה-SMS דחה את החשבון מאז 05.12 18:40 (7 ניסיונות) — בדקו את חשבון ה-SMS או פנו לספק.';
  assert.equal(neutralSmsProviders(acct), acct);
});

test('systemNotices: כרטיס sms_outage ב-/app — הכותרת מ-KIND והגוף בלי שמות; כרטיס אחר לא נוגעים בגוף', () => {
  const [n] = systemNotices([{ id: 1, customer_id: null, direction: 'system', channel: 'owner', body: LEGACY, intent: 'sms_outage', created_at: '' }]);
  assert.equal(n.title, KIND.sms_outage.title);
  assert.doesNotMatch(n.body, NAMES);
  const [o] = systemNotices([{ id: 2, customer_id: null, direction: 'system', channel: 'owner', body: 'ספק 019 לא מסר', intent: 'sms_undelivered', created_at: '' }]);
  assert.equal(o.body, 'ספק 019 לא מסר');
});

test('הגנת-מקור /ui: רשימות עם «הצגת עוד» (lpage) ולא map על כל הפריטים', () => {
  for (const k of ['ol', 'cm', 'ds', 'pl', 'ni']) assert.ok(ui.includes(`id="${k}More"`), `#${k}More חסר`);
  assert.doesNotMatch(ui, /\$\("#(ol|cm|ds|pl)List"\)\.innerHTML=(olItems|cmItems|dsItems|plItems)\.map/);
  assert.match(ui, /function niOf\(rows\)[\s\S]*NT\.smsRewrites/);
});
