/**
 * רצ'ט — מיזוג חיובי-האשראי בכרטיס (`keepPendingEdits`, 28.12.2026) מול 5,000 רצפים אקראיים של
 * שני מחשבים: חיוב חדש, ייבוא-חוזר שמשלים מספר-עסקה, הוספה/הסרה במחשב אחר, שליחה ועדכון.
 * תמיד: אף תרומה לא מופיעה פעמיים, ושורה שהוסרה לא קמה לתחייה. נתונים מדומים בלבד.
 */
import { expect, it, vi } from 'vitest';
import { emptyDb, type Db, type Supporter } from '../../types/domain';
import { clearPending, confirmSent, keepPendingEdits, markSent, noteAttached, notePending } from '../pendingEdits';

vi.stubGlobal('localStorage', { getItem: () => null, setItem: () => {}, removeItem: () => {} });

interface Row { id: number; d: string; a: number; txn?: string; ref?: string }
let seed = 1;
const rnd = (n: number): number => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return Math.floor((seed / 0x7fffffff) * n); };
const card = (hist: Row[], notes: string) => ({ id: 's1', name: 'תורם', notes, hist });
const dbOf = (hist: Row[], notes: string): Db => ({ ...emptyDb(), supporters: [card(hist, notes) as unknown as Supporter] });

it('אף תרומה לא נספרת פעמיים ולא קמה לתחייה, וחיוב חדש לא הולך לאיבוד', () => {
  let kept = 0;
  let held = 0;
  for (let run = 1; run <= 5000; run++) {
    seed = run * 7919;
    clearPending();
    let id = 0;
    const row = (txn: boolean): Row => ({ id: ++id, d: '2026-12-0' + (1 + rnd(3)), a: 10 * (1 + rnd(3)), ...(rnd(3) ? {} : { ref: 'קבע' }), ...(txn ? { txn: 't' + id } : {}) });
    let server = Array.from({ length: rnd(3) }, () => row(rnd(2) === 0));
    let [local, note, sentNote] = [server, '', ''];
    const mine: number[] = [];
    const removed = new Set<number>();
    const edit = (h: Row[], n: string) => { notePending(dbOf(local, note), dbOf(h, n)); local = h; note = n; };
    const receive = () => {
      const out = keepPendingEdits('supporters', card(local, note), card(server, sentNote)) as unknown as ReturnType<typeof card>;
      local = out.hist ?? [];
      note = out.notes;
    };
    for (let step = 0; step < 10; step++) {
      const op = rnd(7);
      if (op === 0) edit(local, 'הערה' + step);
      if (op === 1) { const r = row(true); mine.push(r.id); const next = [...local, r]; noteAttached(dbOf(local, note).supporters, dbOf(next, note).supporters); edit(next, note); }
      if (op === 2) { const part = rnd(2); edit(local.map((r) => (r.txn || (part && rnd(2)) ? r : { ...r, txn: 't' + r.id })), note); } // ייבוא-חוזר, מלא או חלקי
      if (op === 3) server = [...server, row(rnd(3) > 0)];
      if (op === 4 && server.length) { const x = server[rnd(server.length)]; removed.add(x.id); server = server.filter((r) => r !== x); }
      if (op >= 3 && op <= 5 && rnd(3)) receive();
      if (op === 6) {
        receive();
        const sets = [{ col: 'supporters', id: 's1', data: card(local, note) }];
        markSent(sets);
        [server, sentNote] = [local, note];
        if (rnd(2)) edit(local, note + '!');
        confirmSent(sets, dbOf(local, note));
      }
      const ids = local.map((r) => r.id);
      expect(new Set(ids).size, 'כפילות ברצף ' + run).toBe(ids.length);
    }
    receive();
    for (const m of mine) {
      const here = local.some((r) => r.id === m);
      if (removed.has(m)) expect(here, 'תחייה ברצף ' + run).toBe(false);
      else if (here) kept++;
      else held++; // נבלע בשורה בלי מספר באותו יום וסכום ⇒ לא מסומן טופל, ממתין לאישור בכרטיס
    }
  }
  expect(kept).toBeGreaterThan(5000);
  expect(held / kept).toBeLessThan(0.05);
});
