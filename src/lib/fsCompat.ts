/**
 * 🛜 מצב-תאימות לאינטרנט מסונן (13.12.2026) — מתג **פר-מכשיר** (לא פר-ארגון): מכריח את Firestore
 * לעבוד בבקשות רגילות (Long-Polling) במקום זרם-חי. נדלק ידנית ממסך האבחון (‎#diag‎) בלבד.
 * חסר-המפתח ⇒ אפס שינוי לכל שאר המשתמשים. גלובלי במכוון (תכונת-רשת של המחשב, לא של ארגון).
 */
export const COMPAT_KEY = 'maor_fs_longpoll';

export function compatModeOn(): boolean {
  try { return localStorage.getItem(COMPAT_KEY) === '1'; } catch { return false; }
}

export function setCompatMode(on: boolean): void {
  try { if (on) localStorage.setItem(COMPAT_KEY, '1'); else localStorage.removeItem(COMPAT_KEY); } catch { /* חסום — אין מה לעשות */ }
}
