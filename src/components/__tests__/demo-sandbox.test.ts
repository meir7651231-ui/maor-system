/**
 * ratchet — דמו ציבורי (?org=demo): ארגז-חול ללא הרשמה (1.8.2026).
 *
 * דרישת הבעלים: לינק דמו ציבורי שפרוספקט משחק בו לבד. המנגנון:
 *  1. public/c/demo/config.json — **בלי firebase** ⇒ אין שער-ענן/מסך-התחברות
 *     (loadOrgConfig מושך אותו כש-?org=demo; config.slug נשאר 'demo').
 *  2. App זורע אוטומטית את demo.json פעם בכל סשן (sessionStorage) כשהמערכת ריקה.
 *  3. DemoRibbon מבהיר "מצב הדגמה" + CTA לפתיחת אתר אמיתי + התחל-מחדש.
 */
import { describe, expect, it } from 'vitest';
import { normalizeConfig } from '../../lib/config';
import demoCfg from '../../../public/c/demo/config.json';
import appSrc from '../../App.tsx?raw';
import ribbonSrc from '../DemoRibbon.tsx?raw';
import dayGateSrc from '../wheel/DayGate.tsx?raw';

describe('🧪 ratchet — דמו ציבורי (?org=demo)', () => {
  it('קונפיג הדמו: slug=demo ו**בלי firebase** ⇒ אין שער-ענן/התחברות', () => {
    expect(demoCfg.slug).toBe('demo');
    expect('firebase' in demoCfg).toBe(false); // הקריטי — cloud off ⇒ אין LoginScreen
    const norm = normalizeConfig(demoCfg);
    expect(norm).not.toBeNull();
    expect(norm!.slug).toBe('demo');
  });

  it('App זורע אוטומטית את demo.json למצב-דמו ריק, פעם בכל סשן', () => {
    // מגודר על slug=demo, מדלג כשכבר יש נתונים, וקורא ל-restoreDb מ-demo.json
    expect(appSrc).toContain("!isDemoSlug(config.slug)");
    expect(appSrc).toMatch(/famCount > 0/);
    expect(appSrc).toContain("sessionStorage.getItem(seededKey)");
    expect(appSrc).toContain("fetch(`${import.meta.env.BASE_URL}${variant ? `c/${config.slug}/demo.json` : 'demo.json'}`");
    // הדמו מרוענן-תאריכים לפני restoreDb (freshenDemoDb — הכרעת בעלים "תאריכים קרובים")
    expect(appSrc).toContain('restoreDb(variant ? seed : freshenDemoDb(seed, isoToday()))');
  });

  it('הסרט מוצג רק במצב-דמו', () => {
    expect(appSrc).toContain("isDemoSlug(config.slug) && <DemoRibbon />");
  });

  it('בדמו אין הורדת-גיבוי אוטומטית (גיבוי-סוף-יום חסום למבקר)', () => {
    expect(appSrc).toContain("if (isDemoSlug(useApp.getState().config.slug)) return; // בדמו אין הורדת-גיבוי אוטומטית למבקר");
  });

  it('בדמו אין שער פתיחת-יום — המודאל בלע את ההקשה על «פתחו אתר משלכם» (22.10.2026)', () => {
    // הבאג: בכניסה ראשונה לדמו נפתח «בוקר טוב! פתיחת יום עבודה»; הכפתור בסרט נראה לחיץ מעל המודאל
    // אבל הרקע של המודאל תפס את ההקשה ⇒ המבקר לא הגיע למסך ההרשמה.
    expect(dayGateSrc).toContain("if (isDemoSlug(config.slug)) return null;");
  });

  it('הסרט: CTA לשורש (מסך ההרשמה) + התחל-דמו-מחדש', () => {
    expect(ribbonSrc).toContain('פתחו אתר משלכם');
    expect(ribbonSrc).toContain('href={import.meta.env.BASE_URL}'); // ה-CTA חוזר לשורש (הכרעת-בעלים 22.10)
    expect(ribbonSrc).toContain('התחל דמו מחדש');
    expect(ribbonSrc).toContain('demo.json'); // איפוס = משיכה מחדש
  });
});
