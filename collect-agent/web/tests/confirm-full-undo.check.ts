// גבי עיצוב 27.12 (905 ג · backend confirm_full · הנחיית ראש-הצוות): שליחה ראשונה false ⇒ 409 ⇒ «לאשר: #N שולם במלואו?
// (לדבריו/ה נשארו X ₪)» ⇒ true ⇒ הודעה עם «ביטול» (unmark-paid, בעל העסק בלבד).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { noticesData } from '../scripts/sync-ui-notices.ts';
import { canUndoPaid, closedFullToast, confirmFullLabel, statedFromNeed, UNDO_PAID_LABEL, undonePaidToast } from '../src/lib/paidClaim.ts';

const src = (p: string) => readFileSync(new URL(p, import.meta.url), 'utf8');
const NB = '\u00a0';

test('statedFromNeed: הסכום מתוך הודעת השרת — ומבנה ההודעה בשרת עדיין תואם', () => {
  assert.equal(statedFromNeed('הלקוח/ה כתב/ה שנשארו 300 ₪. «שולם» סוגר את כל החשבונית — לאשר סגירה מלאה?'), '300 ₪');
  assert.equal(statedFromNeed('הלקוח/ה כתב/ה שנשארו רבע (כ-863 ₪). «שולם» סוגר…'), 'רבע (כ-863 ₪)');
  assert.equal(statedFromNeed('משהו אחר'), null);
  assert.equal(statedFromNeed(null), null);
  assert.match(src('../../app/service.py'), /ValueError\(f"הלקוח\/ה כתב\/ה שנשארו \{stated\}\. «שולם» סוגר/);
});

test('תוויות: אישור, הודעת סגירה, ביטול', () => {
  assert.equal(confirmFullLabel('2002', '300 ₪'), `לאשר: \u2068#2002\u2069 שולם במלואו? (לדבריו/ה נשארו 300${NB}₪)`);
  assert.equal(confirmFullLabel('2002', null), 'לאשר: \u2068#2002\u2069 שולם במלואו?');
  assert.equal(closedFullToast('2002', '300 ₪'), `✓ \u2068#2002\u2069 נסגר במלואו — לדבריו/ה נשארו 300${NB}₪`);
  assert.equal(UNDO_PAID_LABEL, 'ביטול');
  assert.match(undonePaidToast('2002'), /\u2068#2002\u2069 חזרה לגבייה/);
  assert.equal(canUndoPaid({ kind: 'owner' }), true);
  assert.equal(canUndoPaid({ kind: 'user', owner: true }), true);
  assert.equal(canUndoPaid({ kind: 'user' }), false);
  assert.equal(canUndoPaid(null), false);
});

test('חיווט: api.unmarkPaid · store מציע ביטול רק מעל יתרה מוצהרת ולבעלים · App מציג כפתור 44px · שני המסכים', () => {
  assert.match(src('../src/api.ts'), /unmarkPaid: \(iid: number\) => j<unknown>\(`\/invoices\/\$\{iid\}\/unmark-paid`, \{ method: 'POST' \}\)/);
  const store = src('../src/store.tsx');
  assert.match(store, /if \(canUndoPaid\(me\)\) showToastAction\(closedFullToast\(num, stated\), UNDO_PAID_LABEL/);
  assert.match(store, /await api\.unmarkPaid\(Number\(id\)\)/);
  assert.match(src('../src/App.tsx'), /data-testid="toast-action"[^>]*\n?[^>]*min-h-11/);
  assert.match(src('../src/pages/Invoices.tsx'), /confirmFullLabel\(i\.number, statedFromNeed\(needFull\.msg\)\)/);
  assert.match(src('../src/pages/Inbox.tsx'), /confirmFullLabel\(i\.number, statedFromNeed\(srvMsg\) \?\? remainder\)/);
});

test('/ui: אותו נוסח (NT), 409 ⇒ אישור חמוש, הודעת סגירה עם «ביטול» לבעלים בלבד, הסתרה ביציאה', () => {
  const nt = noticesData();
  assert.equal(nt.paidConfirm, confirmFullLabel('{num}', '{amt}'));
  assert.equal(nt.paidConfirmBare, confirmFullLabel('{num}'));
  assert.equal(nt.paidClosed, closedFullToast('{num}', '{amt}'));
  assert.equal(nt.paidUndone, undonePaidToast('{num}'));
  assert.equal(nt.undoLabel, UNDO_PAID_LABEL);
  const ui = src('../../app/ui.html');
  assert.match(ui, /const NT=\{[^\n]*"paidConfirm":/);
  assert.match(ui, /b\.dataset\.armed="1";b\.disabled=busy;b\.dataset\.full="1";b\.dataset\.amt=pdAmt\(err\.message\)/);
  assert.match(ui, /u\.hidden=isStaff\(\)/);
  assert.match(ui, /`\/invoices\/\$\{u\.dataset\.iid\}\/unmark-paid`/);
  assert.match(ui, /\$\("#pdDone"\)\.hidden=true;olItems=\[\]/);
  assert.match(ui, /function pdAmt\(m\)\{const x=\/שנשארו\\s\+\(\.\+\?\)\\\.\\s\*«\/\.exec/);
});

// גבי עיצוב 27.12 (שאריות 866/867/864): שלושה צ׳יפים — צ׳ק דחוי · צ׳ק שבוטל · הוראת קבע שבוטלה
import { cardBadges, CHECK_VOIDED_TAG, POSTDATED_CHECK_TAG, STANDING_ORDER_CANCELLED_TAG } from '../src/lib/cardTags.ts';
test('צ׳יפים: 📅 צ׳ק דחוי · 🚫 צ׳ק שבוטל · 🔁 הוראת קבע בוטלה — warn, עם הסבר, ב-NT וב-_CARD_TAGS', () => {
  const want: [string, string][] = [[POSTDATED_CHECK_TAG, '📅 צ׳ק דחוי — עוד לא נפרע'], [CHECK_VOIDED_TAG, '🚫 צ׳ק שבוטל / חזר'],
    [STANDING_ORDER_CANCELLED_TAG, '🔁 הוראת קבע בוטלה']];
  const ct = src('../../app/inbox.py').split('_CARD_TAGS = (')[1].split(')')[0];
  for (const [tag, label] of want) {
    const [b] = cardBadges({ tags: [tag] });
    assert.equal(b.label, label); assert.equal(b.tone, 'warn'); assert.ok(b.title.length > 20);
    assert.ok(noticesData().badges.some(x => x.tag === tag), tag);
    assert.ok(ct.includes(`"${tag}"`), tag);
  }
});
