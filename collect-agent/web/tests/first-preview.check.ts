// R6 (Grok 21.12): מסך ראשון = תצוגה מקדימה, בלי שליחה. מתי הכרטיס מוצג, איזו הודעה מוצגת כדוגמה,
// ושהכרטיס עצמו לא שולח (אין בו קריאה ל-approve/dispatch — רק preview לקריאה).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { FIRST_PREVIEW_HEAD, FIRST_PREVIEW_PROMISE, firstPreviewMode, pickSample } from '../src/lib/firstPreview.ts';

test('R6: מוצג רק במצב חי וכל עוד לא יצאה אף תזכורת', () => {
  assert.equal(firstPreviewMode({ live: true, remindersSent: 0, queueLen: 3 }), 'preview');
  assert.equal(firstPreviewMode({ live: true, remindersSent: 1, queueLen: 3 }), null);
  assert.equal(firstPreviewMode({ live: false, remindersSent: 0, queueLen: 3 }), null);
  // שרת ישן בלי השדה — לא מנחשים «עוד לא נשלח»
  assert.equal(firstPreviewMode({ live: true, remindersSent: undefined, queueLen: 3 }), null);
});

test('R6: אין תור אבל רשימת פתוחות ממתינה ⇒ הסבר; אין כלום ⇒ לא מוצג', () => {
  assert.equal(firstPreviewMode({ live: true, remindersSent: 0, queueLen: 0, openUnreviewed: 4 }), 'waiting');
  assert.equal(firstPreviewMode({ live: true, remindersSent: 0, queueLen: 0, openUnreviewed: 0 }), null);
  assert.equal(firstPreviewMode({ live: true, remindersSent: 0, queueLen: 0 }), null);
});

test('R6: הדוגמה — SMS קודם, אחרת מייל, הודעה ריקה לא נחשבת', () => {
  const sms = { channel: 'sms' as const, to: '050', body: 'שלום' };
  const mail = { channel: 'email' as const, to: 'a@b', body: 'שלום במייל' };
  assert.equal(pickSample([mail, sms]), sms);
  assert.equal(pickSample([mail]), mail);
  assert.equal(pickSample([{ ...sms, body: '  ' }, mail]), mail);
  assert.equal(pickSample([]), null);
  assert.equal(pickSample(undefined), null);
});

test('R6: נוסח ההבטחה כמו במחקר', () => {
  assert.match(FIRST_PREVIEW_HEAD, /ככה ייראו התזכורות/);
  assert.match(FIRST_PREVIEW_PROMISE, /אף תזכורת לא נשלחת עד שתאשר\/י אותה/);
  assert.doesNotMatch(FIRST_PREVIEW_PROMISE, /שום דבר|כלום|אף הודעה/);   // ⚖️ משפט 22.12
});

test('R6 הגנת-מקור: הכרטיס רק קורא תצוגה — לא מאשר ולא שולח', () => {
  const src = readFileSync(new URL('../src/components/FirstPreviewCard.tsx', import.meta.url), 'utf8');
  assert.match(src, /api\.preview\(/);
  assert.doesNotMatch(src, /api\.(approve|dispatch|send|bulk)\w*\(/);
  const dash = readFileSync(new URL('../src/pages/Dashboard.tsx', import.meta.url), 'utf8');
  assert.match(dash, /<FirstPreviewCard /);
});

// גבי עיצוב 23.12: R6 גם ב-/ui — אותו נוסח (מוזרק), אחרי כרטיס הפתוחות («למעלה» נכון), בלי אישור/שליחה בכרטיס
test('/ui: נוסח מוזרק, מיקום אחרי #ol, בלי approve/dispatch', async () => {
  const { readFileSync } = await import('node:fs');
  const { noticesData } = await import('../scripts/sync-ui-notices.ts');
  const fp = await import('../src/lib/firstPreview.ts');
  assert.deepEqual(noticesData().firstPreview,
    { head: fp.FIRST_PREVIEW_HEAD, promise: fp.FIRST_PREVIEW_PROMISE, wait: fp.FIRST_PREVIEW_WAIT, cta: fp.FIRST_PREVIEW_CTA, sample: fp.FIRST_PREVIEW_SAMPLE });
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.ok(ui.includes(JSON.stringify(fp.FIRST_PREVIEW_PROMISE)), 'הריצו scripts/sync-ui-notices.ts');
  const ol = ui.indexOf('id="olErr"'), sec = ui.indexOf('<section class="card" id="fp"');
  assert.ok(ol > 0 && sec > ol, 'הכרטיס חייב לבוא אחרי רשימת הפתוחות (הנוסח אומר «למעלה»)');
  const fn = ui.slice(ui.indexOf('function drawFirst('), ui.indexOf('$("#fpOpen").addEventListener'));
  const click = ui.slice(ui.indexOf('$("#fpOpen").addEventListener'), ui.indexOf('\n', ui.indexOf('$("#fpOpen").addEventListener')));
  assert.match(fn, /fpT\.sent!==0\?null/, 'רק כל עוד לא יצאה תזכורת (שרת ישן ⇒ לא מוצג)');
  for (const s of [fn, click]) assert.doesNotMatch(s, /approve|dispatch|method:"POST"/);
});
