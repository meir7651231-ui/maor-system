/**
 * 🔎 חיובים שנעלמו מהכרטיסים (מאור, 28.12.2026) — חיובי-אשראי שסומנו "טופל" בענן אבל אינם
 * רשומים בשום כרטיס (נדרסו בסנכרון לפני התיקון). תצוגה-מקדימה ואז החזרה באישור; דדופ לפי מספר-עסקה.
 */
import { useState } from 'react';
import { useApp } from '../../store/useApp';
import { findLostCharges, type LostCharges } from '../../lib/liveCharges';
import { chargeDate } from '../../lib/nedarimSync';
import type { IncomingPayment } from '../../store/cloudSync';
import { Btn } from '../ui';
import { fmtDate } from './lib';

const SHOWN = 100;

export function LostChargesPanel() {
  const attachBulk = useApp((s) => s.attachIncomingBulk);
  const toast = useApp((s) => s.toast);
  const synced = useApp((s) => s.cloud.status === 'synced');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [found, setFound] = useState<LostCharges<IncomingPayment> | null>(null);
  const [armed, setArmed] = useState(false);

  async function scan() {
    setBusy(true);
    setError('');
    try {
      const m = await import('../../store/cloudSync');
      setFound(findLostCharges(await m.fetchHandledPayments(), useApp.getState().db));
    } catch (e) {
      setError(String((e as Error)?.message || e));
    }
    setBusy(false);
  }

  function restore() {
    if (!found) return;
    if (!armed) { setArmed(true); return; }
    setArmed(false);
    const n = attachBulk(found.items);
    toast('💳 ' + (n === 1 ? 'חיוב אחד הוחזר לכרטיס' : n.toLocaleString('he-IL') + ' חיובים הוחזרו לכרטיסים'));
    setFound({ ...found, items: [] });
  }

  const items = found?.items ?? [];
  const sum = (cur: '₪' | '$') => items.filter((x) => (x.charge.currency === '$') === (cur === '$')).reduce((a, x) => a + x.charge.amount, 0);
  const totals = [sum('₪') && '₪' + sum('₪').toLocaleString('he-IL'), sum('$') && '$' + sum('$').toLocaleString('he-IL')].filter(Boolean).join(' + ');
  return (
    <div data-testid="lost-charges" style={{ border: '1px solid var(--line)', borderRadius: 10, padding: 10, marginBottom: 10, fontSize: 12.5 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
        <div style={{ flex: 1, minWidth: 180 }}>
          <b>חיובים שלא רואים בכרטיס?</b> בדיקה של כל החיובים שכבר סומנו כטופלו מול הכרטיסים. שום דבר לא נכתב בלי אישור.
        </div>
        <Btn sm disabled={busy || !synced} onClick={() => void scan()} title={synced ? 'בדיקה בלבד — לא משנה כלום' : 'ממתינים לסיום הסנכרון עם הענן'}>
          {busy ? 'בודק…' : '🔎 חיפוש חיובים חסרים'}
        </Btn>
      </div>
      {error && <div style={{ color: 'var(--danger, #e05252)', marginTop: 6 }}>⚠ הבדיקה נכשלה: <span dir="ltr">{error}</span></div>}
      {found && (
        <div style={{ marginTop: 8 }}>
          {items.length === 0 ? (
            <div>✓ אין חיובים חסרים בכרטיסים.</div>
          ) : (
            <>
              <div style={{ fontWeight: 700 }}>{(items.length === 1 ? 'חיוב אחד חסר' : items.length.toLocaleString('he-IL') + ' חיובים חסרים') + ' בכרטיסים · ' + totals}</div>
              <div style={{ maxHeight: 220, overflowY: 'auto', margin: '6px 0' }}>
                {items.slice(-SHOWN).reverse().map((x) => (
                  <div key={x.charge.id} style={{ padding: '3px 0', borderBottom: '1px solid var(--line)' }}>
                    {fmtDate(chargeDate(x.charge)) + ' · ' + (x.charge.currency === '$' ? '$' : '₪') + x.charge.amount.toLocaleString('he-IL') + ' · ' + x.name}
                  </div>
                ))}
                {items.length > SHOWN && <div style={{ color: 'var(--ink-faint)' }}>{'… ועוד ' + (items.length - SHOWN).toLocaleString('he-IL')}</div>}
              </div>
              <Btn sm kind={armed ? 'danger' : 'primary'} onClick={restore}>
                {armed ? 'לאשר החזרה לכרטיסים?' : '➕ להחזיר לכרטיסים (' + items.length.toLocaleString('he-IL') + ')'}
              </Btn>
            </>
          )}
          {(found.manual > 0 || found.noCard > 0) && (
            <div style={{ color: 'var(--ink-faint)', marginTop: 6 }}>
              {[
                found.manual > 0 && found.manual.toLocaleString('he-IL') + ' כנראה נרשמו ידנית כתרומה ולא יוחזרו',
                found.noCard > 0 && found.noCard.toLocaleString('he-IL') + ' בלי טלפון, מייל או ת״ז שמתאימים לכרטיס',
              ].filter(Boolean).join(' · ')}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
