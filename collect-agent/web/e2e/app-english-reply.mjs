// מנהל 698 («הבא» 3 של 697 — QA): לקוח שכותב באנגלית — כרטיס 🌐 מקצה לקצה, מול DEMO=1, בלי יירוט.
//  1) A כותב/ת «How can I pay this invoice?» ⇒ השרת: תג en_free_text, שום דבר לא יוצא לבד, הטיוטה ממתינה.
//     B (בקרה) שואל/ת אותו דבר בעברית ⇒ בלי התג. C כותב/ת «STOP» ⇒ מוסר/ת **מיד** (השפה לא מעכבת הסרה).
//  2) /app/ 390px «הודעות»: צ׳יפ 🌐 «כתב/ה באנגלית» על הכרטיס של A (ועל אישור ההסרה של C), לא על B; שורת
//     «לתרגם/לערוך» ב«מה לעשות».
//  3) בעל העסק מתרגם לאיום («…or we will sue you») ⇒ «לא נשלח» (המסנן האנגלי), הכרטיס נשאר בתור.
//  4) בעל העסק מתרגם רק את הגוף ומשאיר את שורת ההסרה העברית שבתיבה ⇒ נשלח; ההודעה שיצאה: שם העסק בראש,
//     הגוף באנגלית, «To opt out: <קישור>» — בלי «להפסקה» (משפט 8.12 §5 תנאי 3: דרך להסרה שהלקוח מבין).
// דרישה: npm run build. הרצה: node e2e/app-english-reply.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8418, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-english-reply') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => {
  const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } });
  ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`);
  return r.json();
};
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const say = (c, text) => post('/conversation/inbound', { channel: 'sms', sender: c.phone, text });
const EN_Q = 'How can I pay this invoice?', HE_Q = 'איך אפשר לשלם את החשבונית?';
const THREAT = 'Please pay now or we will sue you', EN_A = 'You can pay with the link we sent you. Thank you!';
const TAG = 'en_free_text';
await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  // ── 1: השרת
  const [A, B, C] = (await api('/customers')).filter(c => c.phone && !c.opted_out && !c.disputed && !c.paused_reason && /^0[57]/.test(c.phone));
  ok(A && B && C, 'אין שלושה לקוחות פעילים עם נייד בדמו');
  const biz = (await api('/settings')).business_name;
  ok(biz, 'אין שם עסק בהגדרות הדמו');
  const rA = await say(A, EN_Q);
  ok(rA.tags.includes(TAG) && !rA.auto_sent && !rA.auto_reply && rA.draft_id, 'A: ' + JSON.stringify(rA));
  ok(rA.owner_actions.some(a => a.includes('אנגלית')), 'A: אין הנחיית «לתרגם/לערוך»: ' + rA.owner_actions);
  const rB = await say(B, HE_Q);
  ok(!rB.tags.includes(TAG) && rB.draft_id && rB.intent === rA.intent, 'B (בקרה, עברית): ' + JSON.stringify(rB));
  const rC = await say(C, 'STOP');
  ok(rC.intent === 'opt_out' && rC.stop === 'permanent' && rC.tags.includes(TAG), 'C: ' + JSON.stringify(rC));
  const C1 = (await api('/customers')).find(c => c.id === C.id);
  ok(C1.opted_out, '«STOP» באנגלית לא הסיר את C מיד: ' + JSON.stringify(C1));
  const listed = (await api('/conversation/drafts')).find(d => d.id === rA.draft_id);
  ok(listed && listed.tags.includes(TAG), 'הכרטיס של A בתור בלי התג: ' + JSON.stringify(listed));
  const m = /\n(להפסקה: \S+)$/.exec(listed.body);
  ok(m, 'הטיוטה העברית של A בלי שורת «להפסקה: <קישור>» בסוף: ' + listed.body);
  const heFooter = m[1];

  // ── 2: /app/ ב-390px — «הודעות»
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage();
  const expected = new Set();   // 409 צפוי אחד: הנוסח שנחסם במסנן (שלב 3)
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', msg => { if (msg.type() === 'error' && !/status of 409/.test(msg.text())) errors.push(`console: ${msg.text()}`); });
  p.on('response', r => { if (r.status() >= 400 && !expected.delete(`${r.status()} ${new URL(r.url()).pathname}`)) errors.push(`${r.status()} ${r.url()}`); });
  const noScroll = async where => ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `גלילה רוחבית ב-390px (${where})`);
  await p.goto(`${base}/app/#/inbox`);
  const cardA = p.getByTestId(`draft-${rA.draft_id}`), cardB = p.getByTestId(`draft-${rB.draft_id}`), cardC = p.getByTestId(`draft-${rC.draft_id}`);
  await cardA.waitFor();
  const chipA = cardA.getByTestId(`draft-tag-${TAG}`);
  ok(await chipA.count() === 1 && (await chipA.textContent()).startsWith('🌐'), 'אין צ׳יפ 🌐 בכרטיס של A');
  ok(/תרגמו|ערכו/.test(await chipA.getAttribute('title') ?? ''), 'הסבר הצ׳יפ 🌐: ' + await chipA.getAttribute('title'));
  ok((await cardA.textContent()).includes(EN_Q), 'הודעת הלקוח באנגלית לא מוצגת בכרטיס של A');
  ok((await cardA.getByTestId('draft-actions').textContent()).includes('אנגלית'), '«מה לעשות» בכרטיס של A בלי הנחיית האנגלית');
  ok(await cardB.getByTestId(`draft-tag-${TAG}`).count() === 0, 'בקרה — צ׳יפ 🌐 על הכרטיס העברי של B');
  ok(await cardC.getByTestId(`draft-tag-${TAG}`).count() === 1, 'אין צ׳יפ 🌐 על אישור ההסרה של C («STOP»)');
  await noScroll('הודעות');
  if (out) { await cardA.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-english-reply-inbox-390.png`, fullPage: true }); }

  // ── 3: תרגום לאיום ⇒ נחסם, הכרטיס נשאר
  const ta = cardA.locator('textarea'), send = cardA.getByRole('button', { name: /אשר ושלח/ });
  ok((await ta.inputValue()).endsWith(heFooter), 'התיבה לא מציגה את שורת ההסרה העברית בסוף: ' + await ta.inputValue());
  await ta.fill(`${THREAT}\n${heFooter}`);
  expected.add(`409 /conversation/drafts/${rA.draft_id}/approve`);
  await send.click();
  const alert = cardA.getByRole('alert');
  await alert.waitFor();
  ok(/^לא נשלח/.test((await alert.textContent()).trim()), 'הודעת החסימה: ' + await alert.textContent());
  ok((await api('/conversation/drafts')).some(d => d.id === rA.draft_id), 'איום באנגלית: הטיוטה ירדה מהתור');
  ok((await api('/conversation/drafts?status=sent_dry_run')).every(d => d.id !== rA.draft_id), 'איום באנגלית יצא ללקוח');
  if (out) { await cardA.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-english-reply-blocked-390.png`, fullPage: true }); }

  // ── 4: תרגום נקי, שורת ההסרה העברית נשארה בתיבה ⇒ נשלח עם שורה אנגלית
  await ta.fill(`${EN_A}\n${heFooter}`);
  await send.click();
  await p.getByTestId('toast').first().waitFor();
  await cardA.waitFor({ state: 'detached' });
  const sent = (await api('/conversation/drafts?status=sent_dry_run')).find(d => d.id === rA.draft_id);
  ok(sent, 'התרגום הנקי לא נשלח');
  ok(sent.body.startsWith(`${biz}: ${EN_A}`), 'ההודעה שיצאה לא נפתחת בשם העסק + הגוף האנגלי: ' + sent.body);
  ok(/\nTo opt out: http\S+\/u\/\S+$/.test(sent.body), 'אין שורת הסרה אנגלית עם קישור בסוף: ' + sent.body);
  ok(!sent.body.includes('להפסקה') && !sent.body.includes('הסר'), 'שורת הסרה עברית יצאה ללקוח שכתב אנגלית: ' + sent.body);
  ok((sent.body.match(/\/u\//g) || []).length === 1, 'יותר מקישור הסרה אחד: ' + sent.body);
  ok(await cardB.count() === 1, 'בקרה — הכרטיס של B נעלם');
  ok(expected.size === 0, 'ה-409 הצפוי (נוסח חסום) לא הגיע: ' + [...expected] + ' · ' + errors.join(' / '));
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ /app/ לקוח שכותב באנגלית: 🌐 על הכרטיס (ועל אישור «STOP», שמסיר מיד) · בקרה עברית בלי צ׳יפ · איום באנגלית ⇒ «לא נשלח», נשאר בתור · תרגום נקי ⇒ שם העסק + גוף אנגלי + «To opt out: <קישור>», בלי «להפסקה» · 390px · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
