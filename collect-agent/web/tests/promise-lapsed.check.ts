// גבייה עיצוב (מבקר 333 — חלק העיצוב): הבטחה שעבר מועדה בלי תשלום מסומנת לבעלים בתור ובתצוגה המקדימה —
// אותו נוסח ב-/app/ וב-/ui. 22.12: הנוסח ללקוח הוטמע (18858748) ומצטט רק תאריך **שנאמר** (17b3ac90, 741/743),
// ולכן גם לבעלים: התאריך שנאמר (promise_said) ולא סוף ההשהיה; בלי תאריך שנאמר ⇒ «ההשהיה נגמרה ב-…».
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { lapsedDay, lapsedChip, lapsedNote, lapsedKey, LAPSED_TPL } from '../src/lib/promiseLapsed.ts';
import { fromDashboard } from '../src/api.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

const src = (p: string) => readFileSync(new URL(p, import.meta.url), 'utf8');

test('תאריך ISO ⇒ יום.חודש בלי אפסים מובילים; קלט פגום ⇒ אין סימון', () => {
  assert.equal(lapsedDay('2026-11-13'), '13.11');
  assert.equal(lapsedDay('2026-03-05'), '5.3');
  for (const bad of [undefined, null, '', '13.11.2026', '2026-11-13T00:00', 'x']) assert.equal(lapsedDay(bad as string), null);
  assert.equal(lapsedChip(undefined), null);
  assert.equal(lapsedChip(undefined, '2026-11-12'), null, 'said בלי הבטחה שפגה ⇒ אין סימון');
  assert.equal(lapsedNote('garbage'), null);
});

test('צ׳יפ: התאריך שנאמר, לא סוף ההשהיה (741/743); בלי תאריך שנאמר ⇒ «ההשהיה נגמרה ב-»', () => {
  assert.equal(lapsedChip('2026-11-13', '2026-11-12'), '💔 הבטיח/ה לשלם עד 12.11 — עבר בלי תשלום');
  assert.equal(lapsedChip('2026-11-13'), '💔 הבטיח/ה לשלם — ההשהיה נגמרה ב-13.11 בלי תשלום');
  assert.equal(lapsedChip('2026-11-13', 'junk'), lapsedChip('2026-11-13'));
});

test('הערה: מה שהתזכורת ללקוח אומרת — לפי השלב ולפי אם נאמר תאריך', () => {
  const said = lapsedNote('2026-11-13', 'plan_offer', '2026-11-12')!;
  assert.match(said, /עד 12\.11 — המועד עבר בלי תשלום/);
  assert.match(said, /מזכירה בנימוס את המועד שציין\/ה/);
  assert.doesNotMatch(said, /13\.11|רגילה/);
  const nodate = lapsedNote('2026-11-13', 'friendly')!;
  assert.match(nodate, /ההשהיה נגמרה ב-13\.11/);
  assert.match(nodate, /בלי תאריך ובלי האשמה/);
  assert.doesNotMatch(nodate, /שציין/);
  assert.match(lapsedNote('2026-11-13', 'final', '2026-11-12')!, /עד 12\.11.*התזכורת האחרונה, והיא לא מזכירה את ההבטחה/);
  assert.match(lapsedNote('2026-11-13', 'final')!, /נגמרה ב-13\.11.*התזכורת האחרונה/);
  assert.deepEqual([lapsedKey('chip', 'final', null), lapsedKey('note', 'final', '2026-11-12'), lapsedKey('note', undefined, null)],
    ['chipNoDate', 'noteFinal', 'noteNoDate']);
});

test('ההערה תואמת את המנוע: השלבים שבהם הנוסח מוחלף = PROMISE_LAPSED_STEPS, ויש נוסח בלי תאריך', () => {
  const tpl = src('../../app/templates.py');
  assert.match(tpl, /PROMISE_LAPSED_STEPS = \("friendly", "plan_offer"\)/, 'המנוע שינה שלבים — לעדכן את lapsedNote');
  assert.match(tpl, /PROMISE_LAPSED_NODATE = Step\(/, 'המנוע הסיר את הנוסח בלי תאריך — לעדכן את noteNoDate');
});

test('fromDashboard מעביר promise_lapsed/promise_said ל-PendingRef — רק כשקיימים', () => {
  const d = { invoices: [], today: "2026-12-20" } as unknown as Parameters<typeof fromDashboard>[0];
  const { pendingBy } = fromDashboard(d, [
    { id: 1, invoice_id: 10, block_reason: null, promise_lapsed: '2026-11-13', promise_said: '2026-11-12' },
    { id: 2, invoice_id: 11, block_reason: null },
  ]) as unknown as { pendingBy: Map<string, { promiseLapsed?: string; promiseSaid?: string }> };
  assert.equal(pendingBy.get('10')?.promiseLapsed, '2026-11-13');
  assert.equal(pendingBy.get('10')?.promiseSaid, '2026-11-12');
  assert.equal('promiseLapsed' in (pendingBy.get('11') ?? {}), false);
  assert.equal('promiseSaid' in (pendingBy.get('11') ?? {}), false);
});

test('/ui מקבל את אותן תבניות (sync-ui-notices ⇒ NT.lapsed) וה-HTML מסונכרן, עם אותה הכרעת NoDate', () => {
  assert.deepEqual(noticesData().lapsed, LAPSED_TPL);
  const ui = src('../../app/ui.html');
  for (const t of Object.values(LAPSED_TPL)) assert.ok(ui.includes(JSON.stringify(t)), 'הריצו scripts/sync-ui-notices.ts');
  assert.match(ui, /lapsedTxt\(r,"chip"\)/);
  assert.match(ui, /NT\.lapsed\[said\?k:k\+"NoDate"\]/);
  assert.match(ui, /r\.promise_said/);
  assert.match(ui, /p\.template_key==="final"\?"noteFinal":"note"/);
  assert.match(ui, /id="lapsedNote"/);
});

test('מקור: התור והתצוגה המקדימה ב-/app/ מציגים מאותה ספרייה — בלי נוסח שני', () => {
  const dash = src('../src/pages/Dashboard.tsx'), mp = src('../src/components/MessagePreview.tsx');
  assert.match(dash, /data-testid="queue-promise-lapsed"/);
  assert.match(dash, /lapsedChip\(pendingOf\(i\.id\)\?\.promiseLapsed, pendingOf\(i\.id\)\?\.promiseSaid, pendingOf\(i\.id\)\?\.promiseAmount\)/);
  assert.match(mp, /data-testid="mp-promise-lapsed"/);
  assert.match(mp, /lapsedNote\(pending\?\.promiseLapsed, step, pending\?\.promiseSaid, pending\?\.promiseAmount\)/);
  for (const s of [dash, mp]) assert.doesNotMatch(s, /עבר בלי תשלום/, 'הנוסח רק ב-promiseLapsed.ts');
});

// גבי עיצוב 23.12 (מבקר 760 בצד הבעלים): הבטחה על חלק מהחוב ⇒ הסכום בצ׳יפ ובהערה; בלי סכום ⇒ ביט-זהה
test('760: promise_amount_text ⇒ «הבטיח/ה לשלם 500 ₪» + «בלי שהסכום שולם במלואו»; בלי ⇒ ללא שינוי; /ui מוזרק', async () => {
  const { lapsedChip, lapsedNote, withAmount, LAPSED_AMT } = await import('../src/lib/promiseLapsed.ts');
  assert.equal(lapsedChip('2026-11-13', '2026-11-12', '500 ₪'), '💔 הבטיח/ה לשלם 500\u00a0₪ עד 12.11 — עבר בלי שהסכום שולם במלואו');
  assert.equal(lapsedChip('2026-11-13', null, '500 ₪'), '💔 הבטיח/ה לשלם 500\u00a0₪ — ההשהיה נגמרה ב-13.11 בלי שהסכום שולם במלואו');
  assert.equal(lapsedChip('2026-11-13', '2026-11-12'), lapsedChip('2026-11-13', '2026-11-12', ''));
  assert.doesNotMatch(lapsedChip('2026-11-13', '2026-11-12')!, /במלואו/);
  for (const step of ['friendly', 'final']) for (const said of ['2026-11-12', null]) {
    const n = lapsedNote('2026-11-13', step, said, '500 ₪')!;
    assert.match(n, /הבטיח\/ה לשלם 500\u00a0₪/); assert.match(n, /בלי שהסכום שולם במלואו/); assert.doesNotMatch(n, /בלי תשלום/);
  }
  assert.equal(lapsedChip(null, '2026-11-12', '500 ₪'), null, 'בלי הבטחה שפגה ⇒ אין סימון');
  assert.equal(withAmount('x', '  '), 'x');
  const { noticesData } = await import('../scripts/sync-ui-notices.ts');
  assert.deepEqual(noticesData().lapsedAmt, LAPSED_AMT);
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(ui, /a=String\(r\.promise_amount_text\|\|""\)\.trim\(\)\.replace\(/);
  assert.match(ui, /NT\.lapsedAmt\.reduce/);
});
