// מבקר 195ג (+194): פעולות של בעל העסק בלבד — המסך מסמן אותן לעובד/ת מראש (נעול + «🔒 בעל העסק בלבד»),
// במקום שהעובד/ת ילחץ/תלחץ פעמיים ויקבל/תקבל 403. השרת הוא שאוכף (`request.state.is_owner`); כאן רק התצוגה.
// me=null (מוק / לפני טעינה) ⇒ לא נועלים — השרת מחליט. טהור — נבדק ב-tests/lib.check.ts.
import type { Me } from '../api.ts';
import { exportOwnerOnly } from './dataExport.ts';

/** עובד/ת מחובר/ת שאינו/ה בעל העסק (אותו כלל כמו settingsOwnerOnly במסך ההגדרות). */
export const isStaff = (me: Me | null | undefined) => me?.kind === 'user' && me.owner !== true;

/** השהיות שבעל העסק סימן — app/policy.py OWNER_HOLDS (ר-6, «השהיה קשה»): רק הוא מבטל (מבקר 191א). */
export const OWNER_HOLDS = ['minor', 'deceased', 'insolvency'] as const;
export const isOwnerHold = (paused: string | null | undefined) =>
  (OWNER_HOLDS as readonly string[]).includes((paused ?? '').split(':', 1)[0]);

/** מנהל 815 (משפט 15.12 §2): חידוש אחרי «אל תפנו אליי» מסויג = הכרעת בעל העסק — app/policy.py OWNER_RESUME_ONLY. */
export const OWNER_RESUME_ONLY = [...OWNER_HOLDS, 'soft_no_contact'] as const;
export const isOwnerResumeOnly = (paused: string | null | undefined) =>
  (OWNER_RESUME_ONLY as readonly string[]).includes((paused ?? '').split(':', 1)[0]);

/** «↻ חידוש» על השהיית-בעלים / «אל תפנו אליי» — נעול לעובד/ת. */
export const resumeLocked = (me: Me | null | undefined, paused: string | null | undefined) => isStaff(me) && isOwnerResumeOnly(paused);
/** שם היסטורי (מבקר 195, Dashboard) — מנהל 348: lib/ownerOnly.ts אוחד לכאן, מקור יחיד. */
export const resumeOwnerOnly = resumeLocked;
/** מבקר 195א: «✓ טופל» על התראת-הביטחון «הגדרות רגישות שונו» — בעל העסק בלבד (השרת: 403 OwnerOnly).
 *  מנהל 422 (מבקר 253🟡): גם כרטיס «נעלמו» (api_mass_vanish) — ההכרעה אם שולמו של בעל העסק. = app/service.py _OWNER_ONLY_NOTICES
 *  מנהל 423 (מבקר 254🟡): גם inherited_optout — «טופל» של עובד/ת הסתיר את הכרעת ההסרה לצמיתות.
 *  מנהל 763: גם paid_mark_still_open — ביטול «שולם» הוא של בעל העסק, והכרטיס לא חוזר אחרי «טופל». */
export const OWNER_ONLY_NOTICES = ['settings_changed', 'api_mass_vanish', 'inherited_optout', 'wrong_number_new_contact', 'paid_mark_still_open'] as const;
export const noticeDoneLocked = (me: Me | null | undefined, intent: string | null | undefined) =>
  isStaff(me) && (OWNER_ONLY_NOTICES as readonly string[]).includes(intent ?? '');
/** ייצוא כל המידע על לקוח (זכות עיון) — בעל העסק בלבד. */
export const exportLocked = (me: Me | null | undefined) => exportOwnerOnly(me ?? null);   // מקור יחיד: lib/dataExport.ts
/** סגירת בקשת **מחיקה** במרשם (מאשרת שהמידע נמחק) — בעל העסק בלבד. עיון/תיקון — פתוח לכולם. */
export const dsrCloseLocked = (me: Me | null | undefined, kind: string) => isStaff(me) && kind === 'deletion';

/** מבקר 201: «בדוק ואשר» על מועד הבטחה שמעבר ל-14 יום (q21-19) — הכרעת בעל העסק בלבד (השרת: 403). */
export const promiseDecisionLocked = (me: Me | null | undefined) => isStaff(me);

/** מנהל 632 (מבקר 410 · DDDDDD): תשובה ללקוח מסומן ר-6 (hold_check) — בעל העסק בלבד (השרת: 403 OwnerOnly). */
export const holdSendLocked = (me: Me | null | undefined, holdCheck: string | null | undefined) => isStaff(me) && !!holdCheck;

export const OWNER_ONLY_TEXT = '🔒 בעל העסק בלבד';
export const OWNER_ONLY_TAG = OWNER_ONLY_TEXT;
