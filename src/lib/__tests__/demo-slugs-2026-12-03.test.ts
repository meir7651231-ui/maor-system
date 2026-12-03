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
