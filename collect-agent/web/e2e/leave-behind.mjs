// הדף המודפס לביקור בעסק (sales/print/leave-behind.html, ערוץ C1): נפתח בלי רשת, 0 בקשות חיצוניות, 0 שגיאות,
// ונכנס לעמוד A5 אחד. הרצה: node e2e/leave-behind.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { launchChromium } from './lib.mjs';
const page = new URL('../../sales/print/leave-behind.html', import.meta.url).href;
const out = process.argv[2];
const ok = (c, m) => { if (!c) throw new Error(m); };
const b = await launchChromium(chromium);
try {
  const p = await b.newPage({ viewport: { width: 560, height: 800 } });
  const errors = [], external = [];
  p.on('console', m => m.type() === 'error' && errors.push(m.text()));
  p.on('requestfailed', r => errors.push('נכשל: ' + r.url()));
  p.on('request', r => { if (!r.url().startsWith('file:')) external.push(r.url()); });
  await p.goto(page);
  await p.getByTestId('price').waitFor();
  ok(external.length === 0, 'בקשות חיצוניות: ' + external.join(' '));
  ok(errors.length === 0, 'שגיאות: ' + errors.join(' | '));
  ok(await p.evaluate(() => [...document.images].every(i => i.complete && i.naturalWidth > 0)), 'הלוגו לא נטען');
  const pdf = await p.pdf({ format: 'A5', printBackground: true, preferCSSPageSize: true });
  const pages = (pdf.toString('latin1').match(/\/Type\s*\/Page[^s]/g) || []).length;
  ok(pages === 1, `הדף גולש ל-${pages} עמודי A5`);
  if (out) await p.screenshot({ path: `${out}/sales-leave-behind.png`, fullPage: true });
  console.log('✓ דף להשאיר בביקור: עמוד A5 אחד · 0 בקשות חיצוניות · 0 שגיאות');
} finally { await b.close(); }
