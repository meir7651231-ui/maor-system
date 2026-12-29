/**
 * 📞 שלוחות לחיוג מהדפדפן — המנהל/ת קובע/ת איזו שלוחה בימות המשיח שייכת לכל עובד/ת.
 * נשמר ב-memberConfigs (שדה אחד, בלי לדרוס כרטיסים אחרים). שדה ריק ⇒ הכפתורים מחייגים כמו היום.
 */
import { useEffect, useState } from 'react';
import { Btn } from '../ui';
import type { EmployeeOverride } from '../../lib/cloudConfig';

export interface SipRow { email: string; name: string; ext: string }

/** '' = תקין. ימות לא תומכת בשני מכשירים על אותה שלוחה ⇒ שלוחה אחת לכל עובד/ת. טהור. */
export function extProblem(value: string, email: string, rows: SipRow[]): string {
  if (!value) return '';
  if (!/^\d{1,6}$/.test(value)) return 'שלוחה היא מספר בלבד, עד 6 ספרות';
  const other = rows.find((r) => r.ext === value && r.email !== email);
  return other ? 'השלוחה ' + value + ' כבר שייכת ל' + (other.name || other.email) : '';
}

/** המנהל/ת ראשון/ה, ואז העובדים. טהור. */
export function sipRows(manager: string, employees: string[], cfgs: Record<string, EmployeeOverride> | undefined): SipRow[] {
  const mails = [manager, ...employees].map((e) => e.trim().toLowerCase()).filter(Boolean);
  return [...new Set(mails)].map((email) => ({ email, name: cfgs?.[email]?.displayName?.trim() ?? '', ext: cfgs?.[email]?.sipExt ?? '' }));
}

export function SipExtensions(props: { rows: SipRow[]; onSave: (email: string, ext: string) => Promise<void>; toast: (m: string) => void }) {
  // השרת לא נותן חיוג לאף עובד/ת עד שהמייל של המנהל/ת מאומת ⇒ מציגים את זה כאן, עם הקישור
  const [verified, setVerified] = useState(true);
  useEffect(() => {
    let alive = true;
    void import('../../store/cloudSync').then((m) => m.refreshEmailVerified()).then((ok) => { if (alive) setVerified(ok); }).catch(() => {});
    return () => { alive = false; };
  }, []);
  async function sendMail() {
    try {
      await (await import('../../store/cloudSync')).resendEmailVerification();
      props.toast('שלחנו קישור לאישור למייל שלך');
    } catch {
      props.toast('השליחה נכשלה. מנסים שוב בעוד דקה');
    }
  }
  async function save(el: HTMLInputElement, row: SipRow) {
    const v = el.value.trim();
    if (v === row.ext) return;
    const bad = extProblem(v, row.email, props.rows);
    if (bad) { props.toast(bad); el.value = row.ext; return; }
    try {
      await props.onSave(row.email, v);
      props.toast(v ? '📞 השלוחה ' + v + ' נשמרה' : 'השלוחה הוסרה');
    } catch {
      el.value = row.ext;
      props.toast('השמירה נכשלה. מנסים שוב');
    }
  }
  return (
    <details style={{ marginTop: 14 }}>
      <summary style={{ cursor: 'pointer', fontSize: 14, fontWeight: 700 }}>📞 שלוחות לחיוג מהדפדפן</summary>
      <div style={{ fontSize: 12, color: 'var(--ink-faint)', margin: '6px 0' }}>
        לכל עובד/ת שלוחה משלו/ה בימות המשיח. שדה ריק: הכפתורים מחייגים כמו היום.
        כשעובד/ת עוזב/ת, צריך גם למחוק את החשבון של השלוחה בימות המשיח.
      </div>
      {!verified && (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', fontSize: 13, margin: '6px 0' }}>
          <span>החיוג יתחיל לעבוד אחרי שהמייל שלך יאושר.</span>
          <Btn sm onClick={() => void sendMail()}>לשלוח לי קישור לאישור</Btn>
        </div>
      )}
      {props.rows.map((r) => (
        <div key={r.email} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '4px 0' }}>
          <span style={{ flex: 1, minWidth: 0, overflowWrap: 'anywhere' }} dir="auto">{r.name || r.email}</span>
          <input
            key={r.ext}
            defaultValue={r.ext}
            inputMode="numeric"
            dir="ltr"
            maxLength={6}
            placeholder="שלוחה"
            aria-label={'שלוחה ל-' + (r.name || r.email)}
            onBlur={(e) => void save(e.currentTarget, r)}
            onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur(); }}
            style={{ width: 90, padding: '5px 8px', fontSize: 13 }}
          />
        </div>
      ))}
    </details>
  );
}
