// גבי עיצוב 12.12 (ה«הבא» של מנהל 789 ל-frontend): ב-/app/ אין מקום שמציג שליחה שנקטעה (send_unknown) כ«אולי יצאה —
// לבדוק ביומנים» כשהשרת כבר יודע שהספק סירב (send_not_sent / not_sent). נבדק: שני המשטחים שמציגים שליחה שנקטעה —
// תא «נשלחו» בטבלת החשבוניות (cutSentCell) וכרטיס «שליחה נקטעה» (cutNotSent) — וכל קריאה של lastSent.unknown עוברת
// דרך cutSentCell. /app/ מושך מ-/reminders רק pending_approval ⇒ אין בו רשימת תזכורות send_unknown (שם 789 הוסיף את
// השדה; הקורא היחיד הוא /ui, שמכבד אותו — tests/test_mgr789_cut_refused_reminders_list_preview.py).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { cutSentCell } from '../src/lib/stats.ts';
import { CUT_NOT_SENT_TITLE, systemNotices } from '../src/lib/notices.ts';

const SRC = new URL('../src/', import.meta.url).pathname;
const files = (d: string): string[] => readdirSync(d).flatMap(n => { const p = join(d, n); return statSync(p).isDirectory() ? files(p) : /\.tsx?$/.test(n) ? [p] : []; });
const lines = files(SRC).flatMap(f => readFileSync(f, 'utf8').split('\n').map((l, n) => ({ at: `${f.slice(SRC.length)}:${n + 1}`, f: f.slice(SRC.length), l })));

test('תא «נשלחו»: הספק סירב ⇒ «לא יצאה», בלי הפניה ליומנים; נפילה אמיתית ⇒ הנוסח הישן', () => {
  const refused = cutSentCell({ notSent: true });
  assert.match(refused.text, /לא יצאה/);
  assert.doesNotMatch(refused.text + refused.title, /יומן|אולי/);
  assert.notEqual(cutSentCell({}).text, refused.text);
});

test('כרטיס «שליחה נקטעה»: payload.not_sent ⇒ הכותרת «לא יצאה»; בלי ⇒ הכותרת הכללית', () => {
  const row = (payload: string) => ({ id: 1, direction: 'system', intent: 'send_unknown', body: 'x', payload, customer_id: null, created_at: '2026-12-12 10:00:00' });
  const [refused] = systemNotices([row('{"not_sent":true}')] as never);
  const [cut] = systemNotices([row('{}')] as never);
  assert.equal(refused.title, CUT_NOT_SENT_TITLE);
  assert.doesNotMatch(refused.title, /יומן/);
  assert.notEqual(cut.title, CUT_NOT_SENT_TITLE);
});

test('הגנת-מקור: כל קריאה של lastSent.unknown במסך עוברת דרך cutSentCell', () => {
  const reads = lines.filter(x => /lastSent\??\.unknown/.test(x.l) && !['api.ts', 'lib/domain.ts', 'lib/stats.ts'].includes(x.f));
  assert.ok(reads.length >= 1, 'לא נמצאה הקריאה בטבלת החשבוניות — הבדיקה צריכה עדכון');
  assert.deepEqual(reads.filter(x => !x.l.includes('cutSentCell(')).map(x => x.at), []);
});

test('הגנת-מקור: /app/ מושך מ-/reminders רק pending_approval (אין רשימת send_unknown)', () => {
  const urls = lines.filter(x => /['`]\/reminders\?/.test(x.l));
  assert.ok(urls.length >= 1);
  assert.deepEqual(urls.filter(x => !/status=pending_approval/.test(x.l)).map(x => x.at), []);
});
