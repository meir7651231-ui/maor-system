// גבי עיצוב 9.12: עמודי ההסרה /u/ דו-לשוניים. לקוח שכתב באנגלית מקבל «To opt out: <קישור>» (מנהל 698) — והעמוד
// היה בעברית בלבד. כאן מול שרת DEMO=1 אמיתי, בלי יירוט: עמוד ההסרה (עברית ⇒ קטע אנגלי ⇒ כפתור אחד דו-לשוני) ⇒
// לחיצה ⇒ «הוסרתם» + «You've been unsubscribed» (והלקוח באמת מוסר בשרת) ⇒ קישור לא תקף עם אנגלית.
// לכל עמוד, 390 בהיר+כהה: בלי גלישה/חיתוך, יעדים ≥44px, ניגודיות AA, axe WCAG 2.1 AA בלי serious/critical
// (כולל lang על הקטע האנגלי), אפס שגיאות. 12.12: הנוסח המחייב של משפט (team/legal-decision-en-templates-2026-12-12.md §4) +
// «Privacy notice (Hebrew)» שמוביל באמת לקטע הפרטיות העברי. הרצה: node e2e/u-bilingual.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const AXE = readFileSync(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf8');
const out = process.argv[2];
const PORT = 8433, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-u-bilingual') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  const sent = (await (await fetch(`${base}/outbox`, { headers: H })).json()).messages;
  const toks = [...new Set(sent.flatMap(m => [...(m.body + JSON.stringify(m.headers ?? {})).matchAll(/\/u\/([A-Za-z0-9_-]{16,64})/g)].map(x => x[1])))];
  ok(toks.length >= 2, 'אין שני קישורי /u/ ביומן הדמו');
  const optedOut = async () => (await (await fetch(`${base}/customers`, { headers: H })).json()).filter(c => c.opted_out).length;
  const check = async (p, where) => {
    const m = await p.evaluate(measure390);
    ok(m.pageScroll <= 0 && !m.overflow.length, `${where}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
    ok(!m.clipped.length, `${where}: חיתוך ${JSON.stringify(m.clipped)}`);
    ok(!m.small.length, `${where}: יעדים <44px ${JSON.stringify(m.small)}`);
    const { fails } = await scan(p);
    ok(!fails.length, `${where}: ניגודיות < AA ${JSON.stringify(fails.slice(0, 3))}`);
    const en = p.locator('section.en');
    ok(await en.count() === 1 && await en.getAttribute('lang') === 'en' && await en.getAttribute('dir') === 'ltr', `${where}: אין קטע אנגלי עם lang/dir`);
    ok(await en.evaluate(e => getComputedStyle(e).direction) === 'ltr', `${where}: הקטע האנגלי לא שמאל-לימין`);
    // משפט 12.12 G1: אזהרת «הקישור אישי» גם באנגלית (אחרי העברית), N1: כותרת לשונית דו-לשונית
    const foot = p.locator('main > p.f[lang="en"]');
    ok(await foot.count() === 1 && (await foot.innerText()).includes('This link is personal — do not forward it.'), `${where}: אזהרת הקישור האישי בלי אנגלית (G1)`);
    ok(await p.title() === 'הפסקת תזכורות · Stop reminders', `${where}: כותרת הלשונית (N1)`);
    await p.addScriptTag({ content: AXE });
    const res = await p.evaluate(async () => await window.axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] } }));
    const bad = res.violations.filter(v => ['serious', 'critical'].includes(v.impact));
    ok(!bad.length, `${where}: axe ${bad.map(v => v.id).join(',')}`);
  };
  for (const [i, scheme] of ['light', 'dark'].entries()) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme, bypassCSP: true });   // axe בלבד
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error' && !/404/.test(m.text())) errors.push(`console: ${m.text()}`); });
    const before = await optedOut();
    await p.goto(`${base}/u/${toks[i]}`);
    const btn = p.locator('form button');
    ok((await btn.innerText()).includes('כן, הסירו אותי') && (await btn.innerText()).includes('Yes, unsubscribe me'), `${scheme}: הכפתור לא דו-לשוני`);
    ok(/^.+ — Stop reminders$/.test(await p.locator('section.en h2').innerText()), `${scheme}: כותרת אנגלית (§4.1)`);
    const priv = p.locator('section.en a[href="#privacy"]');
    ok(await priv.innerText() === 'Privacy notice (Hebrew)', `${scheme}: אין הפניה לפרטיות (§4.6)`);
    ok(await optedOut() === before, `${scheme}: GET הסיר`);
    await check(p, `${scheme} /u`);
    if (out) await p.screenshot({ path: `${out}/design-u-bilingual-390-${scheme}.png`, fullPage: true });
    await priv.click();
    await p.waitForFunction(() => location.hash === '#privacy', null, { timeout: 3000 });
    const inView = () => p.evaluate(() => { const r = document.getElementById('privacy').getBoundingClientRect(); return r.top >= -1 && r.top < innerHeight; });
    for (let t = 0; t < 20 && !(await inView()); t++) await p.waitForTimeout(100);   // גלילה חלקה, אם יש
    ok(await inView(), `${scheme}: הקישור לא הוביל לקטע הפרטיות`);
    await p.goto(`${base}/u/${toks[i]}`);        // נקי מ-axe לפני הלחיצה
    await btn.click();
    await p.waitForURL(/\/done$/);
    ok((await p.locator('section.en h2').innerText()) === "You've been unsubscribed", `${scheme}: «הוסרתם» בלי אנגלית`);
    ok(await optedOut() === before + 1, `${scheme}: הלחיצה לא הסירה בשרת`);
    await check(p, `${scheme} /u/done`);
    if (out) await p.screenshot({ path: `${out}/design-u-bilingual-done-390-${scheme}.png`, fullPage: true });
    await p.goto(`${base}/u/${'x'.repeat(24)}`);
    ok((await p.locator('section.en h2').innerText()) === 'This link is not valid', `${scheme}: קישור לא תקף בלי אנגלית`);
    await check(p, `${scheme} /u לא תקף`);
    if (out && scheme === 'light') await p.screenshot({ path: `${out}/design-u-bilingual-invalid-390-${scheme}.png`, fullPage: true });
    await ctx.close();
  }
  ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
  console.log('✓ u-bilingual: /u/ · הוסרתם · קישור לא תקף — עברית + קטע אנגלי (lang/dir), כפתור דו-לשוני, הסרה אמיתית בשרת; 390 בהיר+כהה, AA, axe, ≥44px, אפס שגיאות');
} finally { await b.close(); srv.kill(); }
