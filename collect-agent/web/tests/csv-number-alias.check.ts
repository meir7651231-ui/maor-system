// מנהל 744 (743 → frontend): `number_aliases` מתוצאת ייבוא ה-CSV מוצג במסך ההגדרות. לוגיקה טהורה + מגן מקור על החיווט.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { numberAliasNotice, NUMBER_ALIAS_MAX_SHOWN } from '../src/lib/csvNumberAlias.ts';

test('אין מה להציג: שדה חסר (שרת ישן) / null / רשימה ריקה / לא מערך', () => {
  for (const v of [undefined, null, [], 'x', {}, 7]) assert.equal(numberAliasNotice(v), null, String(v));
});

test('יחיד / רבים בכותרת, והזוגות נשמרים בסדר', () => {
  const one = numberAliasNotice([{ file: '1001', existing: '01001' }])!;
  assert.equal(one.count, 1);
  assert.equal(one.headline, 'חשבונית אחת בקובץ זוהתה כחשבונית שכבר קיימת אצל גבי — היא עודכנה, ולא נוסף חוב חדש');
  assert.deepEqual(one.shown, [{ file: '1001', existing: '01001' }]);
  const two = numberAliasNotice([{ file: '1001', existing: '01001' }, { file: '007', existing: '7' }])!;
  assert.equal(two.headline, '2 חשבוניות בקובץ זוהו כחשבוניות שכבר קיימות אצל גבי — הן עודכנו, ולא נוסף חוב חדש');
  assert.deepEqual(two.shown.map(p => p.file), ['1001', '007']);
});

test('ההנחיה מסבירה למה ומה לעשות אם זה שגוי — בלי ז׳רגון', () => {
  const n = numberAliasNotice([{ file: '1', existing: '01' }])!;
  assert.match(n.hint, /אפסים בהתחלה/);
  assert.match(n.hint, /תקנו את המספר בקובץ וייבאו שוב/);
  assert.doesNotMatch(n.headline + n.hint, /alias|CSV|parse|מיפוי|רשומה|DB/i);
});

test('זוג פגום מדולג: צד חסר / ריק / לא-אובייקט / שני הצדדים זהים; מספר כ-number מתקבל', () => {
  const n = numberAliasNotice([null, 'x', { file: '', existing: '5' }, { file: '5' }, { file: '9', existing: '9' },
    { file: 12, existing: '012' }, { file: ' 3 ', existing: '003' }, { file: {}, existing: [] }])!;
  assert.deepEqual(n.shown, [{ file: '12', existing: '012' }, { file: '3', existing: '003' }]);
  assert.equal(n.count, 2);
  assert.equal(numberAliasNotice([{ file: '9', existing: '9' }, null]), null, 'אף זוג תקין ⇒ null');
});

test('רשימה ארוכה נחתכת והיתרה נספרת; max לא חוקי ⇒ לפחות אחד; מספר ארוך מקוצץ', () => {
  const many = Array.from({ length: NUMBER_ALIAS_MAX_SHOWN + 4 }, (_, i) => ({ file: String(100 + i), existing: '0' + (100 + i) }));
  const n = numberAliasNotice(many)!;
  assert.equal(n.count, NUMBER_ALIAS_MAX_SHOWN + 4);
  assert.equal(n.shown.length, NUMBER_ALIAS_MAX_SHOWN);
  assert.equal(n.more, 4);
  assert.equal(numberAliasNotice(many.slice(0, NUMBER_ALIAS_MAX_SHOWN))!.more, 0);
  assert.equal(numberAliasNotice(many, 0)!.shown.length, 1);
  assert.equal(numberAliasNotice(many, NaN)!.shown.length, NUMBER_ALIAS_MAX_SHOWN);
  assert.ok(numberAliasNotice([{ file: '1'.repeat(500), existing: '0' + '1'.repeat(500) }])!.shown[0].file.length <= 40);
});

test('מגן מקור: api.ts מצהיר על השדה, Settings מציג אותו דרך numberAliasNotice עם testid, role=status ומספרים ב-LTR', () => {
  const api = readFileSync(new URL('../src/api.ts', import.meta.url), 'utf8');
  const st = readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8');
  assert.match(api, /number_aliases\?: \{ file: string; existing: string \}\[\]/);
  assert.match(st, /number_aliases\?: \{ file: string; existing: string \}\[\]/);   // הטיפוס של מצב המסך
  assert.match(st, /numberAliasNotice\(csv\.number_aliases\)/);
  assert.match(st, /role="status"[^>]*data-testid="csv-number-aliases"/);
  const block = st.slice(st.indexOf('numberAliasNotice(csv.number_aliases)'));
  assert.match(block.slice(0, 900), /dir="ltr"/);
});
