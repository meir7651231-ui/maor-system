// גבי עיצוב 20.12 (ממצא שיווק edcae939, H11): תוויות המקורות בהגדרות סתרו את team/market.md §2.6–§2.7 —
// רווחית «סנכרון אוטומטי» (בפועל: תוסף API בתשלום אצלם, ₪199 + מע״מ לחודש) · EZcount «בבדיקה מול הספק» (בפועל: נשלל סופית).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { EZCOUNT_NOTE, RIVHIT_NOTE, SOURCE_EXPLAIN, SOURCE_SYSTEMS } from '../src/lib/settings.ts';

const market = readFileSync(new URL('../../team/market.md', import.meta.url), 'utf8');
const s26 = market.slice(market.indexOf('### 2.6'), market.indexOf('### 2.8'));
const note = (k: string) => SOURCE_SYSTEMS.find(x => x.key === k)!.note;

test('המחקר עדיין אומר את זה (אם ישתנה — לעדכן את התוויות)', () => {
  assert.match(s26, /EZcount דרך API: נשלל סופית/);
  assert.match(s26, /\*\*EZcount\*\* \| ❌ \*\*נשלל סופית\*\*/);
  assert.match(s26, /₪199 \+ מע"מ לחודש/);
  assert.match(s26, /משתמשי ריווחית רק דרך CSV/);
});

test('EZcount: «ייבוא קובץ», לא «בבדיקה» ולא «סנכרון»', () => {
  assert.equal(note('ezcount'), EZCOUNT_NOTE);
  assert.match(EZCOUNT_NOTE, /ייבוא קובץ/);
  assert.doesNotMatch(EZCOUNT_NOTE + SOURCE_EXPLAIN.ezcount, /בבדיקה/);
  assert.doesNotMatch(EZCOUNT_NOTE, /סנכרון/);
  assert.match(SOURCE_EXPLAIN.ezcount!, /אין סנכרון אוטומטי/);
  assert.match(SOURCE_EXPLAIN.ezcount!, /CSV/);
});

test('רווחית: סנכרון אוטומטי רק בתשלום נוסף אצלם, או קובץ; המחיר כמו במחקר', () => {
  assert.equal(note('rivhit'), RIVHIT_NOTE);
  assert.match(RIVHIT_NOTE, /בתשלום נוסף לרווחית/);
  assert.match(RIVHIT_NOTE, /ייבוא קובץ/);
  assert.match(SOURCE_EXPLAIN.rivhit!, /₪199 \+ מע״מ לחודש/);
  assert.match(SOURCE_EXPLAIN.rivhit!, /CSV/);
});

test('בלי ז׳רגון בתווית הקצרה (API / endpoint) — ההסבר המלא גלוי מתחת לבחירה', () => {
  for (const n of [RIVHIT_NOTE, EZCOUNT_NOTE]) assert.doesNotMatch(n, /API|endpoint/i);
  const src = readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8');
  assert.match(src, /data-testid=\{`source-explain-\$\{f\.source_system\}`\}/);
});

test('מסונכרן עם השיווק ברווחית (תוסף בתשלום, אפשר קובץ) — בשני דפי הנחיתה', () => {
  for (const p of ['../src/pages/Landing.tsx', '../../marketing/landing/index.html']) {
    const t = readFileSync(new URL(p, import.meta.url), 'utf8');
    // שיווק 21.12 (משפט 20.12 §5 M-1): על מוצר של צד שלישי מנסחים מצדנו, עם תאריך ומקור — הכוונה זהה (תוסף בתשלום / קובץ)
    assert.ok(t.includes('רווחית: חיבור אוטומטי דרך תוסף בתשלום אצל רווחית (לפי המחירון שלהם, נכון ל-12.2026), או ייבוא קובץ'), p);
  }
});
