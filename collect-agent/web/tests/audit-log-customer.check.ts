// מנהל 635: יומן פעולות שלב ב׳ — סינון לפי לקוח (#/audit?c=…, קישור מכרטיס הלקוח) + ייצוא CSV של המסונן (בעל העסק).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { auditCsv, auditCsvFileName, auditCustomerHref, auditCustomers, auditView, csvCell, customerParam, filterAudit, type AuditRow } from '../src/lib/auditLog.ts';

const row = (id: number, action: string, detail: unknown = null, actor = 'owner'): AuditRow =>
  ({ id, at: '2026-12-05T09:07:00+02:00', actor, action, detail: detail == null ? null : JSON.stringify(detail) });
const NONE = { group: 'all' as const, attentionOnly: false, q: '' };

test('מזהי לקוח מ-detail: customer · customer_id · customers[] (גם מחרוזת ספרות); זבל ⇒ לא נספר', () => {
  assert.deepEqual(auditCustomers({ customer: 12 }), [12]);
  assert.deepEqual(auditCustomers({ customer_id: '7' }), [7]);
  assert.deepEqual(auditCustomers({ customers: [3, 4, 'x', -1, 1.5], customer: 3 }).sort(), [3, 4]);
  assert.deepEqual(auditCustomers({ customer: 'דנה', draft: 12 }), []);
  assert.deepEqual(auditCustomers(null), []);
});

test('סינון לפי לקוח מדויק — 12 לא תופס 123 או draft:12', () => {
  const vs = [row(1, 'draft_approved', { customer: 12 }), row(2, 'draft_approved', { customer: 123 }),
    row(3, 'draft_approved', { draft: 12 }), row(4, 'conversation', { customers: [5, 12] }), row(5, 'login')].map(auditView);
  assert.deepEqual(filterAudit(vs, { ...NONE, customer: 12 }).map(v => v.id), [1, 4]);
  assert.equal(filterAudit(vs, { ...NONE, customer: null }).length, 5);
  assert.equal(filterAudit(vs, NONE).length, 5);   // בלי השדה — כמו 634
});

test('פרמטר ?c= : רק מספר חיובי; אחרת אין סינון (לא «אפס תוצאות»)', () => {
  assert.equal(customerParam('12'), 12);
  for (const bad of [null, '', '0', '-3', '1.5', 'abc', '12abc']) assert.equal(customerParam(bad), null, String(bad));
  assert.equal(auditCustomerHref(12), '#/audit?c=12');
});

test('CSV: BOM + CRLF + כותרות, הפרטים הגולמיים במלואם, הגנת נוסחה וציטוט', () => {
  const long = 'x'.repeat(200);
  const csv = auditCsv([auditView(row(9, 'draft_approved', { customer: 12, note: long, overrides: ['hold'] }, '=HYPERLINK("e")'))]);
  assert.ok(csv.startsWith('﻿מזהה,זמן,'));
  const lines = csv.split('\r\n');
  assert.equal(lines.length, 3);            // כותרת + שורה + סיום
  assert.equal(lines[2], '');
  assert.ok(lines[1].includes(long), 'detail לא מקוצר');
  assert.ok(lines[1].includes(`"'=HYPERLINK(""e"")"`), 'נוסחה מנוטרלת ומצוטטת');
  assert.ok(lines[1].includes('עקיפת סימון בעל העסק (ר-6)'));
  assert.ok(lines[1].includes('2026-12-05T09:07:00+02:00'), 'זמן ISO מלא');
  for (const [inp, out] of [['+1', "'+1"], ['-2', "'-2"], ['@a', "'@a"], ['a,b', '"a,b"'], ['a\nb', '"a\nb"'], ['', ''], [null, ''], [5, '5']] as const)
    assert.equal(csvCell(inp), out, String(inp));
});

test('שם קובץ ASCII בלי שם לקוח', () => {
  assert.equal(auditCsvFileName('2026-12-05', null), 'gabi-audit-2026-12-05.csv');
  assert.equal(auditCsvFileName('2026-12-05', 12), 'gabi-audit-customer-12-2026-12-05.csv');
  assert.equal(auditCsvFileName('bad', null), 'gabi-audit-export.csv');
  assert.match(auditCsvFileName('2026-12-05', 12), /^[\x20-\x7e]+$/);
});

test('חיווט: ייצוא = בעל העסק בלבד ותמיד מהיומן המלא; קישור מכרטיס הלקוח; אין כתיבה', () => {
  const page = readFileSync(new URL('../src/pages/AuditLog.tsx', import.meta.url), 'utf8');
  assert.match(page, /staff\s*\?\s*<span[^>]*data-testid="audit-csv-locked"/);
  assert.match(page, /api\.audit\(true\)[\s\S]{0,200}filterAudit\(all\.map\(auditView\)/, 'הייצוא מהמלא (נרשם בשרת)');
  assert.match(page, /customer\b[\s\S]*data-testid="audit-customer-clear"/);
  assert.doesNotMatch(page, /method:\s*'(POST|PUT|PATCH|DELETE)'/);
  const inv = readFileSync(new URL('../src/pages/Invoices.tsx', import.meta.url), 'utf8');
  assert.match(inv, /href=\{auditCustomerHref\(c\.backendId\)\}[^>]*data-testid="customer-audit-link"/);
});
