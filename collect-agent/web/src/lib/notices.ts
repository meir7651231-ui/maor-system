// הודעות מערכת לבעל העסק מתוך /owner/inbox (תזכורת סוף ניסיון, 3 תזכורות מוצו, חשבונית ישנה, SMS שלא נמסר).
// רק direction='system' — אלה טקסטים שהשרת עצמו כתב. תשובות לקוחות (טקסט חופשי) מוצגות ב«תשובות לקוחות», לא כאן.
export interface OwnerMsg { id: number; customer_id: number | null; direction: string; channel: string; body: string; intent: string | null; created_at: string; payload?: string | null; linked_holds?: unknown; message_id?: string | null; resend_blocked?: unknown; /** הכרעת Grok 17.12: לקוח/ה שביקש/ה שלא יפנו ⇒ 'owner_opt_out' */ route?: string | null }
export interface Notice { id: number; icon: string; title: string; body: string; tone: 'warn' | 'info'; intent: string; linked?: { id: number; name: string; flag?: string }[]; unverified?: boolean; customerId?: number; actCustomerId?: number; /** מנהל 756: כרטיס בדיקת זיכוי עם לקוח ⇒ «בדקתי — חדש תזכורות» ישירות בכרטיס. */ creditCustomerId?: number; draftId?: number; resendBlocked?: string; /** הכרעת Grok 17.12 (משפט 15.12 §1–§2): «⛔ הסרה (מומלץ)» ככפתור ראשי בכרטיס. */ optOutCustomerId?: number;
  /** גבי עיצוב 22.12 (שארית 861): «אל תפנו אליי» מכתובת משותפת — השיוך משחרר השהיות ⇒ בעל העסק בלבד (השרת: 403 לעובד/ת). */ ownerAssignOnly?: boolean }

export const KIND: Record<string, { icon: string; title: string; tone: Notice['tone'] }> = {
  trial_ending: { icon: '⏳', title: 'תקופת הניסיון מסתיימת בקרוב', tone: 'warn' },
  dsr: { icon: '📄', title: 'בקשת עיון/תיקון/מחיקה — יש מועד להשיב', tone: 'warn' },
  max_reminders: { icon: '✋', title: 'נשלחו 3 תזכורות — מומלץ קשר אישי', tone: 'warn' },
  manual_only_old: { icon: '🗂️', title: 'חשבונית ישנה — טיפול ידני בלבד', tone: 'info' },
  // מנהל 765 (מבקר 340 ZZ): יתרה פתוחה של אגורות (שארית עיגול) — אין תזכורת, בעל העסק סוגר במקור
  negligible_balance: { icon: '🪙', title: 'יתרה זניחה בחשבונית — אין תזכורות עליה', tone: 'info' },
  no_due_date: { icon: '📅', title: 'חשבונית בלי תאריך — אין תזכורות עליה', tone: 'warn' },
  shared_contact: { icon: '👥', title: 'אותו טלפון/מייל, שמות שונים — נשמרו כלקוחות נפרדים', tone: 'info' },
  stale_draft: { icon: '⏳', title: 'הצעה שחיכתה יותר מדי — לא נשלחה', tone: 'warn' },
  plan_offer_after_decision: { icon: '🔀', title: 'הצעת פריסה יצאה על הסדר שכבר לא בתוקף', tone: 'warn' },
  landing_moved: { icon: '🔗', title: 'לחיצה בקישור ישן — החשבונית עברה ללקוח אחר', tone: 'warn' },
  send_unknown: { icon: '⚠️', title: 'שליחה נקטעה באמצע — לבדוק ביומן היוצאים וביומן של ספק ה-SMS/המייל', tone: 'warn' },
  send_error: { icon: '⚠️', title: 'תשובה ללקוח לא נשלחה — שגיאת שליחה', tone: 'warn' },
  // critic סבב 60: טיוטה שנעצרה כי הלקוח ביקש הסרה אחרי שנוסחה (נעלמה בשקט מהתור, גם כשכבר אושרה)
  // critic סבב 61: תשובה שאושרה ונדחתה ברגע השליחה (היתרה השתנתה / אין כתובת / חסימה בשער) — הייתה נדחית בשקט
  // critic סבב 72: קישור תשלום / Reply-To / שם שולח שונו (כל עובד יכול) ⇒ בעל העסק יודע
  settings_changed: { icon: '🔐', title: 'הגדרות רגישות שונו — ודאו שזה אתם', tone: 'warn' },
  draft_not_sent: { icon: '🚫', title: 'תשובה שאישרתם לא נשלחה — לבדיקתכם', tone: 'warn' },
  draft_stopped_opt_out: { icon: '🚫', title: 'תשובה ללקוח לא נשלחה — הלקוח ביקש הסרה', tone: 'warn' },
  // מבקר 219ב: חשבונית CSV שנסגרה לפי קובץ חזרה כפתוחה בקובץ חדש (קובץ ישן שהועלה בטעות?)
  csv_contact_plan: { icon: '📇', title: 'פרטי קשר השתנו בקובץ לחשבונית בהסדר — הלקוח הושהה, לעדכן', tone: 'warn' },
  // מבקר 239: הסרה שעברה בקובץ עם חשבונית — הלקוח החדש כתב ולא ביקש הסרה; לא נרשמה כבקשה שלו
  wrong_number_new_contact: { icon: '📱', title: 'פרטים חדשים מהמקור אחרי «מספר שגוי» — התזכורות עצורות עד שתכריעו', tone: 'warn' },
  email_no_text: { icon: '📎', title: 'התקבל מייל בלי טקסט (כנראה קובץ מצורף) — בדקו בתיבת הדואר', tone: 'info' },
  inherited_optout: { icon: '📇', title: 'חשבונית עברה מפרטי קשר שביקשו הסרה — הלקוח לא ביקש, תזכורות מוחזקות עד שתכריעו', tone: 'warn' },
  csv_reopened: { icon: '📂', title: 'חשבונית שנסגרה לפי קובץ חזרה כפתוחה — לבדוק', tone: 'warn' },
  // מנהל 415 (מבקר 248): מסמך שנסגר במערכת החשבוניות חזר פתוח (קבלה שבוטלה?) — היה שקט בסנכרון API
  api_reopened: { icon: '🧾', title: 'חשבונית שנסגרה במערכת החשבוניות חזרה כפתוחה — לבדוק', tone: 'warn' },
  // מנהל 763 (מבקר 326): «שולם» ידני, ואחרי כמה ימים המסמך עדיין פתוח במערכת החשבוניות — סומנה בטעות?
  paid_mark_still_open: { icon: '🧾', title: 'סומנה «שולם» אצלכם ועדיין פתוחה במערכת החשבוניות — לבדוק', tone: 'warn' },
  // מבקר 244: מטבע של חשבונית פתוחה השתנה במקור — סכומים במטבעות שונים לא מושווים
  currency_changed: { icon: '💱', title: 'מטבע של חשבונית השתנה במקור — הלקוח הושהה, לבדוק', tone: 'warn' },
  csv_balance_rose: { icon: '📂', title: 'יתרה של חשבונית עלתה בקובץ — אולי קובץ ישן, לבדוק', tone: 'warn' },
  csv_not_in_source: { icon: '📂', title: 'חשבונית מהקובץ לא נמצאה במערכת החשבוניות — לא סומנה כשולמה, לבדוק', tone: 'warn' },
  // מנהל 495 (מבקר 311🟡 S): מעבר בין ספקי API — חשבונית של הספק הקודם לא נמצאה בחדש
  api_from_previous_source: { icon: '🧾', title: 'חשבונית ממערכת החשבוניות הקודמת לא נמצאה בחדשה — לא סומנה כשולמה, לבדוק', tone: 'warn' },
  doc_without_id: { icon: '🧾', title: 'מסמכים בלי מזהה ממערכת החשבוניות — לא נשלחות עליהם תזכורות', tone: 'warn' },
  // critic סבב 49: התראת הסכום החריג (הפעלה 123) הופיעה ככותרת כללית «הודעה מגבי» בטון מידע
  amount_check: { icon: '🔢', title: 'סכום חריג מאוד מהרגיל ללקוח — לבדוק לפני אישור', tone: 'warn' },
  // מנהל 416 (מבקר 249🟠): סנכרון API שבו נעלמו רוב הפתוחות ⇒ לא נסגרו, בעל העסק מכריע
  api_mass_vanish: { icon: '🧾', title: 'מערכת החשבוניות החזירה הרבה פחות חשבוניות פתוחות — לא סגרנו, לבדוק', tone: 'warn' },
  // מנהל 431: יותר מ-10,000 חשבוניות פתוחות במקור ⇒ הסנכרון נעצר בלי לסגור; יורד בסנכרון הבא שמצליח
  sync_page_cap: { icon: '🧾', title: 'הסנכרון נעצר: יותר מדי חשבוניות פתוחות במקור — לא נסגר אף חוב', tone: 'warn' },
  doc_malformed: { icon: '🧾', title: 'מסמכים עם נתון לא תקין — דולגו, ולא נסגרה אף חשבונית', tone: 'warn' },
  // מנהל 735: שם העסק נחסם בבדיקות ההגדרות ⇒ כל ההודעות ללקוחות נעצרו; נסגר לבד כשהשם מתוקן
  business_name_blocked: { icon: '🏷️', title: 'שם העסק נחסם — ההודעות ללקוחות נעצרו עד שתתקנו אותו בהגדרות', tone: 'warn' },
  // critic 175: DB שוחזר מגיבוי — כל השליחה עצורה עד שבעל העסק מאשר (POST /owner/restore-hold/release)
  restore_hold: { icon: '🛑', title: 'המערכת שוחזרה מגיבוי — השליחה ללקוחות עצורה', tone: 'warn' },
  // מנהל 661 (מבקר 423 · FFFFFFF): השהיה מגנה חזרה מהיומן אחרי שחזור — ההודעה והכרטיס המקוריים אבדו
  restored_hold_review: { icon: '🛟', title: 'השהיה הוחזרה אחרי שחזור — הפנייה המקורית אבדה, לבדוק עם הלקוח/ה', tone: 'warn' },
  // מנהל 323: תזכורת מאושרת שלא יוצאת >48 שעות כי הרענון מול מערכת החשבוניות נכשל
  refresh_stuck: { icon: '⏳', title: 'תזכורות מאושרות לא יוצאות — הבדיקה מול מערכת החשבוניות נכשלת', tone: 'warn' },
  // מנהל 675: הכותרת לא מבטיחה «התזכורות חוזרות לאישורכם» — כשללקוח יש השהיה נוספת (מחלוקת / «שילמתי» / ר-6) גוף
  // הכרטיס אומר שהן **לא** חוזרות, והכותרת סתרה אותו. מה קורה לתזכורות — רק בגוף (נוסח השרת).
  plan_missed: { icon: '📅', title: 'תשלום בהסדר לא התקבל — ההסדר סומן «הוחמץ»', tone: 'warn' },
  // מנהל 610 (מבקר 395 IIIII): נתוני הסדר פגומים ⇒ ההסדר בוטל והתזכורות חוזרות לאישור
  plan_corrupt: { icon: '🧩', title: 'נתוני הסדר תשלומים נפגמו — ההסדר בוטל', tone: 'warn' },
  // מנהל 613: בקשת פריסה שלא אושרה עד המועד הראשון ⇒ ההצעה בוטלה; ההשהיה נשארת עד הכרעת בעל העסק
  plan_proposal_expired: { icon: '⌛', title: 'בקשת פריסה לא אושרה בזמן — ההצעה בוטלה, הלקוח עדיין מושהה', tone: 'warn' },
  plan_outside_invoice: { icon: '🧾', title: 'חשבונית מחוץ להסדר הפעיל — אין עליה תזכורות עד סוף ההסדר', tone: 'warn' },
  plan_amount_changed: { icon: '📈', title: 'סכום החשבונית עלה בזמן הסדר פעיל — התוספת לא כלולה בהסדר', tone: 'warn' },
  // critic 176: כשל כתיבה ליומן ההסרות — אחרי שחזור גיבוי ההסרה לא תוחזר
  optout_ledger_failed: { icon: '📒', title: 'הסרה לא נרשמה ביומן הגיבוי — לטיפול טכני', tone: 'warn' },
  sms_undelivered: { icon: '📵', title: 'SMS לא נמסר', tone: 'warn' },
  // גבי עיצוב 8.12: השבתת SMS (שרת: check_sms_outage) הוצגה ככותרת כללית «הודעה מגבי». הגוף מנוקה משמות ספקים.
  sms_outage: { icon: '📵', title: 'שליחת SMS לא זמינה כרגע — התזכורות ממתינות', tone: 'warn' },
  // מנהל 437 (מבקר 265🟠): DLR 201 על מספר שהלקוח כבר לא משתמש בו — המספר הישן נחסם, החדש ממשיך
  carrier_blacklist_old_phone: { icon: '📵', title: 'המספר הקודם של לקוח חסם הודעות — נחסם רק הוא, המספר הנוכחי ממשיך', tone: 'info' },
  optout_old_address: { icon: '🔕', title: 'הסרה מקישור שנשלח לטלפון/מייל הקודם — נחסם רק הקודם, הנוכחי ממשיך', tone: 'info' },
  // q22-04 + critic סבב 192: DSN שלא אומת ⇒ מיילים ללקוח מושהים עד הכרעה (POST /customers/{cid}/email-bounce)
  email_bounce_review: { icon: '📭', title: 'ייתכן שהמייל של לקוח לא תקין — המיילים אליו מושהים, הכריעו', tone: 'warn' },
  credit_review: { icon: '🧾', title: 'זיכוי שלא שויך לחשבונית — לבדיקתך', tone: 'warn' },
  // חיוב דרך אורביט (8.11.2026): חסד / סיום / ביטול — הגוף כולל קישור לחיוב באורביט
  orbit_billing: { icon: '💳', title: 'המנוי לגבי — נדרשת פעולה באורביט', tone: 'warn' },
  // critic סבב 33: הודעות **נכנסות** בלי לקוח — אין להן טיוטה ב«תשובות לקוחות», וזה המקום היחיד שבו הן נראות
  unknown_sender: { icon: '❔', title: 'הודעה ממספר/כתובת לא מוכרים', tone: 'warn' },
  // critic סבב 127: מצוקה/קטין/משפטי/מחלוקת משולח לא משויך — המייל הדחוף מוביל לכאן ⇒ ראשונה ומסומנת
  unknown_sender_urgent: { icon: '🚨', title: 'פנייה דחופה ממספר/כתובת לא מוכרים — לבדיקתך עכשיו', tone: 'warn' },
  // החלטה 5 (18.11.2026): פנייה דחופה מכתובת המשותפת לכמה לקוחות — כרטיס אחד, בלי שיוך אוטומטי, בעל העסק בוחר
  shared_contact_urgent: { icon: '🚨', title: 'פנייה דחופה ממספר/כתובת של כמה לקוחות — לא שויכה, בחרו למי היא שייכת', tone: 'warn' },
  // גבייה סוכן 18.11: «שילמתי» מכתובת משותפת בלי שיוך — כל המקושרים מושהים עד שבעל העסק בוחר
  // מבקר 233: הבטחה מכתובת משותפת בלי שיוך — כל המקושרים מושהים עד שבעל העסק בוחר
  shared_contact_promise: { icon: '👥', title: 'הבטחת תשלום ממספר/כתובת של כמה לקוחות — התזכורות לכולם נעצרו, בחרו מי הבטיח', tone: 'warn' },
  // מבקר 234א: בקשת הסדר מכתובת משותפת בלי שיוך — כל המקושרים מושהים עד שבעל העסק בוחר
  shared_contact_plan_request: { icon: '👥', title: 'בקשת הסדר תשלומים ממספר/כתובת של כמה לקוחות — התזכורות לכולם נעצרו, בחרו מי ביקש', tone: 'warn' },
  shared_contact_paid_claim: { icon: '👥', title: '«שילמתי» ממספר/כתובת של כמה לקוחות — התזכורות לכולם נעצרו, בחרו מי שילם', tone: 'warn' },
  shared_contact_ambiguous: { icon: '👥', title: 'הודעה ממספר/כתובת של כמה לקוחות — לא שויכה, לבדיקתך', tone: 'warn' },
};
/** נכנסות שמוצגות כאן: רק בלי לקוח מזוהה (ללקוח מזוהה יש טיוטה/כרטיס ב«תשובות לקוחות»). */
export const INBOUND_ORPHANS = new Set(['unknown_sender', 'unknown_sender_urgent', 'shared_contact_ambiguous', 'shared_contact_urgent', 'shared_contact_paid_claim', 'shared_contact_promise', 'shared_contact_plan_request']);
/** כרטיסי כתובת משותפת עם בחירת לקוח (POST /owner/shared-cards/{id}/assign). */
const SHARED_CARDS = new Set(['shared_contact_urgent', 'shared_contact_paid_claim', 'shared_contact_promise', 'shared_contact_plan_request']);
/** critic סבב 192: כרטיס «בדוק ואשר» — נסגר רק בהכרעה (חסום / החזר מיילים), לא ב«טופל». */
export const BOUNCE_REVIEW = 'email_bounce_review';
/** כרטיסים שהגוף שלהם לא נוקב בשם הלקוח ⇒ הדשבורד מוסיף שורת «לקוח/ה: שם · טלפון/מייל» (מנהל 416 · 669).
 *  מנהל 690: גם 📄 `dsr` — «התקבלה בקשת תיקון מידע… יש להשיב עד…» בלי שם; שתי בקשות ⇒ שני כרטיסים זהים, וליד
 *  כרטיס ✏️ «בקשת תיקון פרט אישי» (688) בעל העסק לא ידע שזו אותה בקשה של אותו לקוח (נמצא בכתיבת ה-e2e). */
export const WHO_CARDS = new Set([BOUNCE_REVIEW, 'inherited_optout', 'wrong_number_new_contact', 'restored_hold_review', 'dsr']);
/** גבי עיצוב 7.12 (ביקורת 390px של 🧩/⌛/🛟): כרטיסים שהגוף שלהם אומר «פנו ללקוח/ה» / «חדשו תזכורות» / «בדקו ביומן» —
 *  עד עכשיו בלי שום דרך להגיע לשם מהכרטיס (רק «✓ טופל»). נושאים `actCustomerId` ⇒ שורת פעולות: יומן הלקוח, וחידוש
 *  התזכורות כשהלקוח/ה מושהה. נפרד מ-customerId (שורת «לקוח/ה») — שם כבר בגוף ⇒ לא כופלים אותו. */
/** מנהל 756: כרטיס «זיכוי/קבלה לבדיקה» — הלקוח מושהה עד «חידוש»; הכפתור יושב על הכרטיס עצמו. */
export const CREDIT_REVIEW = 'credit_review';
export const ACT_CARDS = new Set(['plan_corrupt', 'plan_proposal_expired', 'plan_missed', 'restored_hold_review']);
/** גבי עיצוב 8.12 (/ui — כרטיסי תשומת לב): כרטיסים שנסגרים בהכרעה ולא ב«✓ טופל» (שיוך / חסימה / סגירת חשבוניות /
 *  שליחה חוזרת). /ui הפשוט לא משכפל את ההכרעות — מפנה אליהן במסך הניהול. מוזרק ל-app/ui.html (scripts/sync-ui-notices.ts). */
export const UI_DECIDE_IN_APP = new Set([BOUNCE_REVIEW, 'api_mass_vanish', 'inherited_optout', 'wrong_number_new_contact', 'send_error',
  'shared_contact_urgent', 'shared_contact_paid_claim', 'shared_contact_promise', 'shared_contact_plan_request']);
export const URGENT_ORPHANS = new Set(['unknown_sender_urgent', 'shared_contact_urgent']);

/** גבי עיצוב 22.12 (שארית 861 · מנהל 861, משפט 17.12 G-1): «אני מעדיפה שלא תפנו אליי» מנייד/מייל של כמה לקוחות ⇒
 *  כרטיס `shared_contact_urgent` עם `payload.urgent=soft_no_contact`. הכותרת הכללית «פנייה דחופה» לא אמרה מה קרה, ולעובד/ת
 *  כפתורי השיוך היו פעילים והחזירו 403 (השיוך משחרר השהיות = חידוש אחרי «אל תפנו אליי» — הכרעת בעל העסק בלבד).
 *  מוזרק ל-/ui (sync-ui-notices ⇒ NT.softNoContact) — אותו נוסח בשני הממשקים. */
export const SOFT_NO_CONTACT_KIND = { icon: '🔕', title: 'ביקשו שלא יפנו — ממספר/כתובת של כמה לקוחות. כולם מושהים עד שבעל העסק יכריע למי זה שייך', tone: 'warn' as const };
export const SOFT_NO_CONTACT_STAFF_HINT = 'בעל העסק מכריע למי הבקשה שייכת. עד אז אף אחד מהלקוחות המקושרים לא מקבל תזכורות.';
export function isSoftNoContactCard(intent: string | null | undefined, payload?: string | null): boolean {
  if (intent !== 'shared_contact_urgent') return false;
  try { return JSON.parse(payload ?? '{}')?.urgent === 'soft_no_contact'; } catch { return false; }
}

/** החלטה 5: הלקוחות המקושרים מה-payload (id+שם; בעל העסק בוחר — critic סבב 149) — בלי לזרוק על JSON פגום. */
function linkedCustomers(payload?: string | null): { id: number; name: string }[] {
  try {
    return ((JSON.parse(payload ?? '{}').linked_customers ?? []) as { id?: unknown; name?: unknown }[])
      .filter(c => typeof c.id === 'number' && typeof c.name === 'string' && c.name)
      .map(c => ({ id: c.id as number, name: c.name as string }));
  } catch { return []; }
}

/** מנהל 626 (מבקר 407 · XXXXX): `linked_holds` חי מהשרת ⇒ ⛔ מסומן ר-6 / ⚠ בהשהיה ליד שם המקושר (לפני «שייך ל…»).
 *  שרת ישן / קלט שאינו בצורה הצפויה ⇒ בלי סימון. */
export function withHolds(linked: { id: number; name: string }[], holds: unknown): { id: number; name: string; flag?: string }[] {
  const by = new Map<number, string>();
  if (Array.isArray(holds)) for (const h of holds as { id?: unknown; hold?: unknown; customer_pause?: unknown }[]) {
    if (!h || typeof h.id !== 'number') continue;
    if (typeof h.hold === 'string' && h.hold) by.set(h.id, `⛔ מסומן/ת: ${h.hold} — בלי גבייה`);
    else if (typeof h.customer_pause === 'string' && h.customer_pause) by.set(h.id, `⚠ בהשהיה: ${h.customer_pause}`);
  }
  return linked.map(c => (by.has(c.id) ? { ...c, flag: by.get(c.id) } : c));
}

/** מנהל 361 (ביקורת 207): כמה תשובות מאושרות (ממתינות לחלון) נעצרו בגלל הפנייה הדחופה מהכתובת המשותפת. */
export function stoppedApprovedLine(payload?: string | null): string {
  let n = 0;
  try { const v = JSON.parse(payload ?? '{}')?.stopped_approved; n = typeof v === 'number' && v > 0 ? Math.floor(v) : 0; } catch { n = 0; }
  if (!n) return '';
  return (n === 1
    ? '⏸ עצרנו תשובה שאישרת קודם ועוד לא יצאה (ממתינה לחלון השליחה) — לא תישלח.'
    : `⏸ עצרנו ${n} תשובות שאישרת קודם ועוד לא יצאו (ממתינות לחלון השליחה) — לא יישלחו.`
  // מנהל 364 (מבקר 209🟡): בשיוך — מה שנעצר ללקוח שלא נבחר חוזר לתור לאישור מחדש (לא נשלח לבד)
  ) + ' בשיוך: תשובות של מי שלא נבחר/ה יחזרו לתור לאישור מחדש.';
}

/** מנהל 364: טוסט אחרי שיוך — כמה תשובות שנעצרו חזרו לתור (POST assign ⇒ requeued_drafts). */
export function requeuedToast(base: string, res: unknown): string {
  const v = (res as { requeued_drafts?: unknown } | null)?.requeued_drafts;
  const n = Array.isArray(v) ? v.length : 0;
  if (!n) return base;
  return `${base} · ${n === 1 ? 'תשובה שנעצרה חזרה' : `${n} תשובות שנעצרו חזרו`} לתור האישורים — לבדוק ולאשר מחדש`;
}

/** מנהל 365: /preview ⇒ shared_warning — קטין/מצוקה/משפטי מכתובת משותפת שבעל העסק שייך ל«אף אחד מהם». */
export interface SharedWarning { card_id: number; urgent: string; channel?: string | null; received_at?: string | null; released_at?: string | null }
const SHARED_WARN_WHO: Record<string, string> = { minor: 'קטין/ה ענה/תה', distress: 'הגיעה הודעת מצוקה', legal: 'הגיעה הודעה על צעד משפטי' };
/** שורת אזהרה לתצוגה המקדימה של תזכורת. null ⇒ אין מה להציג (גם על קלט שאינו בצורה הצפויה). */
export function sharedWarningText(w: unknown): string | null {
  const v = w as Partial<SharedWarning> | null;
  if (!v || typeof v !== 'object' || typeof v.urgent !== 'string' || !(v.urgent in SHARED_WARN_WHO)) return null;
  const via = v.channel === 'email' ? 'מכתובת המייל המשותפת' : 'מהמספר המשותף';
  const d = typeof v.received_at === 'string' && /^\d{4}-\d{2}-\d{2}/.test(v.received_at)
    ? ` ב-${v.received_at.slice(8, 10)}.${v.received_at.slice(5, 7)}` : '';
  return `${SHARED_WARN_WHO[v.urgent]} ${via} ללקוח/ה הזה/זו${d}, ובחרתם «אף אחד מהם». ודאו שהתזכורת לא תגיע אליו/ה לפני שמאשרים.`;
}

/** critic סבב 169: כרטיס ממייל שלא עבר אימות שולח (SPF/DKIM/DMARC) — payload.email_verified === false. */
export const UNVERIFIED_EMAIL_LINE = '⚠️ המייל לא עבר אימות שולח (SPF/DKIM) — ייתכן שלא נשלח ע״י הלקוח. לפני שיוך או «שולם» כדאי לוודא מולו.';
/** מנהל 660 (מבקר 422 · EEEEEEE): כרטיס «תשובה לא נשלחה — שגיאת שליחה» נושא `senderr-draft:<id>` ⇒ «🔁 שלח שוב». */
export function sendErrorDraftId(r: Pick<OwnerMsg, 'intent' | 'message_id'>): number | undefined {
  if (r.intent !== 'send_error') return undefined;
  const m = /^senderr-draft:(\d+)$/.exec(r.message_id ?? '');
  return m ? Number(m[1]) : undefined;
}

/** מנהל 666 (המשך OOOOOOO): השרת יודע ש«שלח שוב» יידחה (הלקוח כתב שוב / הסרה / תשובה חדשה יצאה / ישן מדי)
 *  ⇒ `resend_blocked` = ההסבר. הכרטיס מציג אותו **במקום** הכפתור. שרת ישן / ערך שאינו מחרוזת ⇒ הכפתור נשאר. */
export function resendBlockedText(r: Pick<OwnerMsg, 'intent' | 'message_id' | 'resend_blocked'>): string | undefined {
  if (sendErrorDraftId(r) == null) return undefined;
  const v = r.resend_blocked;
  return typeof v === 'string' && v.trim() ? v.trim() : undefined;
}

/** מנהל 778: כרטיס «שליחה נקטעה» שהשרת סימן «הספק סירב — לא יצאה» (payload.not_sent) ⇒ כותרת שלא שולחת ליומנים. */
export const CUT_NOT_SENT_TITLE = 'שליחה נקטעה באמצע — ספק השליחה סירב, ההודעה לא יצאה ללקוח';
export function cutNotSent(r: Pick<OwnerMsg, 'intent' | 'payload'>): boolean {
  if (r.intent !== 'send_unknown') return false;
  try { return JSON.parse(r.payload ?? '{}')?.not_sent === true; } catch { return false; }
}

function unverifiedEmail(payload?: string | null): boolean {
  try { return JSON.parse(payload ?? '{}')?.email_verified === false; } catch { return false; }
}

/** מסנן ומתרגם. intent לא מוכר ⇒ מוצג עם כותרת כללית (לא נבלע בשקט). סדר: trial_ending ראשון, ואז החדש ביותר. */
export function systemNotices(rows: OwnerMsg[]): Notice[] {
  return rows
    .filter(r => r.direction === 'system'
      || (r.direction === 'in' && r.customer_id == null && INBOUND_ORPHANS.has(r.intent ?? '')))
    .map(r => {
      const soft = isSoftNoContactCard(r.intent, r.payload);
      const k = soft ? SOFT_NO_CONTACT_KIND : KIND[r.intent ?? ''] ?? { icon: 'ℹ️', title: 'הודעה מגבי', tone: 'info' as const };
      const linked = SHARED_CARDS.has(r.intent ?? '') ? withHolds(linkedCustomers(r.payload), r.linked_holds) : [];
      const unverified = r.direction === 'in' && unverifiedEmail(r.payload);
      let body = linked.length ? `${r.body}\n\nלקוחות מקושרים: ${linked.map(c => c.flag ? `${c.name} (${c.flag})` : c.name).join(' · ')}` : r.body;
      const stopped = linked.length ? stoppedApprovedLine(r.payload) : '';
      if (stopped) body = `${body}\n\n${stopped}`;
      if (unverified) body = `${UNVERIFIED_EMAIL_LINE}\n\n${body}`;
      return { id: r.id, icon: k.icon, title: cutNotSent(r) ? CUT_NOT_SENT_TITLE : k.title, body, tone: k.tone, intent: r.intent ?? '',
        ...(linked.length ? { linked } : {}), ...(unverified ? { unverified: true } : {}), ...(soft ? { ownerAssignOnly: true } : {}),
        // מנהל 669: גם 🛟 «השהיה הוחזרה אחרי שחזור» — הגוף אומר «צרו קשר עם הלקוח/ה» בלי שם (היומן בלי פרטים) ⇒ שורת «לקוח/ה»
        ...(WHO_CARDS.has(r.intent ?? '') && r.customer_id != null ? { customerId: r.customer_id } : {}),
        ...(ACT_CARDS.has(r.intent ?? '') && r.customer_id != null ? { actCustomerId: r.customer_id } : {}),
        ...(r.intent === CREDIT_REVIEW && r.customer_id != null ? { creditCustomerId: r.customer_id } : {}),
        ...(sendErrorDraftId(r) != null ? { draftId: sendErrorDraftId(r) } : {}),
        ...(resendBlockedText(r) ? { resendBlocked: resendBlockedText(r)! } : {}),
        ...(r.route === 'owner_opt_out' && r.customer_id != null ? { optOutCustomerId: r.customer_id } : {}) };
    })
    .sort((a, b) => Number(URGENT_ORPHANS.has(b.intent)) - Number(URGENT_ORPHANS.has(a.intent))
      || Number(b.intent === 'trial_ending') - Number(a.intent === 'trial_ending') || b.id - a.id);
}
