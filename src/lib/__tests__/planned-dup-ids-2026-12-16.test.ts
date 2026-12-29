/**
 * רצ'ט — 🧬 מזהים כפולים ברשימות-פנימיות שנשארו בלי ריפוי (לילה 16.12.2026; המשך ל-dup-ids-2026-12-13).
 *
 * הבאג: `chargePlanned` / `cancelPlannedCharge` מאתרים חיוב-מתוכנן לפי id. שני חיובים עם אותו מזהה (נתונים ישנים,
 * או מונה-seq שנשאר נמוך כשה-meta לא נטען — רצפת-המונה לא ספרה מזהי pc/pcg/d/shpc) ⇒ חיוב **אחד** (קבלה אחת)
 * סימן את **שניהם** כ"חויב", וביטול ביטל את שניהם: הבטחת-תשלום נעלמה בשקט.
 * התיקון: אותו ריפוי דטרמיניסטי (טעינה = עדכון-חי) גם ל-plannedCharges (תומך/שיבוץ/שיוך-חנות), docs (משפחה),
 * components (מוצר-חנות) + הרצפה סופרת אותם.
 */
import { describe, expect, it } from 'vitest';
import { allNestedIds, healNestedIds, ownSeqFloor } from '../dupIds';
import { migrate } from '../../store/persist';
import { applyEntityPartial } from '../cloud-merge';
import { useApp } from '../../store/useApp';
import { emptyDb, type Db, type PlannedCharge, type Supporter } from '../../types/domain';

const pc = (id: string, date: string, over: Partial<PlannedCharge> = {}): PlannedCharge => ({ id, date, amount: 100, cur: '₪', method: 'credit', cat: '', ...over });
const sup = (over: Partial<Supporter> = {}): Supporter => ({
  id: 'sp1', name: 'משפחת כהן', phone: '', email: '', address: '', idNum: '', cat: '', donations: [], count: 0, ils: 0, usd: 0, first: '', last: '', nextDate: '',
  ...over,
} as unknown as Supporter);
const TWINS = [pc('pc7', '2026-12-01'), pc('pc7', '2027-01-01'), pc('pc7', '2027-02-01')];

describe('🧬 healNestedIds — טהור, אותה הפניה כשתקין', () => {
  it('חיובים-מתוכננים כפולים ⇒ הראשון שומר, השאר id~index; תקין/אוסף-אחר/בלי-שדה ⇒ אותה הפניה', () => {
    const s = { id: 'sp1', plannedCharges: TWINS };
    expect(healNestedIds('supporters', s).plannedCharges.map((p) => p.id)).toEqual(['pc7', 'pc7~1', 'pc7~2']);
    const ok = { id: 'sp1', plannedCharges: [pc('pc1', '2026-12-01'), pc('pc2', '2027-01-01')] };
    expect(healNestedIds('supporters', ok)).toBe(ok);
    expect(healNestedIds('events', s)).toBe(s);
    const bare = { id: 'sp2' };
    expect(healNestedIds('supporters', bare)).toBe(bare);
  });
  it('מסמכי-משפחה ורכיבי-מוצר; הרכיב הראשון שומר מזהה (componentId קיים ממשיך להצביע עליו)', () => {
    expect(healNestedIds('families', { docs: [{ id: 'd3' }, { id: 'd3' }] }).docs.map((d) => d.id)).toEqual(['d3', 'd3~1']);
    expect(healNestedIds('shopProducts', { components: [{ id: 'shpc1' }, { id: '' }, { id: 'shpc1' }] }).components.map((c) => c.id)).toEqual(['shpc1', 'shpc~1', 'shpc1~2']);
  });
});

describe('💸 חיוב/ביטול של חיוב-מתוכנן נוגע רק בחיוב אחד', () => {
  it('migrate מרפא; chargePlanned מסמן רק את הנבחר, cancelPlannedCharge מבטל רק את הנבחר', () => {
    const db = migrate({ ...emptyDb(), supporters: [sup({ plannedCharges: TWINS })] })!;
    const plans = db.supporters[0].plannedCharges!;
    expect(new Set(plans.map((p) => p.id)).size).toBe(3);
    useApp.setState({ db });
    const r = useApp.getState().chargePlanned('sp1', plans[0].id);
    expect(r.ok).toBe(true);
    useApp.getState().cancelPlannedCharge('sp1', plans[2].id, '2026-12-16');
    const after = useApp.getState().db.supporters[0];
    expect(after.plannedCharges!.map((p) => [!!p.chargedRid, !!p.cancelledAt])).toEqual([[true, false], [false, false], [false, true]]);
    expect(after.donations).toHaveLength(1); // קבלה אחת ⇒ חיוב אחד מסומן
  });
  it('תקין ⇒ migrate לא נוגע (אותם מזהים)', () => {
    const ok = [pc('pc1', '2026-12-01'), pc('pc2', '2027-01-01')];
    expect(migrate({ ...emptyDb(), supporters: [sup({ plannedCharges: ok })] })!.supporters[0].plannedCharges!.map((p) => p.id)).toEqual(['pc1', 'pc2']);
  });
  it('עדכון-חי מהענן ⇒ אותם מזהים בדיוק כמו בטעינה (תומך · שיבוץ · שיוך-חנות)', () => {
    const viaLoad = migrate({ ...emptyDb(), supporters: [sup({ plannedCharges: TWINS })] })!.supporters[0].plannedCharges!.map((p) => p.id);
    const viaLive = applyEntityPartial({ ...emptyDb(), supporters: [sup()] } as Db, 'supporters', [{ id: 'sp1', data: { ...sup({ plannedCharges: TWINS }) }, deleted: false }])
      .supporters[0].plannedCharges!.map((p) => p.id);
    expect(viaLive).toEqual(viaLoad);
    for (const col of ['enrollments', 'shopAssignments'] as const) {
      const live = applyEntityPartial(emptyDb(), col, [{ id: 'x1', data: { id: 'x1', plannedCharges: TWINS }, deleted: false }]);
      expect((live[col][0] as { plannedCharges?: PlannedCharge[] }).plannedCharges!.map((p) => p.id)).toEqual(['pc7', 'pc7~1', 'pc7~2']);
    }
  });
});

describe('🔢 רצפת-המונה סופרת גם pc / pcg / d / shpc', () => {
  it('מזהה-פנימי עם תג-המכשיר מרים את הרצפה מעליו', () => {
    const tag = 'k3x9z';
    const db = {
      supporters: [{ id: 'sp1', plannedCharges: [{ id: 'pc40' + tag, installmentOf: 'pcg41' + tag }] }],
      families: [{ id: 'f2', docs: [{ id: 'd50' + tag }] }],
      shopProducts: [{ id: 'shp3', components: [{ id: 'shpc60' + tag }] }],
    };
    expect(ownSeqFloor(allNestedIds({ supporters: db.supporters }), tag)).toBe(42);
    expect(ownSeqFloor(allNestedIds({ families: db.families }), tag)).toBe(51);
    expect(ownSeqFloor(allNestedIds(db), tag)).toBe(61);
  });
});
