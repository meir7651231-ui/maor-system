import { describe, it, expect } from 'vitest';
import {
  ayinActionVisible,
  ayinActive,
  ayinAdvanceLabel,
  ayinAllRows,
  ayinBoardItems,
  ayinDailyRows,
  filterAyinBoard,
  boqLineAmount,
  boqTotal,
  matCostTotal,
  namesToTemplateLines,
  templateLinesToNames,
  timeCostTotal,
  timeHoursTotal,
  featLabel,
  itemLabel,
  planAddName,
  planAyinAdvance,
  revertPatch,
  stageLabel,
  unitLabel,
} from '../ayin';
import cardSrc from '../../components/supporters/AyinCard.tsx?raw';
import namesBoardSrc from '../../components/supporters/AyinNamesBoard.tsx?raw';
import viewSrc from '../../components/supporters/SupportersView.tsx?raw';
import { DEFAULT_CONFIG, type OrgConfig } from '../../types/config';
import { emptyAyin, type AyinCase, type Supporter } from '../../types/domain';

function cfg(partial: Partial<OrgConfig> = {}): OrgConfig {
  return { ...DEFAULT_CONFIG, ...partial };
}

function caseOf(over: Partial<AyinCase> = {}): AyinCase {
  return { ...emptyAyin(), ...over };
}

function supOf(over: Partial<Supporter> = {}): Supporter {
  return {
    id: 'sp1',
    name: 'תומך',
    phone: '',
    email: '',
    address: '',
    idNum: '',
    cat: '',
    forWho: '',
    notes: '',
    count: 0,
    ils: 0,
    usd: 0,
    first: '',
    last: '',
    nextDate: '',
    donations: [],
    ...over,
  };
}

describe('term fallbacks resolve for the new keys', () => {
  it('generic defaults out of the box', () => {
    expect(featLabel(cfg())).toBe('מעקב טיפול');
    expect(itemLabel(cfg())).toBe('שם לטיפול');
    expect(unitLabel(cfg())).toBe('כמות');
    expect(stageLabel(cfg(), 'new')).toBe('חדש');
    expect(stageLabel(cfg(), 'lead')).toBe('בהכנה');
    expect(stageLabel(cfg(), 'eyes')).toBe('רישום');
    expect(stageLabel(cfg(), 'answer')).toBe('מסירה');
    expect(stageLabel(cfg(), 'done')).toBe('הושלם');
  });

  it('an org can rename them via terms', () => {
    const c = cfg({ terms: { 'nav.ayin': 'עופרת', 'entity.ayinUnit': 'עיניים', 'ayin.stage.lead': 'לעשות עופרת' } });
    expect(featLabel(c)).toBe('עופרת');
    expect(unitLabel(c)).toBe('עיניים');
    expect(stageLabel(c, 'lead')).toBe('לעשות עופרת');
    // key שלא נדרס נשאר בברירת המחדל
    expect(stageLabel(c, 'new')).toBe('חדש');
  });
});

describe('ayinActionVisible / advance / revert', () => {
  it('new stage needs at least one name', () => {
    expect(ayinActionVisible(caseOf({ stage: 'new', names: [] }))).toBe(false);
    expect(ayinActionVisible(caseOf({ stage: 'new', names: [{ id: 'a', name: 'x', eyes: '', done: false }] }))).toBe(true);
  });

  it('eyes stage needs at least one counted name', () => {
    expect(ayinActionVisible(caseOf({ stage: 'eyes', names: [{ id: 'a', name: 'x', eyes: '', done: false }] }))).toBe(false);
    expect(ayinActionVisible(caseOf({ stage: 'eyes', names: [{ id: 'a', name: 'x', eyes: 3, done: false }] }))).toBe(true);
  });

  it('done stage has no action', () => {
    expect(ayinActionVisible(caseOf({ stage: 'done' }))).toBe(false);
  });

  it('advances new → lead and emits a non-done event', () => {
    const a = caseOf({ stage: 'new', names: [{ id: 'a', name: 'x', eyes: '', done: false }] });
    const plan = planAyinAdvance(cfg(), 'משה', a)!;
    expect(plan.patch.stage).toBe('lead');
    expect(plan.event?.done).toBe(false);
    expect(plan.event?.title).toContain('משה');
  });

  it('advances lead → eyes and marks the event done', () => {
    const plan = planAyinAdvance(cfg(), 'משה', caseOf({ stage: 'lead' }))!;
    expect(plan.patch.stage).toBe('eyes');
    expect(plan.event?.done).toBe(true);
  });

  it('advances eyes → answer with the unit total in the title', () => {
    const a = caseOf({ stage: 'eyes', names: [{ id: 'a', name: 'x', eyes: 4, done: false }, { id: 'b', name: 'y', eyes: 3, done: false }] });
    const plan = planAyinAdvance(cfg(), 'משה', a)!;
    expect(plan.patch.stage).toBe('answer');
    expect(plan.event?.title).toContain('7');
  });

  it('answer first press sets answerPushed (stays in answer), second press completes', () => {
    const first = planAyinAdvance(cfg(), 'משה', caseOf({ stage: 'answer', answerPushed: false }))!;
    expect(first.patch.answerPushed).toBe(true);
    expect(first.patch.stage).toBeUndefined();
    const second = planAyinAdvance(cfg(), 'משה', caseOf({ stage: 'answer', answerPushed: true }))!;
    expect(second.patch.stage).toBe('done');
    expect(second.event?.done).toBe(true);
  });

  it('returns null when the action is not visible', () => {
    expect(planAyinAdvance(cfg(), 'משה', caseOf({ stage: 'new', names: [] }))).toBeNull();
  });

  it('revert before answer clears answerPushed; revert to answer/done keeps it', () => {
    expect(revertPatch('new')).toEqual({ stage: 'new', answerPushed: false });
    expect(revertPatch('eyes')).toEqual({ stage: 'eyes', answerPushed: false });
    expect(revertPatch('answer')).toEqual({ stage: 'answer' });
    expect(revertPatch('done')).toEqual({ stage: 'done' });
  });

  it('advance labels differ per stage', () => {
    expect(ayinAdvanceLabel(cfg(), caseOf({ stage: 'new' }))).toContain('בהכנה');
    expect(ayinAdvanceLabel(cfg(), caseOf({ stage: 'answer', answerPushed: false }))).toContain('דחיפה');
    expect(ayinAdvanceLabel(cfg(), caseOf({ stage: 'answer', answerPushed: true }))).toContain('הושלם');
  });
});

describe('planAddName — dedup by normalized name', () => {
  it('adds a fresh name', () => {
    const r = planAddName(caseOf(), 'ראובן', '', 'an1');
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.names).toHaveLength(1);
  });

  it('rejects empty', () => {
    const r = planAddName(caseOf(), '   ', '', 'an1');
    expect(r.ok).toBe(false);
  });

  it('rejects a duplicate normalized name (final letters / spaces ignored)', () => {
    const base = caseOf({ names: [{ id: 'a', name: 'שמעון', eyes: '', done: false }] });
    const r = planAddName(base, ' שמעון ', '', 'an2');
    expect(r.ok).toBe(false);
  });

  it('records a log entry when a count is provided', () => {
    const r = planAddName(caseOf(), 'לוי', 5, 'an1');
    expect(r.ok).toBe(true);
    if (r.ok) {
      expect(r.log).toBeDefined();
      expect(r.log![0].eyes).toBe(5);
    }
  });
});

describe('ayinDailyRows', () => {
  const today = '2026-07-22';

  it('includes only supporters touched today and builds the expected columns', () => {
    const touched = supOf({
      id: 's1',
      name: 'טופל היום',
      phone: '050',
      ayin: caseOf({ stage: 'lead', lastTouch: today, names: [{ id: 'n', name: 'א', eyes: 2, done: true }] }),
    });
    const stale = supOf({ id: 's2', name: 'ישן', ayin: caseOf({ stage: 'new', lastTouch: '2026-01-01' }) });
    const none = supOf({ id: 's3', name: 'ללא תיק' });
    const rows = ayinDailyRows(cfg(), [touched, stale, none], today);
    expect(rows).toHaveLength(2); // header + 1
    expect(rows[0][0]).toBe('שם');
    expect(rows[0][2]).toBe('כמות היום'); // unit term in header
    expect(rows[1][0]).toBe('טופל היום');
    expect(rows[1][3]).toBe('בהכנה'); // stage label
  });

  it('counts eyes from today log entries when present', () => {
    const sp = supOf({
      id: 's1',
      name: 'x',
      ayin: caseOf({ lastTouch: today, log: [{ date: today, eyes: 4 }, { date: today, eyes: 1 }] }),
    });
    const rows = ayinDailyRows(cfg(), [sp], today);
    expect(rows[1][2]).toBe(5);
  });

  it('header-only when nobody was touched today', () => {
    expect(ayinActive(undefined)).toBe(false);
    const rows = ayinDailyRows(cfg(), [supOf()], today);
    expect(rows).toHaveLength(1);
  });
});

// פריט א' (19.8): דוח מלא של כל השמות (שמות-לתפילה) — שורה פר-שם, להורדת-מנהל
describe('ayinAllRows — דוח שמות מלא', () => {
  it('שורה פר-שם על-פני כל התומכים; כותרת + תוכן', () => {
    const a = supOf({ id: 's1', name: 'משה', phone: '050', ayin: caseOf({ stage: 'eyes', names: [
      { id: 'n1', name: 'רפואה שלמה', eyes: 3, note: 'דחוף', done: false },
      { id: 'n2', name: 'הצלחה', eyes: '', done: true },
    ] }) });
    const b = supOf({ id: 's2', name: 'ללא תיק' }); // בלי ayin — מדולג
    const rows = ayinAllRows(cfg(), [a, b]);
    expect(rows).toHaveLength(3); // כותרת + 2 שמות
    expect(rows[0]).toEqual(['תורם/ת', 'טלפון', 'שם', 'כמות', 'הערה', 'סטטוס', 'שלב']);
    expect(rows[1]).toEqual(['משה', '050', 'רפואה שלמה', 3, 'דחוף', 'ממתין', 'רישום']);
    expect(rows[2][2]).toBe('הצלחה');
    expect(rows[2][3]).toBe(''); // כמות ריקה
    expect(rows[2][5]).toBe('טופל ✓');
  });

  it('שם ריק מדולג; אין שמות ⇒ כותרת בלבד', () => {
    const empty = supOf({ ayin: caseOf({ names: [{ id: 'x', name: '  ', eyes: '', done: false }] }) });
    expect(ayinAllRows(cfg(), [empty])).toHaveLength(1);
  });
});

// מסך-הטיפול (20.8, בקשת-בעלים "מה עם המסך טיפול") — הרשימה המלאה על-המסך
describe('ayinBoardItems + filterAyinBoard — מסך הטיפול', () => {
  const two = () => [
    supOf({ id: 's1', name: 'משה', phone: '050', ayin: caseOf({ stage: 'eyes', names: [
      { id: 'n1', name: 'רפואה שלמה', eyes: 3, note: 'דחוף', done: false },
      { id: 'n2', name: 'הצלחה', eyes: '', done: true },
    ] }) }),
    supOf({ id: 's2', name: 'ללא תיק' }),
  ];

  it('פריט פר-שם עם supporterId לקפיצה-לכרטיס — אותה סמנטיקה כמו ayinAllRows', () => {
    const items = ayinBoardItems(two());
    expect(items).toHaveLength(2); // בלי-ayin מדולג, שם ריק מדולג
    expect(items[0]).toEqual({
      supporterId: 's1', nameId: 'n1', supporter: 'משה', phone: '050',
      name: 'רפואה שלמה', eyes: 3, note: 'דחוף', done: false, stage: 'eyes',
    });
    expect(items[1].done).toBe(true);
    expect(items[1].eyes).toBe(''); // כמות ריקה נשארת ריקה
  });

  it('סינון סטטוס/שלב/טקסט (כולל חיפוש בהערה); ריק ⇒ הכול', () => {
    const items = ayinBoardItems(two());
    expect(filterAyinBoard(items, '', null, null)).toHaveLength(2);
    expect(filterAyinBoard(items, '', 'wait', null).map((x) => x.name)).toEqual(['רפואה שלמה']);
    expect(filterAyinBoard(items, '', 'done', null).map((x) => x.name)).toEqual(['הצלחה']);
    expect(filterAyinBoard(items, '', null, 'eyes')).toHaveLength(2);
    expect(filterAyinBoard(items, '', null, 'done')).toHaveLength(0);
    expect(filterAyinBoard(items, 'דחוף', null, null)).toHaveLength(1); // חיפוש בהערה
    expect(filterAyinBoard(items, 'משה', null, null)).toHaveLength(2); // חיפוש בשם-התומך
  });

  it('הגנת-מקור: מסך-השמות מחווט — שורה פותחת כרטיס, והכפתור קיים במסך-התורמים', () => {
    expect(namesBoardSrc).toContain('onOpenSupporter(it.supporterId)');
    expect(viewSrc).toContain('setAyinNamesOpen(true)');
    expect(viewSrc).toMatch(/onOpenSupporter=\{\(id\) => \{[\s\S]{0,80}setSelId\(id\)/);
    // הלוח-הקיים (תור פר-תומכ/ת) לא נגרע — שני המסכים חיים זה-לצד-זה
    expect(viewSrc).toContain('<AyinBoard onOpen={setSelId} />');
  });
});

describe('BOQ — כתב-כמויות / הצעת-מחיר (ורטיקל מסחרי)', () => {
  it('סכום-שורה = כמות × מחיר-יחידה; חסר/ריק ⇒ 0', () => {
    expect(boqLineAmount({ id: 'n1', name: 'פיתוח', eyes: 40, rate: 250, done: false })).toBe(10000);
    expect(boqLineAmount({ id: 'n2', name: 'ללא מחיר', eyes: 5, done: false })).toBe(0); // אין rate
    expect(boqLineAmount({ id: 'n3', name: 'ללא כמות', eyes: '', rate: 300, done: false })).toBe(0); // אין eyes
  });

  it('סה"כ-הצעה = סכום כל השורות', () => {
    const c = caseOf({
      names: [
        { id: 'n1', name: 'אפיון', eyes: 1, rate: 4000, done: true },
        { id: 'n2', name: 'פיתוח', eyes: 40, rate: 250, done: false },
        { id: 'n3', name: 'עיצוב', eyes: 2, rate: 1500, done: false },
      ],
    });
    expect(boqTotal(c)).toBe(4000 + 10000 + 3000); // 17000
  });

  it('תיק ריק ⇒ 0', () => {
    expect(boqTotal(caseOf())).toBe(0);
  });

  it('הכרטיס מגדר BOQ למסחרי בלבד (§46 כבוי) ומחשב הצעה/נגבה/יתרה', () => {
    // מגן-מקור: בעמותה (core.taxreceipt דלוק) ה-BOQ מוסתר; מסחרי ⇒ מוצג.
    expect(cardSrc).toContain("featureOn(cfg, 'supporters.ayin.boq') && !featureOn(cfg, 'core.taxreceipt')");
    expect(cardSrc).toContain('boqTotal(a)');
    expect(cardSrc).toContain('supIls(sp)'); // נגבה בפועל ל-P&L
    expect(cardSrc).toContain('סה"כ הצעה');
  });
});

describe('שעתון פר-פרויקט (timesheet → עלות-עבודה)', () => {
  it('סה"כ שעות = סכום השעות; ריק ⇒ 0', () => {
    expect(timeHoursTotal(caseOf())).toBe(0); // אין time
    const c = caseOf({ time: [{ date: '2026-08-01', hours: 8, note: 'פיתוח' }, { date: '2026-08-02', hours: 3.5, note: 'QA' }] });
    expect(timeHoursTotal(c)).toBe(11.5);
  });

  it('עלות-עבודה = סכום שעות×תעריף; שורה בלי תעריף ⇒ 0', () => {
    const c = caseOf({ time: [
      { date: '2026-08-01', hours: 8, note: 'פיתוח', rate: 200 },
      { date: '2026-08-02', hours: 4, note: 'עיצוב', rate: 150 },
      { date: '2026-08-03', hours: 5, note: 'ללא תעריף' },
    ] });
    expect(timeCostTotal(c)).toBe(8 * 200 + 4 * 150); // 2200 — השורה בלי תעריף לא מוסיפה
  });

  it('הכרטיס מגדר שעתון למסחרי (§46 כבוי) ומחשב רווח מול ההצעה', () => {
    expect(cardSrc).toContain("featureOn(cfg, 'supporters.ayin.time') && !featureOn(cfg, 'core.taxreceipt')");
    expect(cardSrc).toContain('timeCostTotal(a)');
    expect(cardSrc).toContain('עלות-עבודה');
    expect(cardSrc).toContain('רווח גולמי');
  });
});

describe('חומרים ורכש פר-פרויקט (materials → P&L מלא)', () => {
  it('עלות-חומרים = סכום כמות×מחיר; ריק ⇒ 0', () => {
    expect(matCostTotal(caseOf())).toBe(0); // אין mat
    const c = caseOf({ mat: [{ name: 'בטון', qty: 3, cost: 400 }, { name: 'ברזל', qty: 10, cost: 55 }] });
    expect(matCostTotal(c)).toBe(3 * 400 + 10 * 55); // 1750
  });

  it('רווח מלא = הצעה − עבודה − חומרים (בכרטיס)', () => {
    // מגן-מקור: הכרטיס מגדר חומרים למסחרי ומחשב totalCost + רווח מרוכז.
    expect(cardSrc).toContain("featureOn(cfg, 'supporters.ayin.mat') && !featureOn(cfg, 'core.taxreceipt')");
    expect(cardSrc).toContain('matCostTotal(a)');
    expect(cardSrc).toContain('const totalCost = cost + matCost');
    expect(cardSrc).toContain('quote - totalCost');
    expect(cardSrc).toContain('רווחיות הפרויקט');
    expect(cardSrc).toContain('חומרים ורכש');
  });
});

describe('תבניות-הצעה (למידה מ-BuildSmart: DraftQuote + projectTemplates)', () => {
  it('פריטים → שורות-תבנית (שם·כמות·מחיר); ריקי-שם מדולגים', () => {
    const names = [
      { id: 'n1', name: 'אפיון', eyes: 1, rate: 4000, done: true },
      { id: 'n2', name: 'פיתוח', eyes: 40, rate: 250, done: false },
      { id: 'n3', name: '  ', eyes: 5, done: false }, // ריק — מדולג
    ];
    expect(namesToTemplateLines(names)).toEqual([
      { name: 'אפיון', qty: 1, rate: 4000 },
      { name: 'פיתוח', qty: 40, rate: 250 },
    ]);
  });

  it('שורות-תבנית → פריטים חדשים עם מזהים ותעריף', () => {
    const out = templateLinesToNames(
      [{ name: 'עיצוב', qty: 2, rate: 1500 }, { name: 'בלי מחיר', qty: 3, rate: 0 }, { name: ' ', qty: 1, rate: 9 }],
      (i) => 'x' + i,
    );
    expect(out).toEqual([
      { id: 'x0', name: 'עיצוב', eyes: 2, done: false, rate: 1500 },
      { id: 'x1', name: 'בלי מחיר', eyes: 3, done: false }, // rate=0 ⇒ לא נכתב
    ]);
  });

  it('סבב מלא: פריטים → תבנית → פריטים (שימור שם/כמות/מחיר)', () => {
    const names = [{ id: 'a', name: 'פיתוח', eyes: 40, rate: 250, done: true }];
    const lines = namesToTemplateLines(names);
    const back = templateLinesToNames(lines, (i) => 'q' + i);
    expect(back[0]).toMatchObject({ name: 'פיתוח', eyes: 40, rate: 250, done: false });
  });

  it('הכרטיס מחווט שמירה/החלה/מחיקה של תבניות (מגן-מקור)', () => {
    expect(cardSrc).toContain('saveQuoteTemplate');
    expect(cardSrc).toContain('applyTpl(sp.id, t.id)');
    expect(cardSrc).toContain('תבניות-הצעה');
    expect(cardSrc).toContain('templatesRaw || []'); // בלי ?? בסלקטור zustand (React #185)
  });
});

/* 🐛 ratchet (לילה 17.12.2026): חיפוש-הספרות במסך-השמות הכיר רק את sp.phone ⇒ תורם שמספרו
   נשמר ב"טלפונים נוספים" (phones[], 13.10) לא נמצא. התצוגה (phone) נשארת המספר-הראשי. */
describe('🐛 מסך-השמות — חיפוש-ספרות מכיר טלפונים-נוספים (phones[])', () => {
  const names = [{ id: 'n1', name: 'רפואה שלמה', eyes: 1, done: false }];
  const list = () => [
    supOf({ id: 's1', name: 'משה', phone: '050-1111111', phones: [{ id: 'p1', num: '+1 (718) 555-9876' }, { id: 'p2', num: '' }], ayin: caseOf({ names }) }),
    supOf({ id: 's2', name: 'דוד', phone: '052-2222222', ayin: caseOf({ names }) }),
  ];

  it('רצף-ספרות ממספר-נוסף מוצא את התורם; המספר-הראשי ממשיך לעבוד', () => {
    const items = ayinBoardItems(list());
    expect(filterAyinBoard(items, '9876', null, null).map((x) => x.supporterId)).toEqual(['s1']);
    expect(filterAyinBoard(items, '718-555', null, null).map((x) => x.supporterId)).toEqual(['s1']);
    expect(filterAyinBoard(items, '2222', null, null).map((x) => x.supporterId)).toEqual(['s2']);
    expect(filterAyinBoard(items, '0000', null, null)).toHaveLength(0);
  });

  it('התצוגה לא משתנה: phone = הראשי; בלי phones[] אין שדה חדש (ביט-זהה)', () => {
    const [a, b] = ayinBoardItems(list());
    expect(a.phone).toBe('050-1111111');
    expect(a.morePhoneDigits).toEqual(['17185559876']); // ריק מסונן
    expect('morePhoneDigits' in b).toBe(false);
  });

  it('חסין לרשומה פגומה (phones לא-מערך / איבר null)', () => {
    const bad = [
      supOf({ id: 's3', name: 'א', phones: 'x' as never, ayin: caseOf({ names }) }),
      supOf({ id: 's4', name: 'ב', phones: [null as never, { id: 'p3', num: '03-7654321' }], ayin: caseOf({ names }) }),
    ];
    const items = ayinBoardItems(bad);
    expect(filterAyinBoard(items, '7654', null, null).map((x) => x.supporterId)).toEqual(['s4']);
  });
});
