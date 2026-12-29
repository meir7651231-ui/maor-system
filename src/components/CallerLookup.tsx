/**
 * כרטיס שיחה-נכנסת (screen-pop) — קופץ ברגע שמזהים מתקשר: מי הוא, ההקשר שלו,
 * ופעולות-מהירות. משרת שני מסלולים באותו רכיב:
 *   • אוטומטי — `#call=<מספר>` (initialNumber מוזרק) ⇒ הכרטיס נפתח מזוהה מיד.
 *   • ידני — כפתור "מי מתקשר?" ⇒ שדה-קלט, והזיהוי מתעדכן חי בזמן ההקלדה.
 * אותו מנוע (findCaller) לשניהם. מגודר telephonyOn (הגידור אצל ה-caller ב-App).
 */
import { useState } from 'react';
import { useApp } from '../store/useApp';
import { callerKindLabel, findCallers, familyContext, type Caller } from '../lib/callerId';
import { integrationOn, moduleOn, termOf } from '../lib/config';
import { Modal, Btn } from './ui';
import { WaBtn } from './WaBtn';
import { CallBtn } from './CallBtn';

export function CallerLookup({ initialNumber, onClose, onNavigate }: { initialNumber?: string; onClose: () => void; /** מעבר לכרטיס: סוגר מסך אחר שפתוח מעליו. */ onNavigate?: () => void }) {
  const db = useApp((s) => s.db);
  const config = useApp((s) => s.config);
  const selectFamily = useApp((s) => s.selectFamily);
  const go = useApp((s) => s.go);
  const [num, setNum] = useState(initialNumber ?? '');

  const trimmed = num.trim();
  // כל ההתאמות (13.10): הראשונה = הכרטיס הראשי (כמו תמיד); השאר — "המספר שייך גם ל…"
  const callers = trimmed ? findCallers(db, num) : [];
  const caller = callers[0] ?? null;
  const others = callers.slice(1);
  const fam = caller?.famId ? db.families.find((f) => f.id === caller.famId) : null;
  const memberNames = fam ? (fam.members || []).map((m) => m.first).filter(Boolean).join(' · ') : '';
  const searched = trimmed.replace(/\D/g, '').length >= 3;
  const waOn = integrationOn(config, 'whatsapp');

  // כרטיס-חסד: מונים פתוחים למשפחה המתקשרת — מסירות (shop7) וחבילות (shop),
  // כל צ'יפ מגודר במודול שלו. downstream, תצוגה-בלבד.
  const ctx = fam ? familyContext(db, fam.id) : null;
  const careChips: string[] = [];
  if (ctx && moduleOn(config, 'shop7') && ctx.openDeliveries > 0) {
    const n = ctx.openDeliveries;
    careChips.push('🚚 ' + n + (n === 1 ? ' מסירה פתוחה' : ' מסירות פתוחות'));
  }
  if (ctx && moduleOn(config, 'shop') && ctx.activeAssignments > 0) {
    const n = ctx.activeAssignments;
    careChips.push('🛍 ' + n + (n === 1 ? ' חבילה פעילה' : ' חבילות פעילות'));
  }

  const openCard = (c: Caller | null = caller) => {
    if (!c) return;
    if (c.famId) selectFamily(c.famId);
    else go(c.view);
    onNavigate?.();
    onClose();
  };
  const newFamily = () => {
    go('families');
    onNavigate?.();
    onClose();
  };

  return (
    <Modal title="📞 שיחה נכנסת" onClose={onClose}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12, minWidth: 'min(360px, 78vw)' }}>
        {/* קלט-מספר — תמיד זמין (למסלול-הידני ולתיקון) */}
        <div>
          <div style={{ fontSize: 12.5, color: 'var(--ink-faint)', marginBottom: 5 }}>
            המספר שמופיע על צג-הטלפון{initialNumber ? ' (זוהה מהשיחה)' : ''}:
          </div>
          <input
            autoFocus={!initialNumber}
            type="tel"
            dir="ltr"
            value={num}
            onChange={(e) => setNum(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && caller) openCard();
            }}
            placeholder="050-1234567"
            aria-label="מספר המתקשר"
            style={{ fontSize: 18, padding: '10px 12px', textAlign: 'center', letterSpacing: 1, width: '100%' }}
          />
        </div>

        {/* תוצאת-הזיהוי */}
        {searched && caller && (
          <div
            style={{
              border: '1px solid var(--accent)',
              borderRadius: 12,
              padding: 14,
              background: 'var(--accent-soft, var(--panel))',
              display: 'flex',
              flexDirection: 'column',
              gap: 10,
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <span style={{ fontSize: 30, lineHeight: 1 }} aria-hidden>
                {caller.kind === 'family' || caller.kind === 'member' ? '👨‍👩‍👧‍👦' : caller.kind === 'supporter' ? '🤝' : caller.kind === 'volunteer' ? '🚚' : '📋'}
              </span>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontSize: 19, fontWeight: 800, lineHeight: 1.2 }}>{caller.name}</div>
                <div style={{ fontSize: 12.5, color: 'var(--ink-faint)', marginTop: 2 }}>
                  <span
                    style={{
                      background: 'var(--accent)',
                      color: 'var(--dark, #fff)',
                      borderRadius: 999,
                      padding: '1px 9px',
                      fontWeight: 700,
                      fontSize: 11.5,
                    }}
                  >
                    {callerKindLabel(config, caller.kind)}
                  </span>{' '}
                  <span dir="ltr">{caller.phone}</span>
                  {caller.phoneNote && <span> · 📞 {caller.phoneNote}</span>}
                </div>
              </div>
            </div>

            {/* הקשר — בני-המשפחה + טלפון-נוסף (למשפחה) */}
            {fam && (memberNames || fam.phone2) && (
              <div style={{ fontSize: 13, color: 'var(--ink-soft)', borderTop: '1px solid var(--line-soft)', paddingTop: 8 }}>
                {memberNames && (
                  <div>
                    <b>{'ב' + termOf(config, 'entity.family', 'משפחה') + ':'}</b> {memberNames}
                  </div>
                )}
                {fam.phone2 && (
                  <div>
                    <b>טלפון נוסף:</b> <span dir="ltr">{fam.phone2}</span>
                  </div>
                )}
              </div>
            )}

            {/* כרטיס-חסד — מה פתוח למשפחה עכשיו (מסירות/חבילות), צ'יפ פר-מודול */}
            {careChips.length > 0 && (
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                {careChips.map((c) => (
                  <span
                    key={c}
                    style={{
                      background: 'var(--panel)',
                      border: '1px solid var(--line)',
                      borderRadius: 999,
                      padding: '3px 10px',
                      fontSize: 12.5,
                      fontWeight: 600,
                    }}
                  >
                    {c}
                  </span>
                ))}
              </div>
            )}

            {/* פעולות-מהירות */}
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
              <Btn kind="primary" onClick={() => openCard()}>
                📂 פתח כרטיס מלא
              </Btn>
              {waOn && caller.phone && <WaBtn phone={caller.phone} title={'וואטסאפ ל' + caller.name} />}
              <CallBtn phone={caller.phone} title={'חיוג חוזר ל' + caller.name} />
            </div>
          </div>
        )}

        {/* המספר שייך גם ל… (13.10) — כל התאמה נוספת עם הסוג שלה (תורם/משפחה/…) ופתיחה */}
        {searched && others.length > 0 && (
          <div style={{ border: '1px solid var(--line)', borderRadius: 12, padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: 8 }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--ink-soft)' }}>המספר שייך גם ל:</div>
            {others.map((c) => (
              <div key={c.kind + c.id} style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                <span style={{ background: 'var(--accent)', color: 'var(--dark, #fff)', borderRadius: 999, padding: '1px 9px', fontWeight: 700, fontSize: 11.5 }}>
                  {callerKindLabel(config, c.kind)}
                </span>
                <span style={{ fontWeight: 700, flex: 1, minWidth: 0 }}>
                  {c.name}
                  {c.phoneNote && <span style={{ fontWeight: 400, color: 'var(--ink-faint)', fontSize: 12.5 }}> · 📞 {c.phoneNote}</span>}
                </span>
                <Btn sm onClick={() => openCard(c)}>📂 פתח</Btn>
              </div>
            ))}
          </div>
        )}

        {/* מספר לא-מזוהה */}
        {searched && !caller && (
          <div
            style={{
              border: '1px solid var(--line)',
              borderRadius: 12,
              padding: 14,
              display: 'flex',
              flexDirection: 'column',
              gap: 10,
            }}
          >
            <div style={{ fontSize: 14, color: 'var(--ink-soft)' }}>
              מספר <span dir="ltr" style={{ fontWeight: 700 }}>{trimmed}</span> אינו מזוהה במערכת.
            </div>
            <div>
              <Btn onClick={newFamily}>{'➕ פתיחת ' + termOf(config, 'entity.family', 'משפחה') + ' חדשה'}</Btn>
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
}
