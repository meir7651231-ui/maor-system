// מנהל 634: מסך «יומן פעולות» — תצוגה טהורה (lib/auditLog.ts) + חיווט (נתיב, ניווט, api, נעילת היומן המלא לעובד/ת).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { auditCounts, auditGroup, auditView, detailSummary, filterAudit, parseDetail, type AuditRow } from '../src/lib/auditLog.ts';

const row = (id: number, action: string, detail: unknown = null, actor = 'owner'): AuditRow =>
  ({ id, at: '2026-12-05T09:07:00+02:00', actor, action, detail: detail == null ? null : typeof detail === 'string' ? detail : JSON.stringify(detail) });

test('תווית עברית + קבוצה + זמן dd.mm HH:MM', () => {
  const v = auditView(row(1, 'draft_approved', { draft: 7 }));
  assert.equal(v.label, 'תשובה ללקוח אושרה');
  assert.equal(v.group, 'send');
  assert.equal(v.when, '05.12 09:07');
  assert.equal(v.attention, false);
  assert.equal(v.summary, 'draft: 7');
});

test('overrides (632 · EEEEEE) ⇒ דורש תשומת לב + עברית, ולא חוזר בסיכום', () => {
  const v = auditView(row(2, 'draft_approved', { draft: 9, overrides: ['hold', 'amount'] }));
  assert.equal(v.attention, true);
  assert.deepEqual(v.overrides, ['עקיפת סימון בעל העסק (ר-6)', 'אישור סכום חריג']);
  assert.ok(!v.summary.includes('overrides'));
});

test('סירובים/כשלים ⇒ תשומת לב; קוד לא מוכר מוצג כמו שהוא (לא מוסתר)', () => {
  assert.equal(auditView(row(3, 'owner_hold_send_refused')).attention, true);
  assert.equal(auditView(row(4, 'login_failed')).attention, true);
  assert.equal(auditView(row(5, 'send_unknown')).attention, true);
  assert.equal(auditView(row(6, 'login')).attention, false);
  const u = auditView(row(7, 'brand_new_thing'));
  assert.equal(u.label, 'brand_new_thing');
  assert.equal(u.group, 'other');
});

test('קבוצות לפי תחילית', () => {
  assert.equal(auditGroup('plan_refused_owner_hold'), 'plan');
  assert.equal(auditGroup('owner_hold_send_refused'), 'customer');
  assert.equal(auditGroup('csv_import'), 'sync');
  assert.equal(auditGroup('settings_sensitive_changed'), 'access');
  assert.equal(auditGroup('audit_export'), 'access');
  assert.equal(auditGroup('approve'), 'send');
  assert.equal(auditGroup('plan'), 'send');   // תכנון לילי — לא הסדר
  assert.equal(auditGroup('owner_message_done'), 'customer');
});

test('detail פגום/לא-אובייקט לא מפיל', () => {
  assert.deepEqual(parseDetail('{bad'), { ערך: '{bad' });
  assert.deepEqual(parseDetail('5'), { ערך: 5 });
  assert.equal(parseDetail(null), null);
  assert.equal(detailSummary({ a: 'x'.repeat(100) }).length <= 45, true);
});

test('סינון: קבוצה · רק-תשומת-לב · חיפוש (גם בעברית של overrides) + מונים', () => {
  const vs = [row(1, 'login'), row(2, 'draft_approved', { overrides: ['hold'] }, 'dana@x'), row(3, 'csv_import'), row(4, 'login_failed')].map(auditView);
  assert.equal(filterAudit(vs, { group: 'access', attentionOnly: false, q: '' }).length, 2);
  assert.equal(filterAudit(vs, { group: 'all', attentionOnly: true, q: '' }).length, 2);
  assert.deepEqual(filterAudit(vs, { group: 'all', attentionOnly: false, q: 'ר-6' }).map(v => v.id), [2]);
  assert.deepEqual(filterAudit(vs, { group: 'all', attentionOnly: false, q: 'DANA' }).map(v => v.id), [2]);
  const c = auditCounts(vs);
  assert.equal(c.all, 4); assert.equal(c.attention, 2); assert.equal(c.access, 2); assert.equal(c.sync, 1); assert.equal(c.plan, 0);
});

test('חיווט: נתיב #/audit · ניווט · api · היומן המלא נעול לעובד/ת', () => {
  const read = (p: string) => readFileSync(new URL(p, import.meta.url), 'utf8');
  assert.match(read('../src/router.ts'), /'audit'/);
  assert.match(read('../src/components/Shell.tsx'), /r: 'audit', label: 'יומן פעולות'/);
  assert.match(read('../src/App.tsx'), /r === 'audit' \? <AuditLog \/>/);
  assert.match(read('../src/api.ts'), /audit: \(all = false\) => j<AuditRow\[\]>\(all \? '\/audit\?all=1' : '\/audit'\)/);
  const page = read('../src/pages/AuditLog.tsx');
  assert.match(page, /staff\s*\?\s*<span[^>]*data-testid="audit-full-locked"/);
  // קריאה בלבד: אין במסך קריאת כתיבה
  assert.doesNotMatch(page, /method: 'POST'|api\.(approve|reject|markPaid|resume|dsrDone)/);
});
