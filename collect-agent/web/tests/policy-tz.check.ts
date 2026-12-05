// מבקר 336 · LL — חלון השליחה בממשק מחושב לפי שעון ישראל, בלי תלות באזור-הזמן של הדפדפן.
// באג: canSendAt/nextAllowed/fmtWhen השתמשו ב-getHours/getDay המקומיים ⇒ דפדפן בניו-יורק, שלישי 21:00 שעון ישראל,
// הציג «יישלח: מיד עם האישור» בעוד שהשרת (app/policy.py) דוחה לרביעי 08:00.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { canSendAt, nextAllowed, fmtWhen, fmtWhenIL } from '../src/lib/policy.ts';

const ZONES = ['Asia/Jerusalem', 'America/New_York', 'UTC', 'Asia/Tokyo', 'Pacific/Kiritimati', 'America/Los_Angeles'];
const inZones = (fn: () => void) => {
  const orig = process.env.TZ;
  try { for (const z of ZONES) { process.env.TZ = z; fn(); } } finally { process.env.TZ = orig; }
};
// [רגע (ISO עם אזור ישראל), מותר?, הרגע הבא המותר (ISO), תצוגה]
const CASES: [string, boolean, string, string][] = [
  ['2026-12-01T21:00:00+02:00', false, '2026-12-02T08:00:00+02:00', 'יום רביעי 08:00'], // שלישי לילה — מקרה המבקר
  ['2026-12-01T10:00:00+02:00', true, '2026-12-01T10:00:00+02:00', 'יום שלישי 10:00'],
  ['2026-11-08T07:59:00+02:00', false, '2026-11-08T08:00:00+02:00', 'יום ראשון 08:00'],
  ['2026-11-08T19:59:00+02:00', true, '2026-11-08T19:59:00+02:00', 'יום ראשון 19:59'],
  ['2026-11-13T15:00:00+02:00', false, '2026-11-15T08:00:00+02:00', 'יום ראשון 08:00'], // שישי אחה"צ
  ['2026-11-14T10:00:00+02:00', false, '2026-11-15T08:00:00+02:00', 'יום ראשון 08:00'], // שבת
  ['2026-09-20T13:00:00+03:00', false, '2026-09-22T08:00:00+03:00', 'יום שלישי 08:00'], // ערב כיפור אחה"צ ⇒ אחרי החג
  ['2027-03-25T21:00:00+02:00', false, '2027-03-26T08:00:00+03:00', 'יום שישי 08:00'], // מעבר לשעון קיץ (שישי 26.3)
  ['2026-10-24T21:00:00+03:00', false, '2026-10-25T08:00:00+02:00', 'יום ראשון 08:00'], // מעבר לשעון חורף (ראשון 25.10)
];

test('LL: אותה תשובה בכל אזור דפדפן', () => {
  inZones(() => {
    for (const [at, can, next, label] of CASES) {
      const d = new Date(at);
      assert.equal(canSendAt(d), can, `${process.env.TZ} canSendAt ${at}`);
      const n = nextAllowed(d);
      assert.equal(n.toISOString(), new Date(next).toISOString(), `${process.env.TZ} nextAllowed ${at}`);
      assert.equal(fmtWhen(n), label, `${process.env.TZ} fmtWhen ${at}`);
      assert.equal(fmtWhenIL(next), label);
    }
  });
});

test('LL: חג מהגדרות העסק לפי תאריך ישראלי (גם כשבדפדפן זה כבר/עדיין יום אחר)', () => {
  inZones(() => {
    // שני 9.11 00:30 בישראל = ראשון 8.11 בניו-יורק; החג של העסק הוא 9.11 ⇒ 10.11 08:00
    const d = new Date('2026-11-09T00:30:00+02:00');
    assert.equal(nextAllowed(d, new Set(['2026-11-09'])).toISOString(), new Date('2026-11-10T08:00:00+02:00').toISOString(), process.env.TZ);
  });
});

test('LL: הגנת-מקור — אין getHours/getDay/getDate מקומיים בחישוב החלון', () => {
  const src = readFileSync(new URL('../src/lib/policy.ts', import.meta.url), 'utf8');
  assert.doesNotMatch(src, /\.get(Hours|Day|Date|Minutes|Month|FullYear)\(/);
  assert.doesNotMatch(src, /\.set(Hours|Date)\(/);
});
