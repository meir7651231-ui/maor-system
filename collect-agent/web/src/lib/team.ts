// מנהל 328: «צוות ותפקידים» מעל GET /team · POST /team/{id}/role · POST /team/{id}/deactivate · POST /team/{id}/reactivate (מנהל 329).
// טהור — נבדק ב-tests/lib.check.ts. השרת אוכף הכול (403 לעובד, 422 לבעלים האחרון/לעצמכם); כאן רק כפתורים כנים.
import type { Me } from '../api.ts';

export type Role = 'owner' | 'staff';
export interface TeamUser { id: number; name: string; email: string; role: Role; active: boolean; created_at: string }
export interface Team { users: TeamUser[]; me: number | null }
/** Grok 8.12 (מבקר 382): פרטי הכניסה החדשים — מוחזרים פעם אחת מ-POST /team/{id}/reset-login, לא נשמרים בשום מקום. */
export interface ResetCreds { name: string; email: string; password: string; totp_secret: string; otpauth: string }
export interface TeamReset extends Team { reset: ResetCreds }

export const ROLE_LABEL: Record<Role, string> = { owner: 'בעל העסק', staff: 'עובד' };

/** רק בעל העסק רואה את המסך: הטוקן המשותף, או עובד מחובר בתפקיד בעלים. me=null ⇒ לא מציגים (השרת יחזיר 403). */
export const teamVisible = (me: Me | null) => me != null && (me.kind === 'owner' || me.owner === true);

export const OWNER_RESET_WHY = 'איפוס כניסה לבעל עסק — רק דרך התמיכה הטכנית';

const activeOwners = (t: Team) => t.users.filter(u => u.active && u.role === 'owner').length;

export interface RowActions { toggleRole: Role | null; deactivate: boolean; reactivate: boolean; reset: boolean; why: string | null }

/** אילו פעולות מוצגות לשורה — מראה של Users.set_role_id / deactivate_id. */
export function rowActions(t: Team, u: TeamUser): RowActions {
  // מנהל 329: מושבת ⇒ «הפעלה מחדש» (חוזר כעובד; קידום = פעולה נפרדת). מראה של Users.reactivate_id.
  if (!u.active) return { toggleRole: null, deactivate: false, reactivate: true, reset: false, why: 'מושבת — חוזר כעובד' };
  const lastOwner = u.role === 'owner' && activeOwners(t) <= 1;
  const self = t.me === u.id;
  return {
    toggleRole: u.role === 'owner' ? (lastOwner ? null : 'staff') : 'owner',
    deactivate: !self && !lastOwner,
    reactivate: false,
    // Grok 8.12: «איפוס כניסה» לעובד/ת אחר/ת פעיל/ה — לא לעצמכם (מראה של Users.reset_credentials_id).
    // מנהל 703 (מבקר 456 QQQQQQQQ): ולא לבעל עסק אחר — מי שמאפס מקבל את הסיסמה והאימות שלו (השתלטות); השרת מחזיר 422.
    reset: !self && u.role !== 'owner',
    why: lastOwner ? 'בעל העסק הפעיל היחיד — קודם מנו בעלים נוסף' : self ? 'זה אתם'
      : u.role === 'owner' ? OWNER_RESET_WHY : null,
  };
}

export const roleButtonLabel = (to: Role) => to === 'owner' ? 'מינוי לבעל העסק' : 'הורדה לעובד';

export type TeamAct = Role | 'deactivate' | 'reactivate' | 'reset';

export function confirmText(u: TeamUser, act: TeamAct): string {
  if (act === 'reset') return `לאפס את הכניסה של ${u.name}? הסיסמה והאימות הדו-שלבי הנוכחיים יפסיקו לעבוד וכל הכניסות הפתוחות ינותקו. תקבלו סיסמה וקוד אימות חדשים להעביר לו.`;
  if (act === 'reactivate') return `להפעיל מחדש את ${u.name}? יחזור כעובד ויוכל להיכנס עם הסיסמה והאימות הדו-שלבי שלו.`;
  if (act === 'deactivate') return `להשבית את ${u.name}? כל הכניסות הפתוחות שלו ינותקו מיד.`;
  return act === 'owner'
    ? `למנות את ${u.name} לבעל העסק? הוא יוכל לחדש שליחה אחרי שחזור ולנהל את הצוות.`
    : `להוריד את ${u.name} לעובד?`;
}

/** מפתח האימות בקבוצות של 4 — להקלדה ידנית באפליקציית האימות בלי לטעות. */
export const groupSecret = (sec: string) => sec.replace(/\s+/g, '').replace(/(.{4})(?=.)/g, '$1 ');

/** מנהל 706: פעולות צוות רגישות דורשות סיסמה + קוד אימות מהדקות האחרונות (השרת: 403 + X-Gabi-Reauth ⇒ ApiError.reauth).
 *  סשן גנוב לבדו לא מנהל את הצוות. טהור. */
export const needsReauth = (e: unknown): boolean => !!e && (e as { status?: unknown }).status === 403 && (e as { reauth?: unknown }).reauth === true;

/** קוד האימות כפי שיישלח: בלי רווחים (אפליקציות מציגות «123 456»). */
export const codeDigits = (code: string) => code.replace(/\s+/g, '');

/** אפשר לשלוח את האישור: יש סיסמה, והקוד 6 ספרות בדיוק. */
export const reauthReady = (password: string, code: string) => password.length > 0 && /^\d{6}$/.test(codeDigits(code));

export function reauthTitle(u: TeamUser, act: TeamAct): string {
  const what = act === 'reset' ? `איפוס הכניסה של ${u.name}` : act === 'deactivate' ? `השבתת ${u.name}`
    : act === 'reactivate' ? `הפעלה מחדש של ${u.name}` : act === 'owner' ? `מינוי ${u.name} לבעל העסק` : `הורדת ${u.name} לעובד`;
  return `אישור נוסף: ${what}`;
}
