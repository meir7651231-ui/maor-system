// מנהל 527 (מבקר 297/335ℹ️): אחרי «בדוק ואשר» הסימון data-fresh נקבע בפריים אחת בלבד — כשהכרטיס החדש עוד לא
// היה ב-DOM (עומס) הסימון והקפיצה נבלעו בשקט, וה-e2e app-staff-owner-only רעד. שמירה: מחפשים עד maxFrames.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { markFreshWhenReady, type FreshEl } from '../src/lib/promiseRequest.ts';

const mkEl = () => { const attrs = new Map<string, string>(); let scrolled = 0;
  const el: FreshEl = { scrollIntoView: () => { scrolled++; }, setAttribute: (k, v) => { attrs.set(k, v); },
    removeAttribute: k => { attrs.delete(k); } };
  return { el, attrs, scrolls: () => scrolled }; };
const frames = () => { const q: (() => void)[] = []; return { raf: (cb: () => void) => { q.push(cb); },
  step: () => { const cb = q.shift(); cb?.(); return !!cb; }, pending: () => q.length }; };

test('הכרטיס מופיע רק בפריים החמישית ⇒ עדיין מסומן ונגלל אליו', () => {
  const { el, attrs, scrolls } = mkEl(); const f = frames(); let n = 0; const timers: [() => void, number][] = [];
  markFreshWhenReady(() => (++n >= 5 ? el : null), f.raf, (cb, ms) => { timers.push([cb, ms]); });
  while (f.step()) { /* ריצת פריימים */ }
  assert.equal(n, 5); assert.equal(attrs.get('data-fresh'), '1'); assert.equal(scrolls(), 1);
  assert.equal(timers.length, 1); assert.equal(timers[0][1], 4000);
  timers[0][0](); assert.equal(attrs.has('data-fresh'), false, 'הסימון לא הוסר אחרי holdMs');
});

test('הכרטיס לא מופיע לעולם ⇒ עוצר אחרי maxFrames (אין לולאה אינסופית)', () => {
  const f = frames(); let n = 0;
  markFreshWhenReady(() => { n++; return null; }, f.raf, () => {}, 10);
  while (f.step()) { /* */ }
  assert.equal(n, 10); assert.equal(f.pending(), 0);
});

test('ביטול לפני שהכרטיס הופיע ⇒ לא מסמנים', () => {
  const { el, attrs } = mkEl(); const f = frames(); let n = 0;
  const cancel = markFreshWhenReady(() => (++n >= 3 ? el : null), f.raf, () => {});
  f.step(); cancel(); while (f.step()) { /* */ }
  assert.equal(attrs.has('data-fresh'), false);
});

test('הגנת-מקור: Inbox משתמש ב-markFreshWhenReady ולא ב-rAF יחיד עם «if (!el) return»', () => {
  const src = readFileSync(new URL('../src/pages/Inbox.tsx', import.meta.url), 'utf8');
  assert.match(src, /markFreshWhenReady\(/);
  assert.doesNotMatch(src, /if \(!el\) return;\s*\n\s*el\.scrollIntoView/);
});
