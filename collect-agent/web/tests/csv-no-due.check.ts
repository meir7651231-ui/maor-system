// מנהל 682: `no_due` מתוצאת ייבוא ה-CSV מוצג במסך ההגדרות (BACKLOG 681 → מעצב). הלוגיקה הטהורה + מגן מקור על החיווט.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dueGuessedNotice, noDueNotice, NO_DUE_MAX_SHOWN } from '../src/lib/csvNoDue.ts';

test('אין מה להציג: שדה חסר (שרת ישן) / null / רשימה ריקה / לא מערך', () => {
  for (const v of [undefined, null, [], 'x' as unknown as string[], {} as unknown as string[]]) assert.equal(noDueNotice(v, 5), null);
});

test('יחיד / רבים בכותרת', () => {
  assert.equal(noDueNotice(['9601'], 3)!.headline, 'חשבונית אחת נקלטה בלי מועד תשלום — לא תצא עליה תזכורת');
  assert.equal(noDueNotice(['9601', '9602', '9603'], 7)!.headline, '3 חשבוניות נקלטו בלי מועד תשלום — לא תצא עליהן תזכורת');
});

test('הנחיה: כל הקובץ בלי מועד ⇒ שם העמודה; חלק מהשורות ⇒ למלא את התאים', () => {
  assert.match(noDueNotice(['1', '2'], 2)!.hint, /עמודת המועד בקובץ לא זוהתה/);
  assert.match(noDueNotice(['1', '2'], 5)!.hint, /^מלאו בשורות האלה/);
  // שורה יחידה: אי אפשר לדעת אם העמודה או התא ⇒ לא טוענים «העמודה לא זוהתה»
  assert.match(noDueNotice(['1'], 1)!.hint, /^מלאו בשורות האלה/);
  for (const n of [noDueNotice(['1', '2'], 2)!, noDueNotice(['1'], 4)!]) assert.match(n.hint, /«תאריך לתשלום».*«תאריך פירעון»/);
});

test('רשימה ארוכה נחתכת, והיתרה נספרת', () => {
  const many = Array.from({ length: NO_DUE_MAX_SHOWN + 5 }, (_, i) => String(9000 + i));
  const n = noDueNotice(many, 100)!;
  assert.equal(n.count, NO_DUE_MAX_SHOWN + 5);
  assert.deepEqual(n.shown, many.slice(0, NO_DUE_MAX_SHOWN));
  assert.equal(n.more, 5);
  const exact = noDueNotice(many.slice(0, NO_DUE_MAX_SHOWN), 100)!;
  assert.equal(exact.more, 0); assert.equal(exact.shown.length, NO_DUE_MAX_SHOWN);
  assert.equal(noDueNotice(many, 100, 0)!.shown.length, 1);   // max לא חוקי ⇒ לפחות אחד
});

test('מספר ריק / לא מחרוזת ⇒ «(ללא מספר)», לא שורה ריקה ולא קריסה', () => {
  assert.deepEqual(noDueNotice(['', '  ', null, 12, { a: 1 }], 9)!.shown, ['(ללא מספר)', '(ללא מספר)', '(ללא מספר)', '12', '(ללא מספר)']);
});

test('מגן מקור: Settings מציג את no_due דרך noDueNotice, כאזהרה (role=alert) עם testid', () => {
  const src = readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8');
  assert.match(src, /noDueNotice\(csv\.no_due, csv\.imported\)/);
  assert.match(src, /data-testid="csv-no-due"/);
  assert.match(src, /role="alert"[^>]*data-testid="csv-no-due"/);
  assert.match(src, /no_due\?: string\[\]/);   // הטיפוס של מצב המסך כולל את השדה
});

// גבי עיצוב 8.12 (מקשר; חיבורים 3a8f8b1a): due_guessed — עמודה עמומה שפורשה כמועד
test('due_guessed: שם העמודה ⇒ שורה ברורה עם שם העמודה ומה לבדוק; ריק/חסר/לא-מחרוזת ⇒ null', () => {
  const n = dueGuessedNotice('תאריך תשלום')!;
  assert.equal(n.headline, 'העמודה «תאריך תשלום» נקראה כמועד התשלום — התאריך שעד אליו הלקוח צריך לשלם');
  assert.match(n.hint, /ולא התאריך שבו כבר שולם/);
  assert.match(n.hint, /«תאריך לתשלום»/);
  for (const v of ['', '   ', undefined, null, 7, {}]) assert.equal(dueGuessedNotice(v), null, String(v));
  assert.equal(dueGuessedNotice('  payment   date ')!.column, 'payment date');
  assert.ok(dueGuessedNotice('x'.repeat(500))!.column.length <= 60, 'שם ארוך מקוצץ');
  assert.doesNotMatch(n.headline + n.hint, /due|CSV|parse|פורש|header|כותרת/i, 'בלי ז׳רגון');
});
test('הגנת-מקור: מסך הייבוא מציג due_guessed (api.ts + Settings)', () => {
  const api = readFileSync(new URL('../src/api.ts', import.meta.url), 'utf8');
  const st = readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8');
  assert.match(api, /due_guessed\?: string/);
  assert.match(st, /dueGuessedNotice\(csv\.due_guessed\)/);
  assert.match(st, /data-testid="csv-due-guessed"/);
});
