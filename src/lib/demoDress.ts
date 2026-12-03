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
  ['No-Show וזכאות לשיעור השלמה', 'חיסורים לפי תלמיד'],
  ['No-Show — לא הגיע/ה ללא הודעה', 'לא הגיע, ללא הודעה'],
  ['ללא הודעה (No-Show)', 'ללא הודעה'],
  ['ביטול מאוחר / No-Show', 'חיסור ללא הודעה מראש'],
  ['No-Show', 'חיסור ללא הודעה'],
  ['לדוגמה: שחמט', 'לדוגמה: כיתה א׳1'],
  ['ישתקף אוטומטית', 'תשתקף אוטומטית'],
  [", בלוח השנה ובגלגל \"מצא כיתה\"", ' ובלוח השנה'],
  ['כרטיסייה (ניקובים)', 'תשלום חד-פעמי'],
  ['כל החייבים חוצה-חוגים', 'כל החייבים מכל הכיתות'],
  ['דשבורד-חוגים', 'דשבורד כיתות'],
  ['והחוגים-המבוקשים', 'והכיתות המבוקשות'],
  ['על שם החוג', 'על שם הכיתה'],
  ['תלמידי החוג', 'תלמידי הכיתה'],
  ['מפגש-מפגש', 'יום-יום'],
  ['וכל הרישומים שלו', 'וכל הרישומים שלה'],
  ['ניהול רישום: קניית כרטיסייה, מסלול, הקפאה, הסרה', 'ניהול רישום: מסלול תשלום, הסרה'],
  ['לכרטיס החוג', 'לכרטיס הכיתה'],
  ['לדוחות תשלומים ותשלומים', 'לדוחות תשלומים'],
  ['ציור, מוזיקה…', 'גמרא, חומש…'],
  ['רשימת המלמד (CSV)', 'רשימת המלמדים (CSV)'],
  ['מלמד חדש/ה', 'מלמד חדש'],
  ['לא ניתן/ת למחיקה', 'לא ניתן למחיקה'],
  ['→ כל משפחות', '→ כל המשפחות'],
  ['→ כל כיתות', '→ כל הכיתות'],
  ['נרשמ/ה', 'נרשם'],
  ['ילד/ה או הורה', 'ילד או הורה'],
  ['תלמיד חדש/ה', 'תלמיד חדש'],
  ['(מנויים חודשיים בלבד)', '(שכר לימוד חודשי)'],
  ['מפגשי כיתות', 'כיתות לומדות'],
  ['לניקוב ←', 'לנוכחות ←'],
  ['הסתר מקבלי צדקה', 'הסתרת פרטים רגישים'],
  ['לא להזיז את הפסנתר', 'לנעול בסוף היום'],
  ['כללי · מלמד:', 'מלמד:'],
  ['הכיתה עודכן —', 'הכיתה עודכנה —'],
  ['הכיתה נוסף', 'הכיתה נוספה'],
  ['הכיתה נמחק', 'הכיתה נמחקה'],
  ['הכיתה מלא', 'הכיתה מלאה'],
  ['קיבולת (משתתפים)', 'קיבולת (תלמידים)'],
  ['מטבח מאובזר', 'מטבחון'],
  ['פסנתר', 'לוח חכם'],
  ['מראות', 'ספרייה'],
  ['הנתונים שוחזרו מהגיבוי ✓', 'נתוני ההדגמה נטענו ✓'],
  ['משתקף ביומן החדרים', 'משתקף בכרטיס הכיתה'],
  ['כיתות פעילים וניקובים', 'כיתות ושכר לימוד'],
  ['אין מפגשי כיתות היום', 'שנת הלימודים תשפ״ז'],
  ['אין כיתות לומדות היום', 'שנת הלימודים תשפ״ז'],
  ['המפגשים של היום', 'הכיתות שלומדות היום'],
  ['מפגשים היום', 'כיתות לומדות היום'],
  ['סיכומי רישום, נוכחות, תרומות ומשפחות', 'סיכומי רישום, נוכחות, תשלומים ומשפחות'],
  ['לדוחות תשלומים ותרומות', 'לדוחות תשלומים'],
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
  [/חוגים(?![א-ת])/g, 'כיתות'],
  [/חוג(?![א-ת])/g, 'כיתה'],
  [/🎨(?! ערכת נושא)/g, '📖'],
];

/** החלפה טהורה — נבדקת ביחידה. */
export function dressText(s: string, dict: readonly (readonly [string, string])[] = SCHOOL_DRESS): string {
  let out = s;
  for (const [a, b] of dict) if (out.includes(a)) out = out.split(a).join(b);
  if (dict === SCHOOL_DRESS) for (const [re, b] of WHOLE) out = out.replace(re, b);
  return out;
}

/** שדות-טופס (לפי תווית) שאינם שייכים לתלמוד-תורה — מוסתרים בדמו-המולבש. */
export const HIDE_FIELDS: ReadonlySet<string> = new Set([
  'קופת צדקה', 'ילדים נשואים', 'ספח מלא', 'משך משבצת ביומן', 'תעריף השכרה לשעה (₪)', 'תעריף לשעה (ש"ח)',
  'קטגוריה (לגלגל)', 'קטגוריה — אחר *', 'מסלול תקופה', 'מסלול תקופה — אחר *', 'קהל', 'מכיתה', 'עד כיתה', 'ימי מפגש', 'ימי לימוד',
]);
/** עמודות-טבלה (לפי כותרת) שמוסתרות. שלוש הראשונות — רק בטבלת-התלמידים של כרטיס-הכיתה (יש בה גם «מסלול»). */
const HIDE_COLS_CLASS: ReadonlySet<string> = new Set(['מצב משפחתי', 'קבוצה', 'יתרה']);
const HIDE_COLS_ANY: ReadonlySet<string> = new Set(['תעריף לשעה']);
/** אלמנט-עלה שמוסתר בעצמו / ששורת-ההורה שלו מוסתרת, לפי טקסט מדויק. */
const HIDE_SELF: ReadonlySet<string> = new Set(['פתחו אתר משלכם →', 'ספח מלא ✓', 'חסר ספח מלא', 'כרטיסייה (ניקובים)', 'תשלום חד-פעמי']);
const HIDE_PARENT: ReadonlySet<string> = new Set(['קופת צדקה']);
const LEAF_TAGS = new Set(['LABEL', 'TH', 'OPTION', 'A', 'SPAN', 'BUTTON']);

/** CSS תחום ל-html[data-dress="school"] — אצל כל ארגון אחר התכונה לא קיימת והכללים לא חלים. */
const DRESS_CSS =
  [1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => `html[data-dress="school"] table.dz-c${n} tr>:nth-child(${n}){display:none}`).join('') +
  `@media (max-width:640px){
html[data-dress="school"] .crs-detail-grid section.card>div:first-child{flex-wrap:wrap;gap:8px}
html[data-dress="school"] .crs-detail-grid section.card>div:first-child>div{flex-wrap:wrap}
}`;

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
  const hide = (el: HTMLElement) => { el.style.display = 'none'; };
  const fixLeaf = (el: Element) => {
    if (!LEAF_TAGS.has(el.tagName) || el.childElementCount > 0) return;
    const t = (el.textContent || '').trim();
    if (!t || t.length > 40) return;
    const h = el as HTMLElement;
    if (el.tagName === 'LABEL' && HIDE_FIELDS.has(t)) {
      const f = el.closest('.field');
      if (f) hide(f as HTMLElement);
    } else if (el.tagName === 'TH') {
      const row = el.parentElement;
      const table = el.closest('table');
      if (!row || !table) return;
      const heads = Array.from(row.children).map((c) => (c.textContent || '').trim());
      const classTbl = heads.includes('מסלול') && heads.includes('קבוצה');
      if (HIDE_COLS_ANY.has(t) || (classTbl && HIDE_COLS_CLASS.has(t))) table.classList.add('dz-c' + (Array.from(row.children).indexOf(el) + 1));
    } else if (el.tagName === 'OPTION') {
      if (HIDE_SELF.has(t)) { (el as HTMLOptionElement).hidden = true; (el as HTMLOptionElement).disabled = true; }
    } else if (HIDE_SELF.has(t)) hide(h);
    else if (HIDE_PARENT.has(t) && el.tagName === 'SPAN' && el.parentElement) hide(el.parentElement);
  };
  const walk = (root: Node) => {
    if (root.nodeType === Node.TEXT_NODE) {
      fixText(root);
      if (root.parentElement) fixLeaf(root.parentElement);
      return;
    }
    if (root.nodeType !== Node.ELEMENT_NODE) return;
    const el = root as Element;
    fixAttrs(el);
    fixLeaf(el);
    // option בתוך select — הטקסט שלו כן מולבש (ה-SKIP חל על ה-select עצמו כהורה-ישיר בלבד)
    const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = tw.nextNode(); n; n = tw.nextNode()) {
      if (n.nodeType === Node.TEXT_NODE) fixText(n);
      else { fixAttrs(n as Element); fixLeaf(n as Element); }
    }
  };
  document.documentElement.setAttribute('data-dress', 'school');
  const css = document.createElement('style');
  css.id = 'demo-dress-css';
  css.textContent = DRESS_CSS;
  document.head.appendChild(css);
  walk(document.body);
  const mo = new MutationObserver((muts) => {
    for (const m of muts) {
      if (m.type === 'characterData') fixText(m.target);
      else if (m.type === 'attributes') fixAttrs(m.target as Element);
      else m.addedNodes.forEach(walk);
    }
  });
  mo.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['placeholder', 'title', 'aria-label'] });
  return () => {
    mo.disconnect();
    css.remove();
    document.documentElement.removeAttribute('data-dress');
  };
}
