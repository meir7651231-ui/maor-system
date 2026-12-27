// גבי עיצוב 27.12 (905 ג · backend confirm_full · הנחיית ראש-הצוות): שליחה ראשונה false ⇒ 409 ⇒ «לאשר: #N שולם במלואו?
// (לדבריו/ה נשארו X ₪)» ⇒ true ⇒ הודעה עם «ביטול» (unmark-paid, בעל העסק בלבד).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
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
