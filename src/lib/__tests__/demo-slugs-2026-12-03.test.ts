/**
 * 🔒 ratchet — דמו-מולבש (3.12.2026). באג שנתפס בביקורת: isDemoSlug הורחב לקידומת ‎demo-‎,
 * ואז לקוח אמיתי ששמו demo-studio (slugify של "Demo Studio") או מזהה demo-school שהוקלד באשף
 * נכנסו לנעילת-הדמו, איבדו הרחבות והגדרות, והדריסה נזרקה בטעינה. התיקון: רשימה סגורה.
 */
import { describe, expect, it } from 'vitest';
import { DEMO_SLUGS, isDemoSlug, integrationOn, tuitionDemoOn } from '../config';
import { DEFAULT_CONFIG } from '../../types/config';
import coursesSrc from '../../components/courses/CoursesView.tsx?raw';
import familiesSrc from '../../components/families/FamiliesView.tsx?raw';
import { dressText } from '../demoDress';
import appSrc from '../../App.tsx?raw';
import tuitionSrc from '../../components/courses/TuitionCenter.tsx?raw';

describe('🔒 isDemoSlug — רשימה סגורה, לא קידומת', () => {
  it('רק demo ו-demo-tt הם דמו', () => {
    expect([...DEMO_SLUGS]).toEqual(['demo', 'demo-tt']);
    expect(isDemoSlug('demo')).toBe(true);
    expect(isDemoSlug('demo-tt')).toBe(true);
  });
  it('לקוח אמיתי עם קידומת demo- / שם דומה — אינו דמו', () => {
    for (const s of ['demo-school', 'demo-studio', 'demos', 'demox', 'my-demo', 'default', 'maor-hachesed', '', null, undefined])
      expect(isDemoSlug(s)).toBe(false);
  });
  it('הרחבות: כבויות בדמו-המולבש, נשארות ללקוח demo-studio', () => {
    const on = { ...DEFAULT_CONFIG, integrations: { whatsapp: { enabled: true } } };
    expect(integrationOn({ ...on, slug: 'demo-tt' }, 'whatsapp')).toBe(false);
    expect(integrationOn({ ...on, slug: 'demo-studio' }, 'whatsapp')).toBe(true);
  });
});

describe('🏦 מסך-ההדמיה «שכר לימוד» — רק ב-demo-tt, בלי תופעות-לוואי', () => {
  it('tuitionDemoOn = התאמה מדויקת ל-demo-tt', () => {
    expect(tuitionDemoOn({ slug: 'demo-tt' })).toBe(true);
    for (const s of ['demo', 'default', 'maor-hachesed', 'demo-tt2', 'demo-studio']) expect(tuitionDemoOn({ slug: s })).toBe(false);
  });
  it('הגנת-מקור: הכפתור וחיפוש-הת״ז מגודרים רק ב-tuitionDemoOn', () => {
    expect(coursesSrc).toContain('const tuitionOn = tuitionDemoOn(cfg) && !myTeacherId;');
    expect(coursesSrc).toMatch(/\{tuitionOn && <Btn onClick=\{\(\) => setTuitionOpen\(true\)\}>/);
    expect(coursesSrc).toMatch(/\{tuitionOpen && <TuitionCenter/);
    expect(familiesSrc).toContain('const idSearch = tuitionDemoOn(config);');
  });
  it('הגנת-מקור: המסך לא כותב ל-store, לא לרשת, לא לאחסון ולא מוריד קובץ', () => {
    for (const bad of ['fetch(', 'localStorage', 'sessionStorage', 'new Blob', 'clipboard', 'download', 'addPayment', 'addDonation', 'setDb', 'restoreDb'])
      expect(tuitionSrc).not.toContain(bad);
  });
});

import { slugify } from '../../components/platform/lib';

import dressSrc from '../demoDress.ts?raw';
import { HIDE_FIELDS } from '../demoDress';

describe('👔 הלבשת-ניסוח — רק בדמו-המולבש', () => {
  it('dressText מחליף ניסוחי-חוגים בניסוחי תלמוד-תורה; ארוך לפני קצר', () => {
    expect(dressText('28 קורסים פעילים')).toBe('28 כיתות פעילות');
    expect(dressText('מנוי חודשי')).toBe('שכר לימוד חודשי');
    expect(dressText('כיתות פעילים וניקובים')).toBe('כיתות ושכר לימוד');
    expect(dressText('כל הסמסטרים')).toBe('כל השנים');
    expect(dressText('משפחת כהן')).toBe('משפחת כהן');
  });
  it('עברית תקינה: התאמת-מין, מילה-שלמה בלבד, אידמפוטנטי (ממצאי-ביקורת 3.12)', () => {
    expect(dressText('לסיים את הסמסטר?')).toBe('לסיים את שנת הלימודים?');
    expect(dressText('🎓 הסמסטר הסתיים — ')).toBe('🎓 שנת הלימודים הסתיימה — ');
    expect(dressText('קורס חדש')).toBe('כיתה חדשה');
    expect(dressText('שני סמסטרים')).toBe('שני שנות לימוד');
    expect(dressText('המערכת קורסת')).toBe('המערכת קורסת');
    expect(dressText('מלמד או מורה')).toBe('מלמד');
    expect(dressText('🎨 ערכת נושא')).toBe('🎨 ערכת נושא');
    for (const t of ['קורסים פעילים', 'סיום סמסטר', 'כרטיס קורס', 'מנוי שנתי']) expect(dressText(dressText(t))).toBe(dressText(t));
  });
  it('ביקורת-דפדפן 3.12: אין אנגלית/חוגים בחיסורים ובטופס; שדות לא-שייכים ברשימת-ההסתרה; CSS תחום ל-data-dress', () => {
    expect(dressText('No-Show — לא הגיע/ה ללא הודעה')).toBe('לא הגיע, ללא הודעה');
    expect(dressText('No-Show וזכאות לשיעור השלמה')).toBe('חיסורים לפי תלמיד');
    expect(dressText('מרכז-גבייה — כל החייבים חוצה-חוגים')).toBe('מרכז-גבייה — כל החייבים מכל הכיתות');
    expect(dressText('הודעת-וואטסאפ מרוכזת לכל תלמידי החוג')).toBe('הודעת-וואטסאפ מרוכזת לכל תלמידי הכיתה');
    expect(dressText('🎨 חוגים')).toBe('📖 כיתות');
    for (const f of ['קופת צדקה', 'ילדים נשואים', 'תעריף השכרה לשעה (₪)', 'קהל']) expect(HIDE_FIELDS.has(f)).toBe(true);
    expect(dressSrc).toContain("document.documentElement.setAttribute('data-dress', 'school');");
    expect(dressSrc.match(/html\[data-dress="school"\]/g)?.length).toBeGreaterThanOrEqual(3);
    // אף כלל-CSS של ההלבשה אינו גלובלי
    expect(dressSrc).not.toMatch(/`\s*\.crs-detail-grid/);
  });
  it('הגנת-מקור: האשף חסום בדמו-המולבש, והניווט-לרשימה מגודר לדמו בלבד', () => {
    expect(appSrc).toContain('const canBuilder = canBuilderBase && !tuitionDemoOn(config);');
    expect(appSrc).toContain('if (tuitionDemoOn(config) && v === view) {');
  });
  it('מזהי-הדמו שמורים: slugify לא מחלק אותם ללקוח', () => {
    expect(slugify('Demo TT', [])).not.toBe('demo-tt');
    expect(slugify('demo', [])).not.toBe('demo');
    expect(slugify('מאור', [])).toBe(slugify('מאור', ['x']));
  });
  it('הגנת-מקור: App מתקין את ההלבשה רק תחת tuitionDemoOn', () => {
    expect(appSrc).toContain('const dressOn = tuitionDemoOn(config);');
    expect(appSrc).toContain('useEffect(() => (dressOn ? installDemoDress() : undefined), [dressOn]);');
    expect(appSrc.match(/installDemoDress\(/g)?.length).toBe(1);
  });
});
