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

/** הגוף כפי שהשרת כותב אותו (app/service.py check_sms_outage) — אם הנוסח בשרת ישתנה, הבדיקה תיפול ותתעדכן. */
function serverBody(): string {
  const m = /body = \(f"(ה-SMS לא יוצאים: שני ספקי[^"]*)"\s*f"([^"]*)"\s*"([^"]*)"\)/.exec(svc);
  assert.ok(m, 'הנוסח של check_sms_outage בשרת השתנה — לעדכן את SMS_PROVIDER_REWRITES ואת הבדיקה');
  return (m[1] + m[2] + m[3]).replace('{since:%d.%m %H:%M}', '05.12 18:40').replace("{o['failures']}", '7');
}

test('הגנת-מקור: גוף השרת נוקב בשמות ספקים, והתצוגה מנקה אותם — «ספק ה-SMS» בלבד', () => {
  const raw = serverBody();
  assert.match(raw, /019/);
  const out = neutralSmsProviders(raw);
  assert.doesNotMatch(out, NAMES);
  assert.match(out, /^ה-SMS לא יוצאים: ספק ה-SMS נכשל מאז 05\.12 18:40 \(7 ניסיונות\)\./);
  assert.match(out, /ייצאו לבד כשספק ה-SMS יחזור\./);
  assert.doesNotMatch(out, / {2}|\( *\)/, 'רווחים כפולים / סוגריים ריקים');
  // ניסוח חשבון (account) כבר נייטרלי — לא משתנה
  const acct = 'ה-SMS לא יוצאים: ספק ה-SMS דחה את החשבון מאז 05.12 18:40 (7 ניסיונות) — בדקו את חשבון ה-SMS או פנו לספק.';
  assert.equal(neutralSmsProviders(acct), acct);
});

test('systemNotices: כרטיס sms_outage ב-/app — הכותרת מ-KIND והגוף בלי שמות; כרטיס אחר לא נוגעים בגוף', () => {
  const [n] = systemNotices([{ id: 1, customer_id: null, direction: 'system', channel: 'owner', body: serverBody(), intent: 'sms_outage', created_at: '' }]);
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
