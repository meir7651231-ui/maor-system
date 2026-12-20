// גבי עיצוב 9.12: תגי הכרטיס (⛔/⚠/🌐/✏️/👤/❓) גם ב-/ui בכרטיסי «הודעות מלקוחות». עד היום הופיעו רק ב-/app/ —
// בעל עסק שעובד ב-/ui ראה טיוטה עברית ללקוח שכתב באנגלית, או «תיקון פרט» שנראה כמו מחלוקת, בלי שום סימן.
// מול שרת DEMO=1 אמיתי, בלי יירוט (לקח 713): הודעות נכנסות שהמנוע מתייג ⇒ הצ׳יפ + שורת «מה לעשות» באותו כרטיס,
// ואותם תגים בדיוק כמו ב-/conversation/drafts (ובאותו סדר כמו /app — טבלה אחת NT.badges); הודעה בלי תג ⇒ בלי צ׳יפ.
// 390px בהיר+כהה: בלי גלישה/חיתוך, יעדים ≥44px, ניגודיות AA, אפס שגיאות. הרצה: node e2e/ui-card-tags.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
import { scan } from './contrast-lib.mjs';
import { measure390 } from './mobile390-lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8421, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-ui-card-tags') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => {
  const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } });
  ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`);
  return r.json();
};
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const say = (c, text) => post('/conversation/inbound', { channel: 'sms', sender: c.phone, text });
await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  const cs = (await api('/customers')).filter(c => c.phone && !c.opted_out && !c.disputed && !c.paused_reason && /^0[57]/.test(c.phone));
  ok(cs.length >= 3, 'אין שלושה לקוחות פעילים עם נייד בדמו');
  const [A, B, C] = cs;
  const rA = await say(A, 'How can I pay this invoice?');                         // 🌐
  const rB = await say(B, 'הכתובת שלי אצלכם לא נכונה, תתקנו');                  // ✏️
  const rC = await say(C, 'היי, איך אפשר לשלם?');                                 // בקרה — בלי תג
  ok(rA.tags.includes('en_free_text'), 'A בלי 🌐: ' + JSON.stringify(rA.tags));
  ok(rB.tags.includes('detail_correction'), 'B בלי ✏️: ' + JSON.stringify(rB.tags));
  ok(!rC.tags.length, 'C (בקרה) עם תגים: ' + JSON.stringify(rC.tags));
  const drafts = await api('/conversation/drafts');
  const want = Object.fromEntries(drafts.map(d => [String(d.id), d.tags]));
  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    await p.locator('#cmList li[data-did]').first().waitFor();
    const shown = await p.$$eval('#cmList > li[data-did]', ls => ls.map(li => ({ id: li.dataset.did,
      tags: [...li.querySelectorAll('.hd .tag')].map(t => t.dataset.tag), why: [...li.querySelectorAll('.tagwhy li')].map(t => t.dataset.tagwhy),
      text: li.innerText })));
    ok(shown.length === drafts.length, `${scheme}: ${shown.length} כרטיסים ב-/ui מול ${drafts.length} בשרת`);
    for (const s of shown) {
      const known = (want[s.id] || []).filter(t => ['owner_hold_money', 'hard_pause_money', 'en_free_text', 'detail_correction', 'doc_contact', 'stop_after_pay_q', 'customer_side_issue'].includes(t));
      ok(JSON.stringify([...s.tags].sort()) === JSON.stringify([...known].sort()), `${scheme}: כרטיס ${s.id} — תגים ${s.tags} מול השרת ${known}`);
      ok(JSON.stringify(s.why) === JSON.stringify(s.tags), `${scheme}: כרטיס ${s.id} — שורות ההסבר לא תואמות לצ׳יפים`);
    }
    const a = shown.find(s => s.id === String(rA.draft_id)), bb = shown.find(s => s.id === String(rB.draft_id)), c = shown.find(s => s.id === String(rC.draft_id));
    ok(a?.text.includes('🌐 כתב/ה באנגלית') && /תרגמו או ערכו/.test(a.text), `${scheme}: A בלי 🌐 + הסבר`);
    ok(bb?.text.includes('✏️ תיקון פרט') && /לא מחלוקת/.test(bb.text), `${scheme}: B בלי ✏️ + הסבר`);
    ok(c && !c.tags.length, `${scheme}: C (בקרה) עם צ׳יפ`);
    const m = await p.evaluate(measure390);
    ok(m.pageScroll <= 0 && !m.overflow.length, `${scheme}: גלישה ${JSON.stringify(m.overflow.slice(0, 3))}`);
    ok(!m.clipped.length, `${scheme}: חיתוך ${JSON.stringify(m.clipped.slice(0, 3))}`);
    ok(!m.small.length, `${scheme}: יעדים <44px ${JSON.stringify(m.small.slice(0, 5))}`);
    const { fails } = await scan(p);
    ok(!fails.length, `${scheme}: ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
    if (out) await p.locator(`#cmList li[data-did="${rA.draft_id}"]`).screenshot({ path: `${out}/design-ui-card-tags-390-${scheme}.png` });
    if (out) await p.locator(`#cmList li[data-did="${rB.draft_id}"]`).screenshot({ path: `${out}/design-ui-card-tags-detail-390-${scheme}.png` });
    await ctx.close();
  }
  // מנהל 872 (שארית 871 ב): 🔧 תקלה אצל הלקוח — התג לא עבר לכרטיס, והכרטיס נראה «לא זיהיתי» רגיל. בדמו רק שלושה
  // לקוחות פעילים ⇒ ההודעה נשלחת מלקוח הבקרה, אחרי שהבקרה נבדקה בשתי הערכות.
  const rD = await say(C, 'הטלפון שלי לא עובד');
  ok(rD.intent === 'unknown' && rD.tags.includes('customer_side_issue'), 'D בלי 🔧: ' + JSON.stringify(rD));
  const dD = (await api('/conversation/drafts')).find(d => d.id === rD.draft_id);
  ok(JSON.stringify(dD?.tags) === '["customer_side_issue"]', '/conversation/drafts בלי 🔧: ' + JSON.stringify(dD?.tags));
  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
    await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
    const li = p.locator(`#cmList li[data-did="${rD.draft_id}"]`);
    await li.waitFor();
    ok(JSON.stringify(await li.locator('.hd .tag').evaluateAll(ts => ts.map(t => t.dataset.tag))) === '["customer_side_issue"]', `${scheme}: D — צ׳יפים`);
    const text = await li.innerText();
    ok(text.includes('🔧 תקלה אצל הלקוח') && /לא מחלוקת על החוב/.test(text) && /התזכורות ממשיכות/.test(text), `${scheme}: D בלי 🔧 + הסבר: ${text}`);
    const m = await p.evaluate(measure390);
    ok(m.pageScroll <= 0 && !m.overflow.length && !m.clipped.length && !m.small.length, `${scheme}: D — גלישה / חיתוך / יעד קטן ${JSON.stringify(m)}`.slice(0, 400));
    const { fails } = await scan(p);
    ok(!fails.length, `${scheme}: D — ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
    if (out) await li.screenshot({ path: `${out}/mgr872-ui-customer-side-390-${scheme}.png` });
    await ctx.close();
  }
  // מנהל 923 (שארית 918 ב + 920 א): ⚠️ «הסכומים לא מסתכמים» ו-🔢 «כמה תשלומים נשארו» — האותות הופיעו רק בשורת
  // הסיכום. A (יוסי) ו-C (גל) הם בעלי חוב פתוח בדמו; B (מיכל) כבר שילמה ⇒ אין לה חשבונית פתוחה ואין אות.
  const rE = await say(A, 'שילמתי 400, חסר עוד 1700');
  ok(rE.tags.includes('remainder_mismatch'), 'E בלי ⚠️: ' + JSON.stringify(rE));
  const rF = await say(C, 'שילמתי, יש עוד 2 תשלומים');
  ok(rF.tags.includes('installments_left_claim'), 'F בלי 🔢: ' + JSON.stringify(rF));
  const want923 = [[rE, 'remainder_mismatch', '⚠️ הסכומים לא מסתכמים', /בדקו בבנק/], [rF, 'installments_left_claim', '🔢 כתב/ה כמה תשלומים נשארו', /בדקו מה סוכם/]];
  const checkCards = async (want, what) => {
    const drafts = await api('/conversation/drafts');
    for (const [r, tag] of want) ok(drafts.find(d => d.id === r.draft_id)?.tags.includes(tag), `/conversation/drafts בלי ${tag}`);
    for (const scheme of ['light', 'dark']) {
      const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
      await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
      const p = await ctx.newPage();
      p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
      p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
      await p.goto(`${base}/ui`, { waitUntil: 'networkidle' });
      for (const [r, tag, label, todo] of want) {
        const li = p.locator(`#cmList li[data-did="${r.draft_id}"]`);
        await li.waitFor();
        ok((await li.locator('.hd .tag').evaluateAll(ts => ts.map(t => t.dataset.tag))).includes(tag), `${scheme}: ${tag} — אין צ׳יפ`);
        const text = await li.innerText();
        ok(text.includes(label) && todo.test(text), `${scheme}: ${tag} בלי צ׳יפ + הסבר: ${text}`);
        if (out) await li.screenshot({ path: `${out}/mgr923-ui-${tag}-390-${scheme}.png` });
      }
      const m = await p.evaluate(measure390);
      ok(m.pageScroll <= 0 && !m.overflow.length && !m.clipped.length && !m.small.length, `${scheme}: ${what} — גלישה / חיתוך / יעד קטן ${JSON.stringify(m)}`.slice(0, 400));
      const { fails } = await scan(p);
      ok(!fails.length, `${scheme}: ${what} — ניגודיות < AA: ` + JSON.stringify(fails.slice(0, 3)));
      await ctx.close();
    }
  };
  await checkCards(want923, 'E/F');
  // מנהל 934 (שארית 926 א): ❔ «לא ברור: שולם או נשאר» — «שילמתי היום היתרה 300» (926: המנוע לא מנחש); עד כה רק בסיכום.
  // אחרי E/F: בדמו רק שלושה לקוחות, והודעה שנייה מאותו לקוח מחליפה את הטיוטה הקודמת שלו (E של A).
  const rG = await say(A, 'שילמתי היום היתרה 300');
  ok(rG.tags.includes('balance_ambiguous'), 'G בלי ❔: ' + JSON.stringify(rG));
  await checkCards([[rG, 'balance_ambiguous', '❔ לא ברור: שולם או נשאר', /בדקו בבנק/]], 'G');
  ok(!errors.length, 'שגיאות: ' + errors.join(' | '));
  console.log('✓ ui-card-tags: 🌐/✏️/🔧/⚠️/🔢/❔ ב-/ui — צ׳יפ + «מה לעשות» תואמים לשרת, בקרה בלי צ׳יפ, 390 בהיר+כהה, AA, ≥44px, אפס שגיאות');
} finally { await b.close(); srv.kill(); }
