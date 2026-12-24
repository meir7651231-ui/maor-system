/**
 * גבי עיצוב 24.12 (משפט 23.12 §3, «מומלץ — עיצוב»): דנה ואבי על אותו נייד; דנה מושהית, ואבי מוחזק איתה
 * (`shared_contact_hold`). חידוש של דנה הוא הכרעה מודעת על **הכתובת** — גם אבי משתחרר. ⇒ במסך החידוש:
 * «התזכורות יחזרו גם לאבי כהן, שעל אותו מספר». רק מי שיחזור באמת: לא מי שהוסר/ה או מושהה/ית בעצמו/ה.
 * טהור; /ui מקבל את הנוסח ב-NT.sharedResume ומממש את אותו כלל (נבדק ב-e2e מול /app).
 */
export const SHARED_RESUME_TPL = { text: 'התזכורות יחזרו גם ל{n}, {via}', phone: 'שעל אותו מספר', email: 'שעל אותה כתובת מייל' } as const;

export type SharedPeer = { backendId?: number | null; name: string; phone?: string | null; email?: string | null;
  optedOut?: boolean; paused?: string | null };

/** 050-123 / +972-50-123 / 97250123 ⇒ 050123; לא מספר ⇒ '' */
export function phoneKey(p: string | null | undefined): string {
  let d = (p ?? '').replace(/\D/g, '');
  if (d.startsWith('972')) d = '0' + d.slice(3);
  return /^0\d{8,9}$/.test(d) ? d : '';
}
const mailKey = (e: string | null | undefined) => (e ?? '').trim().toLowerCase();

/** «ל» צמודה לשם עברי, «ל-» לשם שמתחיל באות/ספרה לועזית */
const lamed = (n: string) => (/^[\u0590-\u05ff]/.test(n) ? n : '-' + n);
export function joinNames(ns: readonly string[]): string {
  if (ns.length <= 1) return ns[0] ?? '';
  return ns.slice(0, -1).join(', ') + ' ו' + (/^[\u0590-\u05ff]/.test(ns[ns.length - 1]) ? '' : '-') + ns[ns.length - 1];
}

export function sharedResumeNote(me: SharedPeer, all: readonly SharedPeer[]): string | null {
  const p = phoneKey(me.phone), m = mailKey(me.email);
  if (!p && !m) return null;
  const seen = new Set<number | string>(), names: string[] = [];
  let byPhone = false;
  for (const o of all) {
    const id = o.backendId ?? o.name;
    if (id === (me.backendId ?? me.name) || seen.has(id) || o.optedOut || o.paused) continue;
    const hitP = !!p && phoneKey(o.phone) === p, hitM = !!m && mailKey(o.email) === m;
    if (!hitP && !hitM) continue;
    seen.add(id); names.push(o.name); byPhone ||= hitP;
  }
  if (!names.length) return null;
  return SHARED_RESUME_TPL.text.replace('{n}', lamed(joinNames(names)))
    .replace('{via}', byPhone ? SHARED_RESUME_TPL.phone : SHARED_RESUME_TPL.email);
}
