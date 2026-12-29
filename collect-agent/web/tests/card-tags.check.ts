// מנהל 623: ⛔/⚠ בכרטיס — «מסומן, תשובת גבייה לא נוסחה» / «בהשהיה, הטיוטה כוללת גבייה» הופיעו רק בתוך שורת הסיכום.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { BADGE_CLASS, cardBadges, HOLD_TAG, PAUSE_TAG } from '../src/lib/cardTags.ts';

test('cardBadges: רק תגים מוכרים; חסר/null/ריק (שרת ישן) ⇒ אין צ׳יפ', () => {
  assert.deepEqual(cardBadges({}), []);
  assert.deepEqual(cardBadges({ tags: null }), []);
  assert.deepEqual(cardBadges({ tags: [] }), []);
  assert.deepEqual(cardBadges({ tags: ['paid_foreign_currency', 'future_tag'] }), []);
});

test('⛔ מסומן — critical; ⚠ בהשהיה — warn; סדר קבוע חמור-ראשון', () => {
  const [h] = cardBadges({ tags: [HOLD_TAG] });
  assert.equal(h.tone, 'critical'); assert.match(h.label, /^⛔/); assert.match(h.title, /חידוש/);
  const [p] = cardBadges({ tags: [PAUSE_TAG] });
  assert.equal(p.tone, 'warn'); assert.match(p.label, /^⚠/); assert.match(p.title, /בלי גבייה/);
  assert.deepEqual(cardBadges({ tags: [PAUSE_TAG, HOLD_TAG] }).map(b => b.tag), [HOLD_TAG, PAUSE_TAG]);
  assert.match(BADGE_CLASS.critical, /red/); assert.match(BADGE_CLASS.warn, /amber/);
});

test('הגנת-מקור: הכרטיס מרנדר צ׳יפ לכל תג; התגים מותרים בשרת', () => {
  const src = readFileSync(new URL('../src/pages/Inbox.tsx', import.meta.url), 'utf8');
  assert.match(src, /const badges = cardBadges\(d\)/);
  assert.match(src, /data-testid=\{`draft-tag-\$\{b\.tag\}`\}/);
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  const m = py.match(/^_CARD_TAGS = \(([^)]*)\)/m);
  assert.ok(m, '_CARD_TAGS');
  for (const t of [HOLD_TAG, PAUSE_TAG]) assert.ok(m![1].includes(`"${t}"`), t);
});

// מנהל 697: ארבעה תגים שהשרת מחזיר (691/697) ולא היה להם צ׳יפ — הכרטיס נראה «לא ברור» רגיל.
test('697: 🌐 אנגלית = warn; ✏️ / 👤 / ❓ = info; אחרי ⛔/⚠; כל תג מותר בשרת', async () => {
  const { EN_TAG, DETAIL_TAG, CONTACT_TAG, STOP_Q_TAG } = await import('../src/lib/cardTags.ts');
  const [en] = cardBadges({ tags: [EN_TAG] });
  assert.equal(en.tone, 'warn'); assert.match(en.label, /^🌐/); assert.match(en.title, /תרגמו/);
  const [fix] = cardBadges({ tags: [DETAIL_TAG] });
  assert.equal(fix.tone, 'info'); assert.match(fix.label, /^✏️/); assert.match(fix.title, /לא מחלוקת/);
  assert.match(cardBadges({ tags: [CONTACT_TAG] })[0].label, /^👤/);
  const [q] = cardBadges({ tags: [STOP_Q_TAG] });
  assert.match(q.label, /^❓/); assert.match(q.title, /לא בקשת הסרה/);
  assert.deepEqual(cardBadges({ tags: [STOP_Q_TAG, EN_TAG, PAUSE_TAG, HOLD_TAG] }).map(b => b.tag),
    [HOLD_TAG, PAUSE_TAG, EN_TAG, STOP_Q_TAG]);
  assert.match(BADGE_CLASS.info, /sky/);
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  const allowed = py.match(/^_CARD_TAGS = \(([^)]*)\)/m)![1];
  for (const t of [EN_TAG, DETAIL_TAG, CONTACT_TAG, STOP_Q_TAG]) assert.ok(allowed.includes(`"${t}"`), t);
  // שם התג במנוע ≡ שם התג במסך (שינוי שם בצד אחד ⇒ הצ׳יפ נעלם בשקט)
  const conv = readFileSync(new URL('../../app/conversation.py', import.meta.url), 'utf8');
  assert.match(conv, new RegExp(`EN_FREE_TEXT_TAG = "${EN_TAG}"`));
  for (const t of [DETAIL_TAG, CONTACT_TAG, STOP_Q_TAG]) assert.ok(conv.includes(`"${t}"`), t);
});

// מנהל 730: 🗣 מחסום שפה (725/727) ו-💳 ניסיון תשלום שנכשל (מבקר 478) — הופיעו רק בשורת הסיכום.
test('730: 🗣 מחסום שפה + 💳 תשלום נכשל = warn; לפני תגי ה-info; מותרים בשרת; שם זהה במנוע', async () => {
  const { LANG_TAG, PAY_FAILED_TAG, DETAIL_TAG, EN_TAG } = await import('../src/lib/cardTags.ts');
  const [lang] = cardBadges({ tags: [LANG_TAG] });
  assert.equal(lang.tone, 'warn'); assert.match(lang.label, /^🗣/); assert.match(lang.title, /ענו אישית/);
  const [pf] = cardBadges({ tags: [PAY_FAILED_TAG] });
  assert.equal(pf.tone, 'warn'); assert.match(pf.label, /^💳/); assert.match(pf.title, /קישור התשלום עובד/);
  assert.deepEqual(cardBadges({ tags: [DETAIL_TAG, PAY_FAILED_TAG, LANG_TAG, EN_TAG] }).map(b => b.tag),
    [EN_TAG, LANG_TAG, PAY_FAILED_TAG, DETAIL_TAG]);
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  const allowed = py.match(/^_CARD_TAGS = \(([^)]*)\)/m)![1];
  for (const t of [LANG_TAG, PAY_FAILED_TAG]) assert.ok(allowed.includes(`"${t}"`), t);
  const conv = readFileSync(new URL('../../app/conversation.py', import.meta.url), 'utf8');
  assert.match(conv, new RegExp(`PAYMENT_FAILED_TAG = "${PAY_FAILED_TAG}"`));
  assert.ok(conv.includes(`tags=("${LANG_TAG}",)`), LANG_TAG);
});

// מנהל 872 (שארית 871 ב): 🔧 תקלה אצל הלקוח (871) — התג לא היה ב-allowlist ולא בטבלת הצ׳יפים ⇒ כרטיס «לא זיהיתי» רגיל.
test('872: 🔧 תקלה אצל הלקוח = info; אחרי תגי ה-warn; מותר בשרת; שם זהה במנוע; מוזרק ל-/ui', async () => {
  const { SIDE_TAG, PAY_FAILED_TAG, DETAIL_TAG, CONTACT_TAG } = await import('../src/lib/cardTags.ts');
  const [b] = cardBadges({ tags: [SIDE_TAG] });
  assert.equal(b.tone, 'info'); assert.match(b.label, /^🔧/);
  assert.match(b.title, /לא מחלוקת על החוב/); assert.match(b.title, /התזכורות ממשיכות/); assert.match(b.title, /סמנו כמחלוקת/);
  assert.deepEqual(cardBadges({ tags: [CONTACT_TAG, SIDE_TAG, DETAIL_TAG, PAY_FAILED_TAG] }).map(x => x.tag),
    [PAY_FAILED_TAG, DETAIL_TAG, SIDE_TAG, CONTACT_TAG]);
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  assert.ok(py.match(/^_CARD_TAGS = \(([^)]*)\)/m)![1].includes(`"${SIDE_TAG}"`));
  const conv = readFileSync(new URL('../../app/conversation.py', import.meta.url), 'utf8');
  assert.match(conv, new RegExp(`CUSTOMER_SIDE_TAG = "${SIDE_TAG}"`));
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(ui, /"tag":"customer_side_issue","label":"🔧 תקלה אצל הלקוח"/);
});

// מנהל 923 (שארית 918 ב + 920 א): ⚠️ הסכומים לא מסתכמים / 🔢 ספירת תשלומים שנותרו — הופיעו רק בשורת הסיכום.
test('923: ⚠️ לא מסתכמים = warn; 🔢 תשלומים שנשארו = info; סדר; מותרים בשרת; שם זהה במנוע; מוזרקים ל-/ui', async () => {
  const { MISMATCH_TAG, INSTALLMENTS_TAG, OVER_TAG, DETAIL_TAG, SIDE_TAG } = await import('../src/lib/cardTags.ts');
  const [m] = cardBadges({ tags: [MISMATCH_TAG] });
  assert.equal(m.tone, 'warn'); assert.match(m.label, /^⚠️/); assert.match(m.title, /לא מסתכמים/); assert.match(m.title, /בדקו בבנק/);
  const [i] = cardBadges({ tags: [INSTALLMENTS_TAG] });
  assert.equal(i.tone, 'info'); assert.match(i.label, /^🔢/); assert.match(i.title, /לא סכום/); assert.match(i.title, /בדקו מה סוכם/);
  assert.deepEqual(cardBadges({ tags: [SIDE_TAG, INSTALLMENTS_TAG, DETAIL_TAG, MISMATCH_TAG, OVER_TAG] }).map(x => x.tag),
    [OVER_TAG, MISMATCH_TAG, INSTALLMENTS_TAG, DETAIL_TAG, SIDE_TAG]);
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  const allowed = py.match(/^_CARD_TAGS = \(([^)]*)\)/m)![1];
  for (const t of [MISMATCH_TAG, INSTALLMENTS_TAG]) assert.ok(allowed.includes(`"${t}"`), t);
  const conv = readFileSync(new URL('../../app/conversation.py', import.meta.url), 'utf8');
  assert.match(conv, new RegExp(`REMAINDER_MISMATCH_TAG = "${MISMATCH_TAG}"`));
  assert.match(conv, new RegExp(`INSTALLMENTS_LEFT_TAG = "${INSTALLMENTS_TAG}"`));
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(ui, /"tag":"remainder_mismatch","label":"⚠️ הסכומים לא מסתכמים"/);
  assert.match(ui, /"tag":"installments_left_claim","label":"🔢 כתב\/ה כמה תשלומים נשארו"/);
});

// מנהל 934 (שארית 926 א): ❔ «שילמתי היום היתרה 300» — שולמה או נשארה? המנוע לא מנחש (926); האות הופיע רק בסיכום.
test('934: ❔ לא ברור שולם-או-נשאר = warn; אחרי ⚠️ לא-מסתכמים ולפני 🔢; מותר בשרת; שם זהה במנוע; מוזרק ל-/ui', async () => {
  const { AMBIGUOUS_TAG, MISMATCH_TAG, INSTALLMENTS_TAG, DETAIL_TAG } = await import('../src/lib/cardTags.ts');
  const [a] = cardBadges({ tags: [AMBIGUOUS_TAG] });
  assert.equal(a.tone, 'warn'); assert.match(a.label, /^❔/); assert.match(a.title, /לא ניחשנו/); assert.match(a.title, /בדקו בבנק/);
  assert.deepEqual(cardBadges({ tags: [DETAIL_TAG, INSTALLMENTS_TAG, AMBIGUOUS_TAG, MISMATCH_TAG] }).map(x => x.tag),
    [MISMATCH_TAG, AMBIGUOUS_TAG, INSTALLMENTS_TAG, DETAIL_TAG]);
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  assert.ok(py.match(/^_CARD_TAGS = \(([^)]*)\)/m)![1].includes(`"${AMBIGUOUS_TAG}"`));
  const conv = readFileSync(new URL('../../app/conversation.py', import.meta.url), 'utf8');
  assert.match(conv, new RegExp(`BALANCE_AMBIGUOUS_TAG = "${AMBIGUOUS_TAG}"`));
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(ui, /"tag":"balance_ambiguous","label":"❔ לא ברור: שולם או נשאר"/);
});

// גבי עיצוב 23.12 (מנהל 948 · מבקר 769): 💵 שאלה על מזומן / צ׳ק — הטיוטה (קישור) לא עונה עליה
test('948: 💵 offline_method_question = warn; אחרי ❔ ולפני 🔢; מותר בשרת; שם זהה במנוע; מוזרק ל-/ui', async () => {
  const { OFFLINE_TAG, AMBIGUOUS_TAG, INSTALLMENTS_TAG } = await import('../src/lib/cardTags.ts');
  const [o] = cardBadges({ tags: [OFFLINE_TAG] });
  assert.equal(o.tone, 'warn'); assert.match(o.label, /^💵/); assert.match(o.title, /במזומן, בצ׳ק או בהעברה בנקאית/); assert.match(o.title, /לא עונה על השאלה/);
  assert.deepEqual(cardBadges({ tags: [INSTALLMENTS_TAG, OFFLINE_TAG, AMBIGUOUS_TAG] }).map(x => x.tag), [AMBIGUOUS_TAG, OFFLINE_TAG, INSTALLMENTS_TAG]);
  const py = readFileSync(new URL('../../app/inbox.py', import.meta.url), 'utf8');
  assert.ok(py.match(/^_CARD_TAGS = \(([^)]*)\)/m)![1].includes(`"${OFFLINE_TAG}"`));
  const conv = readFileSync(new URL('../../app/conversation.py', import.meta.url), 'utf8');
  assert.ok(conv.includes(`tags.append("${OFFLINE_TAG}")`), 'שם התג במנוע השתנה');
  const ui = readFileSync(new URL('../../app/ui.html', import.meta.url), 'utf8');
  assert.match(ui, /"tag":"offline_method_question","label":"💵 שאל\/ה על מזומן, צ׳ק או העברה"/);
});
