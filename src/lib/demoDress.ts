/**
 * 👔 הלבשת-ניסוח לדמו-המולבש (3.12.2026, ‎?org=demo-tt‎ — תלמוד-תורה).
 * חלק מהניסוחים במערכת קבועים בקוד ואינם מונחים (termOf): «קורסים פעילים», «מנוי חודשי»,
 * «מפגשים», «סמסטר»… כדי שהדמו ידבר בשפת תלמוד-תורה **בלי לגעת במסכים של לקוח אמיתי**,
 * שכבה זו מחליפה טקסט-תצוגה בלבד (צמתי-טקסט + placeholder/title) לפי מילון קצר.
 * מותקנת רק מ-App תחת tuitionDemoOn(config) — אצל כל ארגון אחר הקוד הזה לא רץ כלל.
 * לא נוגעת בנתונים, בשדות-קלט או ב-store.
 */

/** סדר חשוב: ביטויים ארוכים לפני קצרים. */
export const SCHOOL_DRESS: readonly (readonly [string, string])[] = [
  ['כיתות פעילים וניקובים', 'כיתות ושכר לימוד'],
  ['אין מפגשי כיתות היום', 'אין לימודים היום'],
  ['המפגשים של היום', 'הכיתות שלומדות היום'],
  ['מפגשים היום', 'כיתות לומדות היום'],
  ['סיכומי רישום, נוכחות, תרומות ומשפחות', 'סיכומי רישום, נוכחות, תשלומים ומשפחות'],
  ['לדוחות תשלומים ותרומות', 'לדוחות תשלומים'],
  ['No-Show וזכאות לשיעור השלמה', 'חיסורים לפי תלמיד'],
  ['מלמד, קהל או קטגוריה', 'מלמד או סניף'],
  ['היעדרויות, מדד אמינות, מסמכים', 'היעדרויות, מסמכים'],
  ['הנחות, קהל, גילאים', 'הנחות, גילאים'],
  ['עמוד תרומות', 'עמוד תשלומים'],
  ['קורסים פעילים', 'כיתות פעילות'],
  ['כיתות פעילים', 'כיתות פעילות'],
  ['כיתות משויכים', 'כיתות משויכות'],
  ['כל המורות/ים', 'כל המלמדים'],
  ['כל הסמסטרים', 'כל השנים'],
  ['כל הקטגוריות', 'כל הסניפים'],
  ['מנוי חצי-שנתי', 'תשלום חצי-שנתי'],
  ['מנוי חודשי', 'שכר לימוד חודשי'],
  ['מנוי שנתי', 'תשלום שנתי'],
  ['תזכורת יום לפני מפגש', 'תזכורת יום לפני'],
  ['מפגש כיתה', 'יום לימודים'],
  ['ימי מפגש', 'ימי לימוד'],
  ['סיום סמסטר', 'סיום שנת לימודים'],
  ['סיום-סמסטר', 'סיום שנת לימודים'],
  ['לסיים את הסמסטר', 'לסיים את שנת הלימודים'],
  ['תסיים את הסמסטר', 'תסיים את שנת הלימודים'],
  ['הסמסטר הסתיים', 'שנת הלימודים הסתיימה'],
  ['שכפול לסמסטר-חדש', 'שכפול לשנת לימודים חדשה'],
  ['שוכפל לסמסטר-חדש', 'שוכפל לשנת לימודים חדשה'],
  ['סמסטר ב׳, קיץ בלבד', 'תשפ״ז, מחזור קיץ'],
  ['הסמסטר', 'שנת הלימודים'],
  ['סמסטרים', 'שנות לימוד'],
  ['קורס חדש', 'כיתה חדשה'],
  ['ובחרו קורס', 'ובחרו כיתה'],
  ['מלמד או מורה', 'מלמד'],
  ['כיתה כיתה', 'כיתה'],
  ['קהל יעד', 'זרם'],
  ['או מורה', 'או מלמד'],
  ['קורסים', 'כיתות'],
  ['👩‍🏫', '👨‍🏫'],
];

/** מילים קצרות — מוחלפות רק כמילה שלמה (לא «קורסת», לא «סמסטריאלי»). */
const WHOLE: readonly (readonly [RegExp, string])[] = [
  [/סמסטר(?![א-ת])/g, 'שנת לימודים'],
  [/קורס(?![א-ת])/g, 'כיתה'],
];

/** החלפה טהורה — נבדקת ביחידה. */
export function dressText(s: string, dict: readonly (readonly [string, string])[] = SCHOOL_DRESS): string {
  let out = s;
  for (const [a, b] of dict) if (out.includes(a)) out = out.split(a).join(b);
  if (dict === SCHOOL_DRESS) for (const [re, b] of WHOLE) out = out.replace(re, b);
  return out;
}

const SKIP = new Set(['SCRIPT', 'STYLE', 'TEXTAREA', 'INPUT', 'SELECT', 'PRE', 'CODE']);

/** מתקין את ההלבשה על המסמך; מחזיר פונקציית-ניקוי. */
export function installDemoDress(dict: readonly (readonly [string, string])[] = SCHOOL_DRESS): () => void {
  if (typeof document === 'undefined' || typeof MutationObserver === 'undefined') return () => {};
  const fixText = (n: Node) => {
    const p = n.parentElement;
    if (!p || SKIP.has(p.tagName) || p.isContentEditable) return;
    const v = n.nodeValue || '';
    const d = dressText(v, dict);
    if (d !== v) n.nodeValue = d;
  };
  const fixAttrs = (el: Element) => {
    for (const a of ['placeholder', 'title', 'aria-label']) {
      const v = el.getAttribute(a);
      if (!v) continue;
      const d = dressText(v, dict);
      if (d !== v) el.setAttribute(a, d);
    }
  };
  const walk = (root: Node) => {
    if (root.nodeType === Node.TEXT_NODE) return fixText(root);
    if (root.nodeType !== Node.ELEMENT_NODE) return;
    const el = root as Element;
    fixAttrs(el);
    // option בתוך select — הטקסט שלו כן מולבש (ה-SKIP חל על ה-select עצמו כהורה-ישיר בלבד)
    const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = tw.nextNode(); n; n = tw.nextNode()) {
      if (n.nodeType === Node.TEXT_NODE) fixText(n);
      else fixAttrs(n as Element);
    }
  };
  walk(document.body);
  const mo = new MutationObserver((muts) => {
    for (const m of muts) {
      if (m.type === 'characterData') fixText(m.target);
      else if (m.type === 'attributes') fixAttrs(m.target as Element);
      else m.addedNodes.forEach(walk);
    }
  });
  mo.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['placeholder', 'title', 'aria-label'] });
  return () => mo.disconnect();
}
