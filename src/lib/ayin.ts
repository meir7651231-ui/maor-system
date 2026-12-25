/**
 * לוגיקת "מעקב טיפול" (feature supporters.ayin) — פונקציות טהורות בלבד:
 * סדר השלבים, פענוח תוויות דרך מילון המונחים (termOf), חוקיות כפתור-החכם,
 * מעברי שלב ובניית שורות הדוח היומי. אין כאן React / DOM / store — הכול נבדק ביחידה.
 *
 * הפיצ'ר כללי לחלוטין: כל טקסט גלוי עובר דרך termOf כדי שכל ארגון יקרא לו בשמו
 * (nav.ayin / entity.ayinItem / entity.ayinUnit + תוויות השלבים ayin.stage.*).
 * מפתחות השלבים הפנימיים (new/lead/eyes/answer/done) קבועים — רק התצוגה משתנה.
 */
import { emptyAyin, type AyinCase, type AyinLog, type AyinName, type AyinRound, type AyinStage, type Supporter } from '../types/domain';
import type { OrgConfig } from '../types/config';
import type { Cell } from './csvx';
import { termOf } from './config';
import { dedupeIds } from './dupIds';
import { normSearch } from './validate';
import { isoToday } from './date-util';

/** סדר השלבים — קבוע; התוויות נגזרות דרך termOf. */
export const AYIN_STAGES: readonly AyinStage[] = ['new', 'lead', 'eyes', 'answer', 'done'];

/** ברירות מחדל ניטרליות לתוויות השלבים (ניתנות לשינוי-שם באשף). */
const STAGE_FALLBACK: Record<AyinStage, string> = {
  new: 'חדש',
  lead: 'בהכנה',
  eyes: 'רישום',
  answer: 'מסירה',
  done: 'הושלם',
};

/** תווית שלב מותאמת-ארגון. */
export function stageLabel(cfg: OrgConfig, stage: AyinStage): string {
  return termOf(cfg, 'ayin.stage.' + stage, STAGE_FALLBACK[stage]);
}

/** שם הפיצ'ר (כותרת הלוח/הכרטיס). */
export function featLabel(cfg: OrgConfig): string {
  return termOf(cfg, 'nav.ayin', 'מעקב טיפול');
}

/** שם פריט בודד למעקב. */
export function itemLabel(cfg: OrgConfig): string {
  return termOf(cfg, 'entity.ayinItem', 'שם לטיפול');
}

/** שם מונה הפריט. */
export function unitLabel(cfg: OrgConfig): string {
  return termOf(cfg, 'entity.ayinUnit', 'כמות');
}

/** מיקום השלב בסדר (0..4). */
export function stageIndex(stage: AyinStage): number {
  const i = AYIN_STAGES.indexOf(stage);
  return i < 0 ? 0 : i;
}

/** השלב הבא, או null בשלב האחרון. */
export function nextStage(stage: AyinStage): AyinStage | null {
  const i = stageIndex(stage);
  return i < AYIN_STAGES.length - 1 ? AYIN_STAGES[i + 1] : null;
}

/** patch לחזרה לשלב קודם — חזרה לפני שלב המסירה מבטלת את דגל הדחיפה. */
export function revertPatch(stage: AyinStage): Partial<AyinCase> {
  const patch: Partial<AyinCase> = { stage };
  if (stageIndex(stage) < stageIndex('answer')) patch.answerPushed = false;
  return patch;
}

/** נרמול שם להשוואת כפילויות — נרמול חיפוש עברי + הסרת רווחים (כמו normName במקור). */
export function normName(s: string): string {
  return normSearch(s).replace(/\s/g, '');
}

/**
 * לוח-מעקב 3.9: שלב מנורמל — ayin בלי stage / שלב לא-מוכר (לגאסי/ענן) נחשב 'new'.
 * בלי זה הכפתור-החכם הוצג עם תווית ריקה ולחיצה נפלה לענף 'answer' (כתיבה שגויה בשקט).
 */
function stageOf(a: Pick<AyinCase, 'stage'>): AyinStage {
  return AYIN_STAGES.includes(a.stage) ? a.stage : 'new';
}

/** תיק מנורמל — כל המערכים קיימים (ayin חלקי מלגאסי/ענן) והשלב תקין. */
function normAyin(a: AyinCase): AyinCase {
  return { ...emptyAyin(), ...a, stage: stageOf(a) };
}

/** האם התיק "פעיל" — כלומר עבר אינטראקציה כלשהי ולכן מופיע בלוח הטיפול. */
export function ayinActive(a: AyinCase | null | undefined): boolean {
  if (!a) return false;
  return (
    stageOf(a) !== 'new' ||
    (a.names ?? []).length > 0 ||
    !!a.lastTouch ||
    (a.answers ?? []).length > 0 ||
    (a.log ?? []).length > 0
  );
}

/**
 * מי מופיע בלוח-המעקב (הכרעת-בעלים 3.9 "הלקוח לא נעלם ממעקב טיפול"): מקרה פעיל שעדיין
 * **לא הושלם**. 'done' יורד מהלוח (נשאר בכרטיס, בדוחות, ובסינון "הושלם" של הלוח).
 * הלגאסי השאיר גם מקרים שהושלמו — הבעלים ביקש שייעלמו.
 */
export function ayinOnBoard(a: AyinCase | null | undefined): boolean {
  return !!a && ayinActive(a) && stageOf(a) !== 'done';
}

/** סכום המונים על פני כל הפריטים. ayin חלקי (בלי names) ⇒ 0 — לא קורס (לוח-מעקב 3.9). */
export function eyesTotal(a: AyinCase): number {
  return (a.names ?? []).reduce((t, x) => t + (+x.eyes || 0), 0);
}

/**
 * כתב-כמויות (BOQ) — סכום שורה בודדת: כמות(eyes) × מחיר-יחידה(rate).
 * ריק/חסר ⇒ 0. טהור. (ורטיקל מסחרי: הצעת-מחיר מפורטת.)
 */
export function boqLineAmount(n: AyinName): number {
  return (+n.eyes || 0) * (n.rate || 0);
}

/** סה"כ ההצעה — סכום שורות כתב-הכמויות של התיק (פרויקט). טהור. */
export function boqTotal(a: AyinCase): number {
  return a.names.reduce((t, n) => t + boqLineAmount(n), 0);
}

/** סה"כ שעות בשעתון-הפרויקט. טהור. */
export function timeHoursTotal(a: AyinCase): number {
  return (a.time || []).reduce((t, e) => t + (+e.hours || 0), 0);
}

/** עלות-העבודה — סכום (שעות × תעריף) של רשומות-השעתון. טהור. */
export function timeCostTotal(a: AyinCase): number {
  return (a.time || []).reduce((t, e) => t + (+e.hours || 0) * (e.rate || 0), 0);
}

/** עלות-החומרים/רכש — סכום (כמות × מחיר-יחידה) של רשומות-החומרים. טהור. */
export function matCostTotal(a: AyinCase): number {
  return (a.mat || []).reduce((t, m) => t + (+m.qty || 0) * (+m.cost || 0), 0);
}

/** שורות-פריטים (BOQ) → שורות-תבנית (שם·כמות·מחיר). ריקי-שם מדולגים. טהור. */
export function namesToTemplateLines(names: AyinName[]): { name: string; qty: number; rate: number }[] {
  return names
    .filter((n) => n.name.trim())
    .map((n) => ({ name: n.name.trim(), qty: +n.eyes || 0, rate: n.rate || 0 }));
}

/** שורות-תבנית → פריטים חדשים (AyinName), עם מזהים מסופק-המזהים. טהור. */
export function templateLinesToNames(
  lines: { name: string; qty: number; rate: number }[],
  nextId: (i: number) => string,
): AyinName[] {
  return lines
    .filter((l) => (l.name || '').trim())
    .map((l, i) => ({
      id: nextId(i),
      name: l.name.trim(),
      eyes: +l.qty || 0,
      done: false,
      ...(l.rate > 0 ? { rate: l.rate } : {}),
    }));
}

/**
 * האם הכפתור-החכם מוצג בשלב הנוכחי — שלב 'new' דורש לפחות פריט אחד,
 * שלב 'eyes' דורש שנרשם מונה לפחות לאחד הפריטים, 'done' מסתיים.
 */
export function ayinActionVisible(a: AyinCase): boolean {
  const st = stageOf(a);
  const names = a.names ?? [];
  if (st === 'done') return false;
  if (st === 'new') return names.length > 0;
  if (st === 'eyes') return names.some((n) => n.eyes !== '' && n.eyes != null);
  return true;
}

/** תווית הכפתור-החכם (המקדם לשלב הבא) לפי השלב הנוכחי. */
export function ayinAdvanceLabel(cfg: OrgConfig, a: AyinCase): string {
  const st = stageOf(a);
  if (st === 'new') return stageLabel(cfg, 'lead') + ' ←';
  if (st === 'lead') return '✓ אישור — ' + stageLabel(cfg, 'lead');
  if (st === 'eyes') return stageLabel(cfg, 'answer') + ' ←';
  if (st === 'answer') {
    if (!a.answerPushed) return '📞 דחיפה ללוח';
    // 💳 שער-תשלום (opt-in): הלוח הציג "✓ הושלם" ואז סירב בטוסט — הכפתור מכריז על מה שיקרה באמת.
    if (cfg.features?.['supporters.ayin.paygate'] === true && !a.paid) return '💳 תשלום לפני הושלם';
    return '✓ ' + stageLabel(cfg, 'done');
  }
  return '';
}

/** תוצאת תכנון מעבר-שלב — patch לתיק, מפרט אירוע לוח, וטוסט. */
export interface AyinAdvancePlan {
  patch: Partial<AyinCase>;
  /** אירוע שיש לכתוב ללוח (null = אין). */
  event: { title: string; done: boolean } | null;
  toast: string;
  /** נחסם ע"י שער-התשלום — טוסט בלבד, ה-store לא נוגע בתיק (ולא מחתים lastTouch). */
  blocked?: boolean;
}

/**
 * תכנון פעולת הכפתור-החכם — טהור (לא נוגע ב-store/לוח). מחזיר null אם הכפתור
 * לא אמור לפעול בשלב הנוכחי. ה-store מיישם את ה-patch ויוצר את אירוע הלוח.
 */
export function planAyinAdvance(
  cfg: OrgConfig,
  name: string,
  raw: AyinCase,
): AyinAdvancePlan | null {
  // לוח-מעקב 3.9: ayin חלקי/בלי-שלב (לגאסי/ענן) — מנרמלים לפני התכנון (בלי זה: TypeError או ענף-'answer' שגוי)
  const a = normAyin(raw);
  if (!ayinActionVisible(a)) return null;
  const feat = featLabel(cfg);
  const item = itemLabel(cfg);
  const unit = unitLabel(cfg);
  const st = a.stage;
  if (st === 'new') {
    return {
      patch: { stage: 'lead' },
      event: { title: `${feat}: ${stageLabel(cfg, 'lead')} — ${name} (${a.names.length} ${item})`, done: false },
      toast: `נרשמו ${a.names.length} — נכנס ללוח: ${stageLabel(cfg, 'lead')}`,
    };
  }
  if (st === 'lead') {
    return {
      patch: { stage: 'eyes' },
      event: { title: `${feat}: ${stageLabel(cfg, 'lead')} ✓ — ${name}`, done: true },
      toast: `אושר — נרשם בלוח ובדוח. עכשיו: ${stageLabel(cfg, 'eyes')}`,
    };
  }
  if (st === 'eyes') {
    const eyes = eyesTotal(a);
    return {
      patch: { stage: 'answer' },
      event: { title: `${feat}: ${stageLabel(cfg, 'answer')} — ${name} (${eyes} ${unit})`, done: false },
      toast: `נרשם — נכנס ללוח: ${stageLabel(cfg, 'answer')}`,
    };
  }
  // st === 'answer'
  if (!a.answerPushed) {
    return {
      patch: { answerPushed: true },
      event: { title: `${feat}: ${stageLabel(cfg, 'answer')} — ${name}`, done: false },
      toast: 'נמסר — נרשם בלוח היומי ובכרטיס',
    };
  }
  // 💳 שער-תשלום (בקשת-בעלים 25.8, opt-in supporters.ayin.paygate): אי-אפשר
  // להשלים תיק בלי שסומן "שולם". חסימה-רכה — patch ריק + טוסט (אין מעבר-שלב).
  if (cfg.features?.['supporters.ayin.paygate'] === true && !a.paid) {
    return { patch: {}, event: null, toast: '💳 יש לרשום תשלום (שולם) לפני השלמת הטיפול', blocked: true };
  }
  return {
    patch: { stage: 'done' },
    event: { title: `${feat}: ${stageLabel(cfg, 'done')} — ${name}`, done: true },
    toast: 'הטיפול הושלם ✓ — נרשם בלוח',
  };
}

/**
 * הוספת פריט לתיק — טהור. dedup לפי שם מנורמל. מחזיר תיק חדש + אולי רשומת log,
 * או שגיאה (השם ריק / כבר קיים).
 */
export function planAddName(
  a: AyinCase,
  rawName: string,
  eyes: number | '',
  id: string,
): { ok: true; names: AyinCase['names']; log?: AyinCase['log'] } | { ok: false; error: string } {
  const nm = rawName.trim();
  if (!nm) return { ok: false, error: 'הקלידו שם לפני ההוספה' };
  const key = normName(nm);
  if (a.names.some((x) => normName(x.name) === key)) {
    return { ok: false, error: `השם "${nm}" כבר ברשימה` };
  }
  // 🧬 (13.12.2026): מגן אחרון — מזהה שכבר ברשימה (מונה שחזר אחורה) מקבל סיומת, אחרת שני פריטים "תאומים"
  const safeId = id && a.names.some((x) => x.id === id) ? id + '~' + a.names.length : id;
  const names = [...a.names, { id: safeId, name: nm, eyes, done: false }];
  if (eyes !== '' && eyes != null) {
    return { ok: true, names, log: [{ date: isoToday(), eyes: +eyes, name: nm }, ...a.log] };
  }
  return { ok: true, names };
}

/* ── 🧿 היסטוריית-השמות (24.12.2026, בקשות מירי) ── */

/** הסבבים שנסגרו + השמות הנוכחיים (השמות של הסבב הפתוח קודמים כשיש) — לא מאבד שם. */
function archiveNames(a: AyinCase, today: string): AyinRound[] | undefined {
  const names = (a.names ?? []).filter((n) => (n.name || '').trim());
  if (!names.length) return a.past;
  return [{ date: a.lastTouch || today, names }, ...(a.past ?? [])];
}

/**
 * פתיחת סבב חדש — טהור. השמות הנוכחיים (עם הכמות, ההערה והסימון) עוברים ל-past במקום להימחק;
 * סבב חדש = תשלום חדש ומפתחות-אירועים נקיים (אחרת revert בסבב 2 מוחק אירועי-לוח של סבב 1).
 */
export function newRoundPatch(a: AyinCase, today: string): Partial<AyinCase> {
  const past = archiveNames(a, today);
  return { stage: 'new', names: [], answerPushed: false, paid: false, boardEventIds: {}, ...(past ? { past } : {}) };
}

/** ההיסטוריה לתצוגה: סבבים שנסגרו, ובתיק שהושלם — גם השמות שלו (הם כבר לא ברשימה הפתוחה). */
export function ayinNameHistory(a: AyinCase): AyinRound[] {
  const past = a.past ?? [];
  if (stageOf(a) !== 'done') return past;
  const names = (a.names ?? []).filter((n) => (n.name || '').trim());
  return names.length ? [{ date: a.lastTouch, names }, ...past] : past;
}

/**
 * רישום כמות ששונתה בשורת-השם בהיסטוריית הכמות — טהור. עד היום רק כמות שהוקלדה **ברגע ההוספה**
 * נרשמה. רישום אחד לשם ליום: הקלדה ספרה-ספרה ("1" ⇒ "12") ותיקון באותו יום מעדכנים אותו; ריקון
 * השדה מסיר אותו; כמות זהה לרישום הקודם של אותו שם לא נרשמת שוב. שם אחר לעולם לא נוגעים בו.
 */
export function upsertEyesLog(log: AyinLog[], name: string, eyes: number | '', today: string): AyinLog[] {
  const mine = (l: AyinLog) => (l.name ?? '') === name;
  const i = log.findIndex((l) => l.date === today && mine(l));
  const rest = i < 0 ? log : log.filter((_, j) => j !== i);
  if (eyes === '') return rest;
  if (rest.find(mine)?.eyes === eyes) return rest;
  const entry: AyinLog = { date: today, eyes, name };
  if (i < 0) return [entry, ...log];
  return log.map((l, j) => (j === i ? entry : l));
}

/** מיזוג תיקי-טיפול של שני כרטיסים — טהור; שום שם, רישום או תשובה לא נעלמים. השומר גובר בשדות הבודדים. */
export function mergeAyinCases(keepRaw: AyinCase | undefined, dropRaw: AyinCase | undefined): AyinCase | undefined {
  if (!keepRaw || !dropRaw) return keepRaw ?? dropRaw;
  const keep = normAyin(keepRaw);
  const drop = normAyin(dropRaw);
  const keepOpen = keep.stage !== 'done';
  const dropOpen = drop.stage !== 'done';
  // תיק פתוח גובר על תיק שהושלם; השמות של זה שהושלם עוברים להיסטוריה
  const [base, other] = !keepOpen && dropOpen && drop.names.length ? [drop, keep] : [keep, drop];
  const extra: AyinName[] = [];
  const toPast: AyinName[] = [];
  for (const n of other.names) {
    if (!(n.name || '').trim()) continue;
    const same = base.names.find((x) => normName(x.name) === normName(n.name));
    if (same) {
      if (same.eyes === n.eyes && (same.note ?? '') === (n.note ?? '')) continue; // אותה שורה בשני הכרטיסים
      toPast.push(n);
    } else if (keepOpen === dropOpen) extra.push(n);
    else toPast.push(n);
  }
  const byDate = <T extends { date: string }>(x: T[], y: T[]): T[] => [...x, ...y].sort((p, q) => (q.date || '').localeCompare(p.date || ''));
  const past = byDate<AyinRound>([...(toPast.length ? [{ date: other.lastTouch, names: toPast }] : []), ...(base.past ?? [])], other.past ?? []);
  const time = [...(base.time ?? []), ...(other.time ?? [])];
  const mat = [...(base.mat ?? []), ...(other.mat ?? [])];
  return {
    ...base,
    names: dedupeIds([...base.names, ...extra], 'an'),
    log: byDate(base.log, other.log),
    answers: byDate(base.answers, other.answers),
    ...(base.time || other.time ? { time } : {}),
    ...(base.mat || other.mat ? { mat } : {}),
    ...(base.kit || other.kit ? { kit: base.kit ?? other.kit } : {}),
    note: base.note || other.note,
    answeredNote: base.answeredNote || other.answeredNote,
    nextTalk: base.nextTalk || other.nextTalk,
    nextTalkTime: base.nextTalk ? base.nextTalkTime : other.nextTalkTime,
    lastTouch: base.lastTouch > other.lastTouch ? base.lastTouch : other.lastTouch,
    ...(past.length ? { past } : {}),
  };
}

/**
 * שורות הדוח היומי — כל מי שטופל היום (lastTouch או רשומת log מהיום).
 * כותרות עוברות דרך מילון המונחים כדי להישאר כלליות. שורה ראשונה = כותרות.
 */
export function ayinDailyRows(cfg: OrgConfig, supporters: Supporter[], todayIso: string): Cell[][] {
  const unit = unitLabel(cfg);
  const item = itemLabel(cfg);
  const rows: Cell[][] = [
    ['שם', 'טלפון', `${unit} היום`, 'שלב', item, 'מתי לדבר שוב', 'הערה'],
  ];
  const touched = supporters.filter(
    (sp) => sp.ayin && (sp.ayin.lastTouch === todayIso || sp.ayin.log?.some((l) => l.date === todayIso)),
  );
  for (const sp of touched) {
    // 🐛 נחיל-עמוק (13.8): ayin חלקי (מלגאסי/ענן, חסר log/names/answers) הפיל את
    // הדוח ואת מסך-התורמים. מיזוג עם emptyAyin מבטיח את כל המערכים.
    const a = { ...emptyAyin(), ...sp.ayin! };
    const logToday = a.log.filter((l) => l.date === todayIso);
    // לוח-מעקב 3.9: בלי רישום-log מהיום העמודה ריקה. הלגאסי (:1619) נפל למונה-פר-תיק `sp.ayin.eyes`
    // (שדה שאין ב-React); הנפילה הקודמת ל-eyesTotal הציגה סכום-כל-הזמנים תחת כותרת "היום" — שגוי.
    const eyesToday = logToday.length ? logToday.reduce((t, l) => t + (+l.eyes || 0), 0) : '';
    // סבב שנסגר היום (24.12.2026) — השמות שלו טופלו היום ונשארים בדוח גם אחרי שנפתח סבב חדש
    const namesLine = [...a.names, ...(a.past ?? []).filter((r) => r.date === todayIso).flatMap((r) => r.names)]
      .map((n) => n.name + (n.eyes !== '' && n.eyes != null ? ' ·' + n.eyes : '') + (n.done ? ' ✓' : ''))
      .join(' · ');
    const noteLine = a.answers.map((x) => x.note).join(' | ') || a.note || '';
    rows.push([
      sp.name,
      sp.phone || '',
      eyesToday,
      stageLabel(cfg, a.stage),
      namesLine,
      a.nextTalk ? fmtD(a.nextTalk) : '',
      noteLine,
    ]);
  }
  return rows;
}

/** תצוגת תאריך DD/MM/YYYY מ-ISO (מקומי לדוח). */
function fmtD(iso: string): string {
  if (!iso) return '';
  const [y, m, d] = iso.split('-');
  return `${d}/${m}/${y}`;
}

/**
 * דוח מלא של כל השמות (למשל שמות-לתפילה) בכרטיסי מעקב-הטיפול — שורה פר-שם,
 * להורדת-מנהל בסגנון דוחות-התרומות (בקשת-בעלים 19.8 פריט א'). כולל תורם/ת,
 * טלפון, שם, כמות (עיניים), הערה, סטטוס-טיפול ושלב. מכבד את הרשאת-הייעוד
 * (המסננים בקריאה). ayin חלקי (לגאסי/ענן) ממוזג עם emptyAyin (הגנת-קריסה).
 */
export function ayinAllRows(cfg: OrgConfig, supporters: Supporter[]): Cell[][] {
  const unit = unitLabel(cfg);
  const rows: Cell[][] = [['תורם/ת', 'טלפון', 'שם', unit, 'הערה', 'סטטוס', 'שלב']];
  for (const sp of supporters) {
    if (!sp.ayin) continue;
    const a = { ...emptyAyin(), ...sp.ayin };
    for (const n of a.names) {
      if (!n.name.trim()) continue;
      rows.push([
        sp.name,
        sp.phone || '',
        n.name,
        n.eyes !== '' && n.eyes != null ? n.eyes : '',
        n.note || '',
        n.done ? 'טופל ✓' : 'ממתין',
        stageLabel(cfg, a.stage),
      ]);
    }
    // 🧿 (24.12.2026): גם שמות מסבבים שנסגרו — "דוח מלא של כל השמות"
    for (const r of a.past ?? []) {
      for (const n of r.names) {
        if (!(n.name || '').trim()) continue;
        rows.push([
          sp.name,
          sp.phone || '',
          n.name,
          n.eyes !== '' && n.eyes != null ? n.eyes : '',
          n.note || '',
          n.done ? 'טופל ✓' : 'ממתין',
          stageLabel(cfg, 'done') + (r.date ? ' · ' + fmtD(r.date) : ''),
        ]);
      }
    }
  }
  return rows;
}

/* ── מסך הטיפול (20.8, בקשת-בעלים "מה עם המסך טיפול") — הרשימה המלאה על-המסך ──
   עד היום הדוח-המלא (ayinAllRows) היה CSV-להורדה בלבד; אלה הפונקציות הטהורות
   של המסך החי: פריט פר-שם עם supporterId (קפיצה-לכרטיס) + סינון חופשי/סטטוס/שלב. */

/** שורת מסך-הטיפול — שם אחד מתוך תיק של תומכ/ת, עם עוגן-הקפיצה לכרטיס. */
export interface AyinBoardItem {
  supporterId: string;
  /** מזהה-השם בכרטיס — לעריכה-במקום ממסך-השמות (9.9). */
  nameId: string;
  supporter: string;
  phone: string;
  /** ספרות המספרים-הנוספים (phones[]) — לחיפוש-ספרות בלבד; התצוגה נשארת המספר-הראשי. חסר = אין. */
  morePhoneDigits?: string[];
  name: string;
  eyes: number | '';
  note: string;
  done: boolean;
  stage: AyinStage;
}

/** כל השמות בכרטיסי מעקב-הטיפול — אותה סמנטיקה כמו ayinAllRows (שם ריק מדולג). */
export function ayinBoardItems(supporters: Supporter[]): AyinBoardItem[] {
  const out: AyinBoardItem[] = [];
  for (const sp of supporters) {
    if (!sp.ayin) continue;
    const a = { ...emptyAyin(), ...sp.ayin };
    // 🐛 עד 17.12: חיפוש-הספרות הכיר רק את sp.phone ⇒ תורם שמספרו נשמר ב"טלפונים נוספים" (phones[])
    // לא נמצא במסך-השמות. חסין לרשומה פגומה (לא-מערך / איבר null).
    const more = (Array.isArray(sp.phones) ? sp.phones : [])
      .map((p) => String(p?.num ?? '').replace(/\D/g, ''))
      .filter(Boolean);
    for (const n of a.names) {
      if (!n.name.trim()) continue;
      out.push({
        supporterId: sp.id,
        nameId: n.id,
        supporter: sp.name,
        phone: sp.phone || '',
        ...(more.length ? { morePhoneDigits: more } : {}),
        name: n.name,
        eyes: n.eyes !== '' && n.eyes != null ? +n.eyes : '',
        note: n.note || '',
        done: !!n.done,
        stage: a.stage,
      });
    }
  }
  return out;
}

/** סינון מסך-הטיפול — טקסט חופשי (תומכ/ת + שם + הערה), סטטוס ושלב. טהור. */
export function filterAyinBoard(
  items: AyinBoardItem[],
  q: string,
  status: null | 'wait' | 'done',
  stage: AyinStage | null,
): AyinBoardItem[] {
  const nq = normSearch(q);
  return items.filter((it) => {
    if (status === 'wait' && it.done) return false;
    if (status === 'done' && !it.done) return false;
    if (stage && it.stage !== stage) return false;
    if (!nq) return true;
    // חיפוש-ספרות (בקשת-בעלים 9.9 "חיפוש לפי 4 ספרות"): רצף-ספרות מחפש בתוך הטלפון.
    const qd = q.replace(/\D/g, '');
    if (qd.length >= 3 && /^[\d\s-]+$/.test(q.trim())) {
      if (it.phone.replace(/\D/g, '').includes(qd)) return true;
      if (it.morePhoneDigits?.some((d) => d.includes(qd))) return true;
    }
    return normSearch([it.supporter, it.name, it.note].join(' ')).includes(nq);
  });
}

/* ── גיליון העיניים — ייצוא/ייבוא round-trip (feature supporters.ayin.sheet) ──
   ratchet: ייצוא verbatim מ-legacy-main-script.js:196-198 (exportImportFormat,
   kind==='ayin'), ייבוא מ-legacy:852-869 (processImport) והחלה מ-legacy:983-993
   (applyImport). שם הקובץ: maor-ayin-eyes.csv. */

/** כותרת הגיליון — בדיוק כמו בלגאסי (legacy:196). */
export const AYIN_SHEET_HEADER = [
  'תומכת',
  'טלפון',
  'שם למסירה',
  'כמה עיניים',
  'נמסר (כן/לא)',
  'שולם (כן/לא)',
  'תשובה/הערה',
  'עופרת בוצעה (כן/לא)',
] as const;

/**
 * שורות הייצוא — שורה לכל שם בתיק (legacy:196-198): 'נמסר'=n.done,
 * 'שולם'=paid ברמת התיק, 'תשובה'=answers[0].note או answeredNote (פסיקים→רווח),
 * 'עופרת בוצעה'='כן' כש-stage ∈ {eyes,answer,done}. eyes ריק נשאר ריק.
 */
export function ayinSheetRows(
  supporters: Supporter[],
  keep?: (supporterId: string, name: string) => boolean,
): string[][] {
  const rows: string[][] = [[...AYIN_SHEET_HEADER]];
  for (const sp of supporters) {
    if (!sp.ayin) continue;
    // לוח-מעקב 3.9: ayin חלקי (בלי answers/names) זרק TypeError בהורדת-הגיליון — מיזוג emptyAyin כמו ayinAllRows
    const a = normAyin(sp.ayin);
    const lastAns = a.answers[0];
    const leadDone = ['eyes', 'answer', 'done'].includes(a.stage) ? 'כן' : 'לא';
    for (const n of a.names) {
      // בקשת-בעלים 31.8: הורדה מסוננת — keep מגביל לשמות הגלויים בסינון הנוכחי.
      // חסר-keep ⇒ כל השמות (ביט-זהה להורדה-המלאה שבהגדרות).
      if (keep && !keep(sp.id, n.name)) continue;
      rows.push([
        sp.name,
        sp.phone || '',
        n.name,
        n.eyes === '' || n.eyes == null ? '' : String(n.eyes),
        n.done ? 'כן' : 'לא',
        a.paid ? 'כן' : 'לא',
        (lastAns ? lastAns.note : a.answeredNote || '').replace(/,/g, ' '),
        leadDone,
      ]);
    }
  }
  return rows;
}

/** עדכון אחד מהגיליון — הפניה לתומכת ולשם, וערכים שנמצאו בשורה (null = לא עודכן). */
export interface AyinSheetUpd {
  supporterId: string;
  nameId: string;
  eyes: number | null;
  done: boolean | null;
  paid: boolean | null;
  answer: string | null;
  lead: boolean | null;
}

export interface AyinSheetParse {
  upds: AyinSheetUpd[];
  /** שורות עם שם שלא הותאם לשם קיים במערכת. */
  miss: number;
  /** שגיאת עמודות חובה (שם למסירה / כמה עיניים) — כשקיימת, upds ריק. */
  error?: string;
}

/**
 * פענוח גיליון שחזר — טהור, בדיוק לפי legacy:852-869: זיהוי עמודות לפי הכלה,
 * התאמת תומכת+שם ב-normName, yes() לפי /כן|yes|✓|v|שולם/i, שורה בלי שום ערך
 * מדולגת, שם שלא נמצא נספר miss. eyes=0 תקין (ספרות בלבד).
 */
export function parseAyinSheet(rows: string[][], supporters: Supporter[]): AyinSheetParse {
  if (rows.length < 2) return { upds: [], miss: 0, error: 'הקובץ ריק או לא בפורמט CSV' };
  const clean = (x: string | undefined) => (x ?? '').replace(/\s+/g, ' ').trim();
  const header = (rows[0] ?? []).map((h) => clean(h));
  const hIdx = (keys: string[]) => header.findIndex((h) => keys.some((k) => h.includes(k)));
  const iSup = hIdx(['תומכת', 'תומך']);
  const iNm = hIdx(['שם למסירה', 'שם לעופרת', 'שם']);
  const iEyes = hIdx(['עיניים']);
  const iDone = hIdx(['נמסר']);
  const iPaid = hIdx(['שולם', 'תשלום']);
  const iAns = hIdx(['תשובה', 'הערה']);
  const iLead = hIdx(['עופרת']);
  if (iNm < 0 || iEyes < 0) {
    return { upds: [], miss: 0, error: 'חסרות עמודות "שם למסירה" ו/או "כמה עיניים"' };
  }
  const yes = (v: string) => /כן|yes|✓|v|שולם/i.test(v);
  const upds: AyinSheetUpd[] = [];
  let miss = 0;
  for (let r = 1; r < rows.length; r++) {
    const row = rows[r] ?? [];
    const supN = clean(iSup >= 0 ? row[iSup] : '');
    const nm = clean(row[iNm]);
    if (!nm) continue;
    const raw = clean(row[iEyes]);
    const eyes = /^\d+$/.test(raw) ? +raw : null;
    const doneRaw = clean(iDone >= 0 ? row[iDone] : '');
    const paidRaw = iPaid >= 0 ? clean(row[iPaid]) : '';
    const ansRaw = iAns >= 0 ? clean(row[iAns]) : '';
    const leadRaw = iLead >= 0 ? clean(row[iLead]) : '';
    const sp = supporters.find(
      (x) =>
        (!supN || normName(x.name) === normName(supN)) &&
        (x.ayin?.names ?? []).some((n) => normName(n.name) === normName(nm)),
    );
    if (!sp) {
      miss++;
      continue;
    }
    const rec = (sp.ayin?.names ?? []).find((n) => normName(n.name) === normName(nm))!;
    if (eyes == null && !doneRaw && !paidRaw && !ansRaw && !leadRaw) continue;
    upds.push({
      supporterId: sp.id,
      nameId: rec.id,
      eyes,
      done: doneRaw ? yes(doneRaw) : null,
      paid: paidRaw ? yes(paidRaw) : null,
      answer: ansRaw || null,
      lead: leadRaw ? yes(leadRaw) : null,
    });
  }
  return { upds, miss };
}

/**
 * החלת העדכונים — טהורה ואימוטבילית, בדיוק לפי legacy:983-993:
 * eyes השתנה → unshift ל-log {date,eyes,name}; done; paid ברמת התיק; answer עם
 * דה-דופ מול ההערות הקיימות + answeredNote; lead='כן' ו-stage ∉ {eyes,answer,done}
 * → stage='eyes'; תמיד lastTouch=today. מחזירה גם את ספירת רישומי ה-log.
 */
export function applyAyinSheet(
  supporters: Supporter[],
  upds: AyinSheetUpd[],
  today: string,
): { supporters: Supporter[]; logged: number } {
  let logged = 0;
  const byId = new Map<string, AyinSheetUpd[]>();
  for (const u of upds) {
    const arr = byId.get(u.supporterId) ?? [];
    arr.push(u);
    byId.set(u.supporterId, arr);
  }
  const out = supporters.map((sp) => {
    const mine = byId.get(sp.id);
    if (!mine || !sp.ayin) return sp;
    // לוח-מעקב 3.9: ayin חלקי (בלי names/log/answers) קרס בייבוא-הגיליון — מנרמלים לפני ההחלה
    let a: AyinCase = normAyin(sp.ayin);
    for (const u of mine) {
      const rec = a.names.find((n) => n.id === u.nameId);
      if (!rec) continue;
      if (u.eyes != null && +rec.eyes !== u.eyes) {
        a = { ...a, log: [{ date: today, eyes: u.eyes, name: rec.name }, ...a.log] };
        logged++;
      }
      if (u.eyes != null || u.done != null) {
        a = {
          ...a,
          names: a.names.map((n) =>
            n.id === u.nameId
              ? { ...n, ...(u.eyes != null ? { eyes: u.eyes } : {}), ...(u.done != null ? { done: u.done } : {}) }
              : n,
          ),
        };
      }
      if (u.paid != null) a = { ...a, paid: u.paid };
      if (u.answer && !a.answers.some((x) => x.note === u.answer)) {
        a = { ...a, answers: [{ date: today, note: u.answer }, ...a.answers], answeredNote: u.answer };
      }
      if (u.lead && !['eyes', 'answer', 'done'].includes(a.stage)) a = { ...a, stage: 'eyes' };
      a = { ...a, lastTouch: today };
    }
    return { ...sp, ayin: a };
  });
  return { supporters: out, logged };
}
