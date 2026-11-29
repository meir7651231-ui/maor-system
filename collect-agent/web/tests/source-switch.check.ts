// מנהל 506: הודעת מעבר מקור לפני השמירה (טהור).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { sourceSwitchNotice } from '../src/lib/settings.ts';

test('אין מעבר / אין ספירה / 0 ⇒ בלי הודעה', () => {
  assert.equal(sourceSwitchNotice('greeninvoice', 'greeninvoice', { csv: 3 }), null);
  assert.equal(sourceSwitchNotice('greeninvoice', 'csv', undefined), null);
  assert.equal(sourceSwitchNotice('greeninvoice', 'csv', { csv: 0 }), null);
  assert.equal(sourceSwitchNotice('greeninvoice', 'icount', { csv: 4 }), null);
});

test('API ⇒ CSV: המספר + עוברות לקובץ + אין סגירה אוטומטית', () => {
  const t = sourceSwitchNotice('greeninvoice', 'csv', { csv: 5 })!;
  assert.match(t, /^5 חשבוניות פתוחות מחשבונית ירוקה/);
  assert.match(t, /יעברו לניהול דרך הקובץ/);
  assert.match(t, /לא תיסגר לבד/);
  const one = sourceSwitchNotice('icount', 'csv', { csv: 1 })!;
  assert.match(one, /^חשבונית פתוחה אחת מ-iCount תעבור/);
  assert.match(one, /עליה ימתינו לאישורכם עד שתופיע/);
});

test('CSV ⇒ API ו-API ⇒ API: ייבדקו מול המקור החדש', () => {
  const t = sourceSwitchNotice('csv', 'greeninvoice', { greeninvoice: 2 })!;
  assert.match(t, /^2 חשבוניות פתוחות שלא הגיעו מחשבונית ירוקה \(morning\) ייבדקו מול/);
  assert.match(t, /יישאר פתוח, יסומן לבדיקה/);
  const t2 = sourceSwitchNotice('greeninvoice', 'icount', { icount: 1 })!;
  assert.match(t2, /^חשבונית פתוחה אחת שלא הגיעה מ-iCount תיבדק מול iCount/);
});

test('המסך מחווט: רק בחי, מתחת לבורר המקור', () => {
  const src = readFileSync(new URL('../src/pages/Settings.tsx', import.meta.url), 'utf8');
  assert.match(src, /live \? sourceSwitchNotice\(orig\.source_system, f\.source_system, server\?\.source\.switch_preview\)/);
  assert.match(src, /data-testid="source-switch-notice"/);
});
