// גבי עיצוב 20.12 — H10 · R4 (G6): כיסוי פרטי קשר אחרי סנכרון/ייבוא. בלי זה בעל העסק רואה «פחות תזכורות» ולא יודע למה.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { coverageNotice } from '../src/lib/contactCoverage.ts';

test('נוסח R4: «מתוך N פתוחות: X עם נייד · Y מייל בלבד · Z בלי פרטי קשר»', () => {
  const c = coverageNotice({ invoices: 10, sms: 6, email_only: 3, none: 1 })!;
  assert.equal(c.line, 'מתוך 10 חשבוניות פתוחות: 6 עם נייד · 3 מייל בלבד · 1 בלי פרטי קשר');
  assert.equal(c.tone, 'warn');
});

test('Z>0 ⇒ רמז: לא תצא תזכורת + איך משלימים (מקור, CSV, קווי)', () => {
  const h = coverageNotice({ invoices: 5, sms: 2, email_only: 0, none: 3 })!.hint!;
  assert.match(h, /^ל-3 החשבוניות בלי פרטי קשר לא תצא תזכורת/);
  assert.match(h, /במערכת החשבוניות/); assert.match(h, /CSV/); assert.match(h, /קווי/);
  assert.match(coverageNotice({ invoices: 1, sms: 0, email_only: 0, none: 1 })!.hint!, /^לחשבונית אחת בלי פרטי קשר/);
  assert.match(coverageNotice({ invoices: 1, sms: 0, email_only: 0, none: 1 })!.line, /^מתוך חשבונית פתוחה אחת:/);
});

test('Z=0 ⇒ בלי רמז, טון רגיל', () => {
  const c = coverageNotice({ invoices: 4, sms: 4, email_only: 0, none: 0 })!;
  assert.equal(c.hint, null); assert.equal(c.tone, 'ok');
});

test('שרת ישן / תשובה פגומה / אין פתוחות ⇒ null (לא מציגים «מתוך 0»)', () => {
  for (const v of [null, undefined, {}, { invoices: 0, sms: 0, email_only: 0, none: 0 }, { invoices: -3 }, { invoices: 'x' } as never])
    assert.equal(coverageNotice(v), null, JSON.stringify(v));
  assert.match(coverageNotice({ invoices: 2, sms: NaN, email_only: 1, none: 1 } as never)!.line, /: 0 עם נייד/);
});

test('הגנת-מקור: api.ts + שני משטחים בהגדרות (אחרי ייבוא ומצב קיים)', () => {
  const a = readFileSync(new URL('../src/api.ts', import.meta.url), 'utf8');
  assert.match(a, /contactCoverage: \(\) => j<ContactCoverage>\('\/contact-coverage'\)/);
  assert.match(a, /contacts\?: ContactCoverage \| null/);
  const s = readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8');
  assert.match(s, /<CoverageBox c=\{csv\.contacts\} testid="csv-contacts" \/>/);
  assert.match(s, /\{!csv && <CoverageBox c=\{cov\} testid="source-contacts" \/>\}/);
  assert.match(s, /api\.contactCoverage\(\)/);
  const py = readFileSync(new URL('../../app/main.py', import.meta.url), 'utf8');
  assert.ok(py.includes('@app.get("/contact-coverage"') && py.includes('"contacts": r.get("contacts")'));
});

// גבי עיצוב 21.12 (Grok · H10 R4 «לפני המעבר על הרשימה»): הכיסוי מחובר גם למסך הבית — לא רק להגדרות.
test('מסך הבית: CoverageBox warnOnly ליד התור, נטען בכניסה ובכל רענון (dataSeq)', () => {
  const d = readFileSync(new URL('../src/pages/Dashboard.tsx', import.meta.url), 'utf8');
  assert.match(d, /<CoverageBox c=\{cov\} testid="home-contacts" warnOnly/);
  assert.match(d, /api\.contactCoverage\(\)[\s\S]{0,200}\}, \[live, dataSeq\]\);/);
  assert.match(d, /href="#\/settings"/);
  const box = readFileSync(new URL('../src/components/CoverageBox.tsx', import.meta.url), 'utf8');
  assert.match(box, /warnOnly && cn\.tone !== 'warn'/);   // Z=0 ⇒ אין רעש במסך הבית
  // הקופסה אחת לשני המסכים — לא עותק שני בהגדרות
  assert.doesNotMatch(readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8'), /function CoverageBox/);
});
