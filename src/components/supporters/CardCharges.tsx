/**
 * 💳 בכרטיס-התורם (מאור, 28.12.2026): שורת "תרומה אחרונה" + חיובי-אשראי של התורם שהגיעו
 * מהסליקה ועוד לא שויכו לכרטיס — עם שיוך בלחיצה. קודם הם נראו רק במסך "תשלומים נכנסים".
 */
import { useMemo, useState } from 'react';
import { useApp } from '../../store/useApp';
import { termOf } from '../../lib/config';
import { hebDateFull } from '../../lib/hebrew';
import { pendingForCard } from '../../lib/liveCharges';
import { chargeDate, providerClearer } from '../../lib/nedarimSync';
import type { Supporter } from '../../types/domain';
import { Btn } from '../ui';
import { fmtDate, isoToday, type SupDonEvent } from './lib';

const money = (a: number, c?: string) => (a < 0 ? '−' : '') + (c === '$' || c === '2' ? '$' : '₪') + Math.abs(a).toLocaleString('he-IL');

/** "תרומה אחרונה: 23/12/2026 · … · ₪180" — מתוך אותה רשימה שמוצגת מתחת. */
export function LastDonationLine(props: { rows: SupDonEvent[] }) {
  const config = useApp((s) => s.config);
  const last = props.rows.find((r) => r.amount > 0 && r.date);
  if (!last) return null;
  const thisMonth = last.date.slice(0, 7) === isoToday().slice(0, 7);
  return (
    <div data-testid="last-donation" style={{ padding: '0 16px 10px', fontSize: 14 }}>
      {'🕐 ' + termOf(config, 'entity.donation', 'תרומה') + ' אחרונה: '}
      <b>{fmtDate(last.date)}</b>
      {' · ' + hebDateFull(last.date) + ' · '}
      <b>{money(last.amount, last.cur)}</b>
      {thisMonth && <span style={{ color: 'var(--ok, #2e7d32)', fontWeight: 700 }}> · ✓ החודש</span>}
    </div>
  );
}

export function CardPendingCharges(props: { supporter: Supporter }) {
  const { supporter: sp } = props;
  const rows = useApp((s) => s.incomingRows);
  const attach = useApp((s) => s.attachIncomingToSupporter);
  const toast = useApp((s) => s.toast);
  const [armed, setArmed] = useState<string | null>(null);
  const waiting = useMemo(() => pendingForCard(sp, rows), [sp, rows]);
  if (!waiting.length) return null;
  return (
    <div data-testid="card-pending-charges" style={{ margin: '0 16px 12px', border: '1px solid var(--accent)', borderRadius: 10, padding: 10, background: 'var(--accent-bg, #f0f6ff)' }}>
      <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 4 }}>💳 חיוב באשראי שעוד לא נרשם בכרטיס</div>
      {waiting.map(({ charge, byName, maybe }) => (
        <div key={charge.id} style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', padding: '4px 0', fontSize: 13 }}>
          <span style={{ flex: 1, minWidth: 180 }}>
            <b>{money(charge.amount, charge.currency)}</b>
            {' · ' + fmtDate(chargeDate(charge)) + ' · ' + providerClearer(charge.provider)}
            {maybe && <span style={{ color: 'var(--ink-faint)' }}> · ייתכן שכבר נרשם ביד באותו סכום</span>}
            {byName && <span style={{ color: 'var(--ink-faint)' }}> · מתאים לפי השם בלבד, כדאי לוודא</span>}
          </span>
          <Btn
            sm
            kind={armed === charge.id ? 'danger' : 'primary'}
            onClick={() => {
              if ((byName || maybe) && armed !== charge.id) { setArmed(charge.id); return; }
              setArmed(null);
              // הסימון "טופל" נעשה לבד (App) אחרי שהכרטיס עלה לענן
              toast(attach(sp.id, charge) ? '💳 החיוב נרשם בכרטיס' : 'החיוב כבר רשום בכרטיס אחר');
            }}
          >
            {armed === charge.id ? (maybe ? 'לרשום כתרומה נוספת?' : 'זה התורם הנכון?') : '➕ לרשום בכרטיס'}
          </Btn>
        </div>
      ))}
    </div>
  );
}
