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

/** חותמת "כבר הודלק אוטומטית במכשיר הזה" — כדי שלא תהיה לולאת-רענון, וכדי שכיבוי-ידני יכובד. */
export const AUTO_COMPAT_TRIED_KEY = 'maor_fs_longpoll_auto';

/** טהור: לחמש טיימר-הדלקה? רק כשהמצב כבוי ועוד לא נוסה אוטומטית במכשיר הזה. */
export function planAutoCompat(on: boolean, tried: string | null): 'arm' | 'skip' {
  return !on && !tried ? 'arm' : 'skip';
}
