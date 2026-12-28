/**
 * ratchet — תקרית 19.8.2026: משיכת-נדרים מלאה מ-2019 העמידה ~12,125 תשלומים-
 * ממתינים (status=pending). החיבור-החי (App.tsx watchIncomingPayments) עיבד את
 * **כולם** סינכרונית + ירה ~12K כתיבות-ענן על **כל טעינה** ⇒ הדפדפן קפא/קרס
 * בלולאה ("האתר כל הזמן קורס"). הנעילה:
 *   1. סבב-חיבור-חי חסום ב-NED_LIVE_MAX חיובים; הבאלק עובר למסך 🔄 הידני עם תצוגה-מקדימה.
 *      (28.12.2026: מעל התקרה נכנסים החיובים מ-45 הימים האחרונים במקום להשתיק הכול —
 *      ערימה ישנה שלא שויכה חסמה גם את התרומות של היום. ראו pickLiveCharges.)
 *   2. מסך-הסנכרון הידני מסמן handled **במנות** (300 במקביל, ממתין בין מנה למנה)
 *      במקום אלפי כתיבות בו-זמנית.
 */
import { describe, expect, it } from 'vitest';
import appSrc from '../../App.tsx?raw';
import { LIVE_ROUND, pickLiveCharges } from '../../lib/liveCharges';
import type { Supporter } from '../../types/domain';
import modalSrc from '../supporters/NedarimSyncModal.tsx?raw';

describe('🛡 ratchet — חיבור-חי מנדרים לא מקפיא על באלק היסטורי', () => {
  it('App.tsx: החיבור-החי חסום בתקרה (NED_LIVE_MAX) לפני עיבוד', () => {
    expect(appSrc).toContain('const NED_LIVE_MAX = 400');
    // 🐝 נחיל-סולה C3 (23.8): התקרה נבדקת על שורות-נדרים בלבד — ערימת-סולה
    // הממתינה (אישור-ידני במכוון) לא משתיקה את החיבור-החי.
    expect(appSrc).toContain("rows.filter((r) => r.provider !== 'sola')");
    // הצמצום חייב להיות **לפני** applyNedarimAuto (אחרת כבר עיבדנו את כל ה-12K)
    const guard = appSrc.indexOf('const { attach: nedRows, rest } = pickLiveCharges(live, useApp.getState().db.supporters, isoToday(), NED_LIVE_MAX);');
    const apply = appSrc.indexOf('applyNedarimAuto(nedRows)');
    expect(guard).toBeGreaterThan(0);
    expect(guard).toBeLessThan(apply);
    // 12,125 ממתינים ישנים ⇒ אף אחד לא מעובד; ערימה + חיובים של היום ⇒ רק של היום, במנות של LIVE_ROUND
    const old = Array.from({ length: 12_125 }, (_, i) => ({ amount: 1, txnId: 'o' + i, d: '2024-01-01', phone: '0500000001' }));
    const now = Array.from({ length: 900 }, (_, i) => ({ amount: 1, txnId: 'n' + i, d: '2026-08-19', phone: '0500000001' }));
    const cards = [{ id: 's1', name: 'תורם אלף', phone: '0500000001', donations: [] }] as unknown as Supporter[];
    const pick = (rows: typeof old) => pickLiveCharges(rows, cards, '2026-08-19', 400);
    expect(pick(old)).toEqual({ attach: [], rest: [] });
    expect(pick([...old, now[0]])).toEqual({ attach: [now[0]], rest: [] });
    expect(pick([...old, ...now]).attach).toHaveLength(LIVE_ROUND);
    // חיובים בלי כרטיס לא תופסים את המנה; ושיוך לחיובים-מתוכננים (מנפיק מסמכים) מושהה בערימה גדולה
    const noCard = Array.from({ length: 500 }, (_, i) => ({ amount: 1, txnId: 'x' + i, d: '2026-08-19', phone: '0599999999' }));
    expect(pick([...noCard, now[0]])).toEqual({ attach: [now[0]], rest: [] });
  });

  it('NedarimSyncModal: סימון handled במנות (300), לא אלפי כתיבות בו-זמנית', () => {
    expect(modalSrc).toContain('i += 300');
    expect(modalSrc).toContain('await Promise.all(');
    // אסור לחזור לצורה הישנה — לולאת-ירי בלי המתנה על אלפי מזהים
    expect(modalSrc).not.toContain('for (const id of chargeIds) void m.markIncomingPayment');
  });
});
