/**
 * ratchet — «רישום שטח» (29.12.2026): דף עצמאי ב-`public/shetach/`, עם אחסון ו-service worker משלו.
 * 1. שינוי בקבצים בלי עדכון V ב-sw.js ⇒ טאבלט שכבר פתח את הדף נשאר על הגרסה הישנה לנצח.
 * 2. הדף מנותק מאורביט: בלי אינדוקס, בלי בקשות החוצה, בלי מגע במפתחות ובמטמון של אורביט.
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import app from '../../../public/shetach/app.js?raw';
import html from '../../../public/shetach/index.html?raw';
import manifest from '../../../public/shetach/manifest.webmanifest?raw';
import sw from '../../../public/shetach/sw.js?raw';

// vitest מרוקן ייבוא של CSS, גם עם ‎?raw‎ — לכן קוראים מהדיסק
const css = readFileSync('public/shetach/style.css', 'utf8');

function fnv(text: string): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 0x01000193);
  return (h >>> 0).toString(16).padStart(8, '0');
}

describe('🧾 ratchet — רישום שטח', () => {
  it('הגרסה ב-sw.js תואמת לתוכן הקבצים', () => {
    expect(/var V = '([^']+)'/.exec(sw)?.[1]).toBe('shetach-' + fnv(html + app + css + manifest));
  });

  it('לא מאונדקס, ומדיניות התוכן חוסמת כל בקשה מהדף החוצה', () => {
    expect(html).toContain('noindex');
    expect(html).toContain("default-src 'none'");
    expect(html).toContain("connect-src 'none'");
    expect(app + html + css).not.toMatch(/fetch\(|XMLHttpRequest|sendBeacon|WebSocket|firebase/);
  });

  it('לא נוגע בנתונים, במטמון או בהיקף של אורביט', () => {
    expect(app).not.toMatch(/maor|localStorage|deleteDatabase/);
    expect(app).toContain("indexedDB.open('fieldlog', 1)");
    expect(sw).toContain("k.indexOf('shetach-') === 0 && k !== V");
    expect(sw).toContain('self.registration.scope');
  });
});
