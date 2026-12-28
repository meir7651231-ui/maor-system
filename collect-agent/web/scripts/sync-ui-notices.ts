// גבי עיצוב 8.12: /ui (app/ui.html — קובץ סטטי בלי build) מציג את כרטיסי «דורש טיפול שלך» כמו /app/. כדי שלא יהיו
// שתי טבלאות שנפרדות זו מזו — הטבלה נוצרת מכאן ומוזרקת בין הסמנים. בדיקת סנכרון: tests/ui-notices.check.ts.
// הרצה: node --experimental-strip-types scripts/sync-ui-notices.ts   (מתוך web/)
import { readFileSync, writeFileSync } from 'node:fs';
import { FIRST_PREVIEW_CTA, FIRST_PREVIEW_HEAD, FIRST_PREVIEW_PROMISE, FIRST_PREVIEW_SAMPLE, FIRST_PREVIEW_WAIT } from '../src/lib/firstPreview.ts';
import { ACT_CARDS, CUT_NOT_SENT_TITLE, INBOUND_ORPHANS, KIND, SOFT_NO_CONTACT_KIND, SOFT_NO_CONTACT_STAFF_HINT, UI_DECIDE_IN_APP, UNVERIFIED_EMAIL_LINE, URGENT_ORPHANS } from '../src/lib/notices.ts';
import { OWNER_ONLY_NOTICES } from '../src/lib/roles.ts';
import { BADGES, PAID_HEDGED_LABEL, PAYMENT_DOUBT_LABEL, STATED_REMAINDER_LABEL } from '../src/lib/cardTags.ts';
import { SENDER_GOLIVE_BLOCK, SENDER_STATE_TEXT } from '../src/lib/settings.ts';
import { NEED_FULL_HINT, closedFullToast, confirmFullLabel, UNDO_PAID_LABEL, undonePaidToast } from '../src/lib/paidClaim.ts';
import { INVALID_INPUT, VALIDATION_FIELD_HE } from '../src/lib/failure.ts';
import { LAPSED_TPL, LAPSED_AMT } from '../src/lib/promiseLapsed.ts';
import { FOOTER_HINT } from '../src/lib/footerHint.ts';
import { SHARED_RESUME_TPL } from '../src/lib/sharedResume.ts';
import { WRONG_ACCOUNT_TPL } from '../src/lib/wrongAccount.ts';
import { HELD_AUDIT_LABEL, HELD_NO_RESUME, HELD_RESUME_LABEL } from '../src/lib/plans.ts';

export const BEGIN = '/*NOTICES:BEGIN*/';
export const END = '/*NOTICES:END*/';
export function noticesData() {
  return { kind: KIND, act: [...ACT_CARDS], orphans: [...INBOUND_ORPHANS], urgent: [...URGENT_ORPHANS],
    decide: [...UI_DECIDE_IN_APP], softNoContact: { ...SOFT_NO_CONTACT_KIND, staffHint: SOFT_NO_CONTACT_STAFF_HINT }, ownerOnly: [...OWNER_ONLY_NOTICES], unverified: UNVERIFIED_EMAIL_LINE, cutNotSent: CUT_NOT_SENT_TITLE,
    badges: BADGES.map(({ tag, label, title, tone }) => ({ tag, label, title, tone })),
    remLabel: STATED_REMAINDER_LABEL,
    hedgedLabel: PAID_HEDGED_LABEL,
    // גבי עיצוב 27.12 (905 ג): אותו נוסח כמו /app — אישור עם הסכום, הודעת סגירה, «ביטול» (ממלאים {num} / {amt})
    paidConfirm: confirmFullLabel('{num}', '{amt}'), paidConfirmBare: confirmFullLabel('{num}'),
    paidClosed: closedFullToast('{num}', '{amt}'), paidUndone: undonePaidToast('{num}'), undoLabel: UNDO_PAID_LABEL,   // גבי עיצוב 27.12: כותרת טענה רכה «אני חושבת ששילמתי»
    doubtLabel: PAYMENT_DOUBT_LABEL,   // גבי עיצוב 26.12 (§15): כותרת כרטיס ספק-בתשלום — אותו נוסח כמו /app
    sender: SENDER_STATE_TEXT,
    senderGolive: SENDER_GOLIVE_BLOCK,   // גבי עיצוב 26.12 (R5/H3): «העלייה לאוויר חסומה עד האימות» — אותו נוסח כמו /app
    needFull: NEED_FULL_HINT,   // גבי עיצוב 26.12 (905 ג): 409 needs ⇒ מה עושים — אותו נוסח כמו /app   // גבי עיצוב 25.12 (R5/H3): ✅ / ⏳ ב-/ui — אותו נוסח כמו /app
    // גבי עיצוב 15.12 (מנהל 785): הסבר שדה-שדה ל-422 של בדיקת הקלט — אותה טבלה כמו validationText ב-/app/
    validation: { fields: VALIDATION_FIELD_HE, generic: INVALID_INPUT },
    // גבייה עיצוב (מבקר 333): הבטחה שעבר מועדה בלי תשלום — אותו נוסח כמו /app/ (promiseLapsed.ts)
    lapsed: LAPSED_TPL, lapsedAmt: LAPSED_AMT, wrongAccount: WRONG_ACCOUNT_TPL, sharedResume: SHARED_RESUME_TPL, footerHint: FOOTER_HINT,
    planHeld: { noResume: HELD_NO_RESUME, resume: HELD_RESUME_LABEL, audit: HELD_AUDIT_LABEL },
    // גבי עיצוב 23.12 (R6 ב-/ui): «ככה ייראו התזכורות» — אותו נוסח כמו /app/ (firstPreview.ts, ⚖️ משפט 22.12)
    firstPreview: { head: FIRST_PREVIEW_HEAD, promise: FIRST_PREVIEW_PROMISE, wait: FIRST_PREVIEW_WAIT, cta: FIRST_PREVIEW_CTA, sample: FIRST_PREVIEW_SAMPLE } };
}
export const block = () => `${BEGIN}\n// נוצר מ-web/src/lib/notices.ts ע״י web/scripts/sync-ui-notices.ts — לא לערוך ידנית\nconst NT=${JSON.stringify(noticesData())};\n${END}`;

if (process.argv[1]?.endsWith('sync-ui-notices.ts')) {
  const p = new URL('../../app/ui.html', import.meta.url);
  const ui = readFileSync(p, 'utf8'), a = ui.indexOf(BEGIN), b = ui.indexOf(END);
  if (a < 0 || b < a) throw new Error('הסמנים NOTICES:BEGIN/END לא נמצאו ב-app/ui.html');
  writeFileSync(p, ui.slice(0, a) + block() + ui.slice(b + END.length));
  console.log('app/ui.html: טבלת הכרטיסים עודכנה');
}
