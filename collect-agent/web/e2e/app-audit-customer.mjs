// גבי מנהל 635: «יומן פעולות» שלב ב׳ — קישור «📜 יומן פעולות» מכרטיס הלקוח (#/audit?c=…) + ייצוא CSV של המסונן.
// שרת גבי אמיתי (DEMO=1, dry-run), בלי יירוט. בעל העסק, דסקטופ + 390px:
//  · סימון ר-6 ללקוח A (customer_hold ביומן) · במסך החשבוניות הקישור בשורת A ⇒ #/audit?c=A ⇒ באנר «פעולות על לקוח #A»,
//    כל השורות שייכות ל-A (customer_hold מופיע), אף שורה של לקוח אחר/כניסה · «✕ כל הלקוחות» ⇒ חוזרים לכול.
//  · «⬇ ייצוא CSV» ⇒ קובץ gabi-audit-customer-A-YYYY-MM-DD.csv (ASCII) · BOM · כותרות · שורות = היומן המלא המסונן ללקוח A
//    (ספירה מול GET /audit?all=1) · audit_export נרשם בשרת (הייצוא תמיד מהמלא) · 390px בלי גלילה רוחבית.
//  · עובדת: GET /audit?all=1 ⇒ 403 (הייצוא נשען עליו) — לא נבדק כאן דרך המסך; חיווט הנעילה ב-tests/audit-log-customer.check.ts.
//  · 0 שגיאות קונסולה / pageerror / תשובות ≥400.
// דרישה: npm run build. הרצה: node e2e/app-audit-customer.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer, assertPortFree } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = new URL('../..', import.meta.url).pathname;
const out = process.argv[2];
const ok = (c, m) => { if (!c) throw new Error(m); };
const PORT = 8273, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: root, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN, PORT: String(PORT) }, stdio: srvStdio('server-audit-customer') });
const H = { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' };
const api = async (p) => { const r = await fetch(base + p, { headers: H }); ok(r.ok, `GET ${p}: ${r.status}`); return r.json(); };
const custOf = (a) => {
  let d; try { d = JSON.parse(a.detail ?? 'null'); } catch { return []; }
  if (!d || typeof d !== 'object') return [];
  return [d.customer, d.customer_id, ...(Array.isArray(d.customers) ? d.customers : [])].map(Number).filter(n => Number.isInteger(n) && n > 0);
};
const b = await launchChromium(chromium); const errors = [];
try {
  await waitHealthy(base, srv);
  const dash = await api('/dashboard');
  const A = dash.invoices.find(i => i.status !== 'paid' && i.customer_id)?.customer_id;
  ok(A, 'אין לקוח דמו עם חשבונית פתוחה');
  ok((await fetch(`${base}/customers/${A}/hold`, { method: 'POST', headers: H,
    body: JSON.stringify({ reason: 'minor', note: 'e2e 635' }) })).ok, 'סימון ר-6');

  for (const [name, vp] of [['desktop', { width: 1366, height: 900 }], ['mobile', { width: 390, height: 844 }]]) {
    const ctx = await b.newContext({ viewport: vp, acceptDownloads: true });
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`${name} pageerror: ${e.message}`));
    p.on('console', m => m.type() === 'error' && !/fonts\.g/.test(m.text()) && errors.push(`${name} console: ${m.text()}`));
    p.on('response', r => { if (r.status() >= 400) errors.push(`${name} ${r.status()} ${new URL(r.url()).pathname}`); });
    await p.goto(`${base}/app/#/invoices?token=${TOKEN}`);
    const link = p.locator(`[data-testid="customer-audit-link"][href="#/audit?c=${A}"]`).first();
    await link.waitFor();
    await link.scrollIntoViewIfNeeded();
    await link.click();
    await p.waitForSelector('[data-testid="audit-customer"]');
    ok((await p.getByTestId('audit-customer').innerText()).includes(`#${A}`), `${name}: הבאנר בלי מזהה הלקוח`);
    await p.waitForSelector('[data-testid="audit-row"]');
    const acts = await p.$$eval('[data-testid="audit-row"]', els => els.map(e => e.getAttribute('data-action')));
    ok(acts.includes('customer_hold'), `${name}: customer_hold חסר בסינון ${acts}`);
    ok(!acts.includes('login') && !acts.includes('audit_export'), `${name}: שורות שלא שייכות ללקוח ${acts}`);
    const last200 = await api('/audit');
    ok(acts.length === last200.filter(a => custOf(a).includes(A)).length, `${name}: ${acts.length} שורות ≠ השרת`);
    ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${name}: גלילה רוחבית`);
    if (out) await p.screenshot({ path: `${out}/audit-customer-${name}.png`, fullPage: true });

    // ייצוא CSV — מהיומן המלא, מסונן ללקוח
    const nExp = (await api('/audit?all=1')).filter(a => a.action === 'audit_export').length;
    const [dl] = await Promise.all([p.waitForEvent('download'), p.getByTestId('audit-csv').click()]);
    const fn = dl.suggestedFilename();
    ok(new RegExp(`^gabi-audit-customer-${A}-\\d{4}-\\d{2}-\\d{2}\\.csv$`).test(fn), `${name}: שם הקובץ ${fn}`);
    const raw = readFileSync(await dl.path(), 'utf8');
    ok(raw.startsWith('﻿מזהה,זמן,'), `${name}: BOM/כותרות`);
    const allRows = await api('/audit?all=1');
    ok(allRows.filter(a => a.action === 'audit_export').length >= nExp + 1, `${name}: הייצוא לא נרשם (audit_export)`);
    const lines = raw.replace(/^﻿/, '').split('\r\n').filter(Boolean).slice(1);
    const ids = lines.map(l => Number(l.split(',')[0]));
    const expect = allRows.filter(a => custOf(a).includes(A)).map(a => a.id);
    ok(ids.length === expect.length && expect.every(id => ids.includes(id)), `${name}: CSV ${ids.length} שורות ≠ המלא ${expect.length}`);
    ok(await p.getByTestId('audit-scope').innerText().then(t => t.includes('היומן המלא')), `${name}: אחרי הייצוא לא עבר למלא`);

    await p.getByTestId('audit-customer-clear').click();
    await p.waitForFunction(() => !document.querySelector('[data-testid="audit-customer"]'));
    const acts2 = await p.$$eval('[data-testid="audit-row"]', els => els.map(e => e.getAttribute('data-action')));
    ok(acts2.length > acts.length && acts2.includes('audit_export'), `${name}: «כל הלקוחות» לא החזיר הכול`);
    await ctx.close();
  }
  ok(errors.length === 0, 'שגיאות בדפדפן:\n' + errors.join('\n'));
  console.log('  ✓ יומן פעולות ללקוח: קישור מהכרטיס ⇒ סינון מדויק ⇒ CSV מהמלא (audit_export) ⇒ ניקוי; דסקטופ + 390px');
} finally {
  await b.close(); srv.kill();
}
