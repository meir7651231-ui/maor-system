/**
 * 🔀 הכתובת הישנה (13.12.2026) — באג-שטח: מנהל הלקוח החי נכנס ממועדף ישן
 * (github.io/maor-system/?org=…) וראה "0" בכל המסך, בעוד שב-orbit-il.com הכול עובד.
 * התיקון: index.html מעביר את המארח הישן — ורק אותו — ל-orbit-il.com, עם אותה שאילתה ו-hash.
 * הגנות: הדומיין-הציבורי (מוגש מאותה בנייה) ו-orbit-il.com לא מועברים (אין לולאה).
 */
import { describe, expect, it } from 'vitest';
import HTML from '../../../index.html?raw';
import WIZ from '../../components/builder/BuilderWizard.tsx?raw';

const script = HTML.slice(HTML.indexOf('🔀 הכתובת הישנה'), HTML.indexOf('</script>', HTML.indexOf('🔀 הכתובת הישנה')));

function run(href: string): string | null {
  const u = new URL(href);
  let target: string | null = null;
  const location = {
    hostname: u.hostname, pathname: u.pathname, search: u.search, hash: u.hash,
    replace: (t: string) => { target = t; },
  };
  const body = script.slice(script.indexOf('(function'));
  new Function('location', body)(location);
  return target;
}

describe('הכתובת הישנה מועברת ל-orbit-il.com', () => {
  it('מעביר את משרד הלקוח עם ?org ו-join ו-hash כפי שהם', () => {
    expect(run('https://meir7651231-ui.github.io/maor-system/?org=mavr-hchsd&join=abc#platform'))
      .toBe('https://orbit-il.com/?org=mavr-hchsd&join=abc#platform');
    expect(run('https://meir7651231-ui.github.io/maor-system/')).toBe('https://orbit-il.com/');
  });
  it('לא מעביר: orbit-il.com (אין לולאה), הדומיין-הציבורי, localhost, ופרויקט github.io אחר', () => {
    expect(run('https://orbit-il.com/?org=mavr-hchsd')).toBeNull();
    expect(run('https://meorhachessed.com/')).toBeNull();
    expect(run('http://localhost:4173/?org=demo')).toBeNull();
    expect(run('https://meir7651231-ui.github.io/qa-scanner/')).toBeNull();
  });
  it('ההעברה רצה לפני כל סקריפט אחר בעמוד', () => {
    expect(HTML.indexOf('🔀 הכתובת הישנה')).toBeLessThan(HTML.indexOf('רוצח service-worker זר'));
    expect(HTML.indexOf('🔀 הכתובת הישנה')).toBeLessThan(HTML.indexOf('type="module"'));
  });
  it('קישורי-מסירה חדשים מהאשף מצביעים ישר ל-orbit-il.com', () => {
    expect(WIZ).toContain("const DEFAULT_APP_URL = 'https://orbit-il.com/'");
  });
});
