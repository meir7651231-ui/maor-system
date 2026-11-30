// מראה של app/policy.py — מתי מותר לשלוח. טהור; הזמן מוזרק.
// הכרעת מאיר 6.11: 08:00–20:00 · שישי וערב חג 08:00–12:00 (בלי אחה"צ) · שבת/חג — לא שולחים.
// לוח החגים = מראה של app/policy.py HOLIDAYS + QUIET_DAYS (נבדק אות-באות ב-tests/lib.check.ts).
// ⚖️ אין בחוק התקשורת שעות-שליחה מפורשות לתזכורת שאינה פרסומת — זו מדיניות שמרנית של המוצר (מניעת הטרדה).
type Win = [number, number] | null; // דקות מחצות
const DAY: Win = [480, 1200], SHORT: Win = [480, 720];
const W: Win[] = [DAY, DAY, DAY, DAY, DAY, SHORT, null]; // getDay(): 0=ראשון
export const HOLIDAYS: ReadonlySet<string> = new Set([
  '2026-09-12', '2026-09-13', '2026-09-21', '2026-09-26', '2026-10-03', '2027-04-22', '2027-04-28', '2027-06-11', '2027-10-02', '2027-10-03', '2027-10-11', '2027-10-16', '2027-10-23', '2028-04-11', '2028-04-17', '2028-05-31', '2028-09-21', '2028-09-22', '2028-09-30', '2028-10-05', '2028-10-12', '2029-03-31', '2029-04-06', '2029-05-20',
  // ימי שקט (QUIET_DAYS): יום השואה · יום הזיכרון · תשעה באב
  '2027-05-04', '2027-05-11', '2027-08-12', '2028-04-24', '2028-05-01', '2028-08-01', '2029-04-12', '2029-04-18', '2029-07-22',
]);
const isHol = (iso: string, extra: ReadonlySet<string>) => HOLIDAYS.has(iso) || extra.has(iso);

// ── שעון ישראל, בלי תלות באזור הדפדפן (מבקר 336 · LL) ──
// כל חישובי החלון רצים על "שעון קיר" ישראלי המיוצג כ-Date ב-UTC (getUTC*), ומומרים חזרה לרגע אמיתי.
const IL_FMT = new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Jerusalem', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' });
/** רגע אמיתי ⇒ שעון-קיר ישראלי (כ-Date ב-UTC). */
function ilWall(d: Date): Date {
  const p = Object.fromEntries(IL_FMT.formatToParts(d).map(x => [x.type, x.value]));
  return new Date(Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour, +p.minute, +p.second, d.getUTCMilliseconds()));
}
/** שעון-קיר ישראלי ⇒ רגע אמיתי (עם תיקון שעון קיץ/חורף; שעה שלא קיימת במעבר-אביב ⇒ הרגע שאחריה). */
function fromIlWall(w: Date): Date {
  let t = +w - (+ilWall(w) - +w);
  t += +w - +ilWall(new Date(t));
  return new Date(t);
}
const isoOf = (w: Date) => w.toISOString().slice(0, 10);
function windowOf(w: Date, extra: ReadonlySet<string>): Win {
  if (isHol(isoOf(w), extra)) return null;
  const next = new Date(+w + 86_400_000);
  const win = W[w.getUTCDay()];
  return win && isHol(isoOf(next), extra) ? SHORT : win; // ערב חג = כמו שישי
}
const minsOf = (w: Date) => w.getUTCHours() * 60 + w.getUTCMinutes();
const canWall = (w: Date, extra: ReadonlySet<string>) => {
  const win = windowOf(w, extra), m = minsOf(w);
  return !!win && m >= win[0] && m < win[1];
};

/** האם מותר לשלוח ברגע d — לפי שעון ישראל, בכל אזור דפדפן. */
export function canSendAt(d: Date, holidays: ReadonlySet<string> = new Set()): boolean {
  return canWall(ilWall(d), holidays);
}
/** הרגע הקרוב שבו מותר לשלוח (d עצמו אם מותר) — לפי שעון ישראל. */
export function nextAllowed(from: Date, holidays: ReadonlySet<string> = new Set()): Date {
  if (canSendAt(from, holidays)) return new Date(from);
  const w = ilWall(from);
  for (let i = 0; i < 24 * 14; i++) {
    if (canWall(w, holidays)) return fromIlWall(w);
    const win = windowOf(w, holidays);
    if (win && minsOf(w) < win[0]) { w.setUTCHours(8, 0, 0, 0); continue; }
    w.setUTCDate(w.getUTCDate() + 1); w.setUTCHours(0, 0, 0, 0);
  }
  throw new Error('אין חלון שליחה בשבועיים הקרובים');
}
/** תאריך-שעה מהשרת (ISO עם אזור) ⇒ "יום ראשון 10:00" לפי שעון ישראל, בלי תלות באזור הדפדפן. */
export function fmtWhenIL(iso: string): string {
  return fmtWhen(new Date(iso));
}
const DAYS = ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת'];
/** רגע ⇒ "יום רביעי 08:00" לפי שעון ישראל (לא לפי אזור הדפדפן). */
export function fmtWhen(d: Date): string {
  const w = ilWall(d);
  return `יום ${DAYS[w.getUTCDay()]} ${String(w.getUTCHours()).padStart(2, '0')}:${String(w.getUTCMinutes()).padStart(2, '0')}`;
}

// ── סכום חריג (מראה של app/policy.py amount_outlier, הפעלה 123) ──
// סכום ≥ פי 50 מחציון החשבוניות האחרות של הלקוח (לפחות 2) וגם ≥ ₪1,000 ⇒ אישור מפורש לפני תזכורת.
export const AMOUNT_OUTLIER_FACTOR = 50;
export const AMOUNT_OUTLIER_MIN_AGOROT = 100_000;
export const AMOUNT_OUTLIER_MIN_HISTORY = 2;
/** הסכום הרגיל (חציון, באגורות) אם הסכום חריג, אחרת null. טהור. */
export function amountOutlier(amountAgorot: number, history: number[]): number | null {
  const hist = history.filter(a => a > 0).sort((a, b) => a - b);
  if (hist.length < AMOUNT_OUTLIER_MIN_HISTORY || amountAgorot < AMOUNT_OUTLIER_MIN_AGOROT) return null;
  const n = hist.length;
  const med = n % 2 ? hist[n >> 1] : Math.floor((hist[n / 2 - 1] + hist[n / 2]) / 2);
  return med > 0 && amountAgorot >= med * AMOUNT_OUTLIER_FACTOR ? med : null;
}
/** במצב הדגמה (בלי שרת): אותו כרטיס «הסכום נכון — בדקתי» שהשרת מחזיר ב-preview.amount_check. */
export function mockAmountCheck(inv: { id: string; number: string; customerId: string; amount: number },
  all: readonly { id: string; customerId: string; amount: number }[]) {
  const ag = (n: number) => Math.round(n * 100);
  const usual = amountOutlier(ag(inv.amount), all.filter(o => o.customerId === inv.customerId && o.id !== inv.id).map(o => ag(o.amount)));
  return usual === null ? [] : [{ number: inv.number, amount_agorot: ag(inv.amount), usual_agorot: usual, currency: 'ILS' }];
}
