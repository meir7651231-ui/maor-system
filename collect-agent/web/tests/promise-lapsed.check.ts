// גבייה עיצוב (מבקר 333 — חלק העיצוב): הבטחה שעבר מועדה בלי תשלום מסומנת לבעלים בתור ובתצוגה המקדימה.
// הנוסח ללקוח לא משתנה (החלטת מוצר פתוחה) — כאן רק נוסח הבעלים, ואותו נוסח ב-/app/ וב-/ui.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { lapsedDay, lapsedChip, lapsedNote, LAPSED_CHIP_TPL, LAPSED_NOTE_TPL } from '../src/lib/promiseLapsed.ts';
import { fromDashboard } from '../src/api.ts';
import { noticesData } from '../scripts/sync-ui-notices.ts';

const src = (p: string) => readFileSync(new URL(p, import.meta.url), 'utf8');

test('תאריך ISO ⇒ יום.חודש בלי אפסים מובילים; קלט פגום ⇒ אין סימון', () => {
  assert.equal(lapsedDay('2026-11-13'), '13.11');
  assert.equal(lapsedDay('2026-03-05'), '5.3');
  for (const bad of [undefined, null, '', '13.11.2026', '2026-11-13T00:00', 'x']) assert.equal(lapsedDay(bad as string), null);
  assert.equal(lapsedChip(undefined), null);
  assert.equal(lapsedNote('garbage'), null);
});

test('הצ׳יפ וההערה: התאריך, «עבר בלי תשלום», והבהרה שהתזכורת ללקוח רגילה', () => {
  assert.equal(lapsedChip('2026-11-13'), '💔 הבטיח/ה לשלם עד 13.11 — עבר בלי תשלום');
  const n = lapsedNote('2026-11-13')!;
  assert.match(n, /עד 13\.11/);
  assert.match(n, /המועד עבר בלי תשלום/);
  assert.match(n, /תזכורת רגילה ולא מזכירה את ההבטחה/);
});

test('fromDashboard מעביר promise_lapsed ל-PendingRef — רק כשקיים', () => {
  const d = { invoices: [], today: "2026-12-20" } as unknown as Parameters<typeof fromDashboard>[0];
  const { pendingBy } = fromDashboard(d, [
    { id: 1, invoice_id: 10, block_reason: null, promise_lapsed: '2026-11-13' },
    { id: 2, invoice_id: 11, block_reason: null },
  ]) as unknown as { pendingBy: Map<string, { promiseLapsed?: string }> };
  assert.equal(pendingBy.get('10')?.promiseLapsed, '2026-11-13');
  assert.equal('promiseLapsed' in (pendingBy.get('11') ?? {}), false);
});

test('/ui מקבל את אותן תבניות (sync-ui-notices ⇒ NT.lapsed) וה-HTML מסונכרן', () => {
  assert.deepEqual(noticesData().lapsed, { chip: LAPSED_CHIP_TPL, note: LAPSED_NOTE_TPL });
  const ui = src('../../app/ui.html');
  assert.ok(ui.includes(JSON.stringify(LAPSED_CHIP_TPL)), 'הריצו scripts/sync-ui-notices.ts');
  assert.match(ui, /lapsedTxt\(r,"chip"\)/);
  assert.match(ui, /id="lapsedNote"/);
});

test('מקור: התור והתצוגה המקדימה ב-/app/ מציגים מאותה ספרייה — בלי נוסח שני', () => {
  const dash = src('../src/pages/Dashboard.tsx'), mp = src('../src/components/MessagePreview.tsx');
  assert.match(dash, /data-testid="queue-promise-lapsed"/);
  assert.match(dash, /lapsedChip\(pendingOf\(i\.id\)\?\.promiseLapsed\)/);
  assert.match(mp, /data-testid="mp-promise-lapsed"/);
  assert.match(mp, /lapsedNote\(pending\?\.promiseLapsed\)/);
  for (const s of [dash, mp]) assert.doesNotMatch(s, /עבר בלי תשלום/, 'הנוסח רק ב-promiseLapsed.ts');
});
