// מנהל 690 («הבא» 1 של 688–689 — QA): כרטיס ✏️ «בקשת תיקון פרט אישי» (`detail_correction`, מבקר 443 · YYYYYYY +
// ZZZZZZZ) עם התראת המרשם לצידו. עד היום כוסה רק ב-pytest. כאן, מול DEMO=1, בלי יירוט:
//  1) A כותב/ת «הכתובת שלי אצלכם לא נכונה» ⇒ השרת: תג detail_correction, בלי השהיה ובלי מחלוקת (הגבייה ממשיכה),
//     בקשת תיקון אחת פתוחה במרשם (30 יום) + התראת dsr לבעל העסק.
//  2) B (בקרה) כותב/ת «הכתובת שלי לא נכונה, אני לא חייבת כלום» ⇒ מחלוקת + השהיה, והבקשה נרשמת בכל זאת.
//  3) /app/ 390px «הודעות»: הכרטיס של A — ✏️ «זו לא מחלוקת על החוב» + הפעולה «§14, עד 30 יום»; הכרטיס של B —
//     מחלוקת, **בלי** «זו לא מחלוקת».
//  4) לוח הבקרה: התראת המרשם של A (עם שורת «לקוח/ה» — הגוף לא נוקב בשם) ⇒ הקישור שלה מוביל למרשם; שורת «תיקון מידע» של A עם «נותרו N ימים» — אותו
//     מועד שהכרטיס מבטיח; A לא ברשימת המושהים, B כן.
//  5) בעל העסק סוגר את הבקשה של A עם תיעוד ⇒ יורדת מהפתוחות בשרת; של B נשארת.
// דרישה: npm run build. הרצה: node e2e/app-detail-correction.mjs [תיקיית-צילומים]
import { createRequire } from 'node:module';
import { randomBytes } from 'node:crypto';
import { assertPortFree, srvStdio, srvLogLevel, waitHealthy, launchChromium, spawnServer } from './lib.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2];
const PORT = 8417, base = `http://127.0.0.1:${PORT}`;
const TOKEN = randomBytes(32).toString('base64url');
const ROOT = new URL('../..', import.meta.url).pathname;
await assertPortFree(PORT);
const srv = spawnServer('python3', ['-m', 'uvicorn', 'app.main:_lazy_app', '--factory', '--port', String(PORT), '--log-level', srvLogLevel()],
  { cwd: ROOT, env: { ...process.env, DEMO: '1', OWNER_API_TOKEN: TOKEN }, stdio: srvStdio('server-app-detail-correction') });
const ok = (c, m) => { if (!c) throw new Error(m); };
const H = { Authorization: `Bearer ${TOKEN}` };
const api = async (p, o = {}) => {
  const r = await fetch(base + p, { ...o, headers: { ...H, ...(o.headers || {}) } });
  ok(r.ok, `${p}: ${r.status} ${await r.clone().text()}`);
  return r.json();
};
const post = (p, body) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
const say = (c, text) => post('/conversation/inbound', { channel: 'sms', sender: c.phone, text });
const NOT_DISPUTE = 'זו לא מחלוקת על החוב', FIX = 'הכתובת שלי אצלכם לא נכונה', BOTH = 'הכתובת שלי לא נכונה, אני לא חייבת כלום';
await waitHealthy(base, srv);
const errors = [];
const b = await launchChromium(chromium);
try {
  // ── 1+2: השרת
  const [A, B] = (await api('/customers')).filter(c => c.phone && !c.opted_out && !c.disputed && !c.paused_reason && /^0[57]/.test(c.phone));
  ok(A && B, 'אין שני לקוחות פעילים עם נייד בדמו');
  ok((await api('/dsr')).length === 0, 'המרשם של הדמו לא ריק בהתחלה');
  const rA = await say(A, FIX);
  ok(rA.tags.includes('detail_correction') && rA.intent !== 'dispute' && rA.stop === 'none', 'A: ' + JSON.stringify(rA));
  ok(rA.owner_summary.startsWith('✏️') && rA.owner_summary.includes(NOT_DISPUTE), 'A: סיכום הכרטיס: ' + rA.owner_summary);
  ok(rA.owner_actions.some(a => a.includes('§14') && a.includes('30 יום')), 'A: הפעולה לא מזכירה §14 / 30 יום: ' + rA.owner_actions);
  const rB = await say(B, BOTH);
  ok(rB.intent === 'dispute' && rB.stop === 'pause' && !rB.owner_summary.includes(NOT_DISPUTE), 'B (בקרה): ' + JSON.stringify(rB));
  const cs = await api('/customers'), A1 = cs.find(c => c.id === A.id), B1 = cs.find(c => c.id === B.id);
  ok(!A1.disputed && !A1.paused_reason, 'בקשת תיקון עצרה את הגבייה של A: ' + JSON.stringify(A1));
  ok(B1.disputed || /^dispute/.test(B1.paused_reason || ''), 'B לא במחלוקת: ' + JSON.stringify(B1));
  const reg = await api('/dsr');
  const dA = reg.filter(d => d.customer_id === A.id), dB = reg.filter(d => d.customer_id === B.id);
  ok(dA.length === 1 && dA[0].kind === 'correction' && dA[0].status === 'open' && dA[0].days_left === 30, 'מרשם — A: ' + JSON.stringify(dA));
  ok(dB.length === 1 && dB[0].kind === 'correction' && dB[0].status === 'open', 'מרשם — B (מחלוקת לצד בקשה): ' + JSON.stringify(dB));
  const notes = (await api('/owner/inbox')).filter(m => m.intent === 'dsr');
  ok(notes.filter(m => m.customer_id === A.id).length === 1 && notes.filter(m => m.customer_id === B.id).length === 1, 'התראות המרשם: ' + JSON.stringify(notes));
  ok(notes.every(m => m.body.includes('בקשת תיקון מידע') && m.body.includes('30 יום')), 'נוסח התראת המרשם: ' + notes[0].body);

  // ── 3: /app/ ב-390px — «הודעות»
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.addInitScript(t => { try { sessionStorage.setItem('gabi_owner_token', t); } catch { /* */ } }, TOKEN);
  const p = await ctx.newPage();
  p.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  p.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  const noScroll = async where => ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `גלילה רוחבית ב-390px (${where})`);
  await p.goto(`${base}/app/#/inbox`);
  const cardA = p.getByTestId(`draft-${rA.draft_id}`), cardB = p.getByTestId(`draft-${rB.draft_id}`);
  await cardA.waitFor();
  const tA = await cardA.textContent(), tB = await cardB.textContent();
  ok(tA.includes('✏️') && tA.includes(A.name) && tA.includes(FIX) && tA.includes(NOT_DISPUTE), 'כרטיס ✏️ של A במסך: ' + tA);
  const actA = await cardA.getByTestId('draft-actions').textContent();
  ok(actA.includes('§14') && actA.includes('30 יום'), 'הפעולה בכרטיס של A: ' + actA);
  ok(await cardA.getAttribute('data-intent') !== 'dispute', 'הכרטיס של A מסומן כמחלוקת');
  ok(await cardB.getAttribute('data-intent') === 'dispute' && !tB.includes(NOT_DISPUTE), 'בקרה — כרטיס המחלוקת של B אומר «זו לא מחלוקת»: ' + tB);
  // מנהל 697: צ׳יפ ✏️ בראש הכרטיס (cardTags.DETAIL_TAG) — עד עכשיו הכרטיס זוהה רק לפי הטקסט שבסיכום
  const chipA = cardA.getByTestId('draft-tag-detail_correction');
  ok(await chipA.count() === 1 && (await chipA.textContent()).startsWith('✏️'), 'אין צ׳יפ ✏️ «תיקון פרט» בכרטיס של A');
  ok((await chipA.getAttribute('title')).includes('לא מחלוקת'), 'הסבר הצ׳יפ ✏️: ' + await chipA.getAttribute('title'));
  ok(await cardB.getByTestId('draft-tag-detail_correction').count() === 0, 'בקרה — צ׳יפ ✏️ על כרטיס המחלוקת של B');
  await noScroll('הודעות');
  if (out) { await cardA.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-detail-correction-inbox-390.png`, fullPage: true }); }

  // ── 4: לוח הבקרה — התראת המרשם לצד הכרטיס, והמרשם עצמו
  await p.goto(`${base}/app/#/dashboard`);
  const nA = p.locator('[data-testid="notice"][data-intent="dsr"]').filter({ hasText: A.name });
  await nA.waitFor();
  ok(await nA.count() === 1, `התראת המרשם של A בלוח: ${await nA.count()}`);
  ok((await nA.textContent()).includes('בקשת תיקון מידע'), 'נוסח התראת המרשם בלוח: ' + await nA.textContent());
  // מנהל 690: הגוף זהה לשתי הבקשות ⇒ רק שורת «לקוח/ה» אומרת של מי כל התראה (ומחברת אותה לכרטיס ✏️)
  const dsrN = p.locator('[data-testid="notice"][data-intent="dsr"]');
  ok(await dsrN.count() === 2, `התראות המרשם בלוח: ${await dsrN.count()}`);
  ok((await nA.getByTestId('notice-customer').textContent()).includes(A.name), 'התראת המרשם של A בלי שורת «לקוח/ה»');
  ok(await dsrN.filter({ hasText: B.name }).getByTestId('notice-customer').count() === 1, 'התראת המרשם של B בלי שורת «לקוח/ה»');
  ok(await p.locator(`#paused-${A.id}`).count() === 0, 'A ברשימת המושהים — בקשת תיקון לא אמורה לעצור גבייה');
  ok(await p.locator(`#paused-${B.id}`).count() === 1, 'בקרה — B (מחלוקת) לא ברשימת המושהים');
  await noScroll('לוח הבקרה');
  await nA.getByTestId('notice-dsr-link').click();
  await p.getByTestId('dsr-register').waitFor();
  const rows = p.getByTestId('dsr-row');
  await rows.first().waitFor();
  const rowA = rows.filter({ hasText: A.name }), rowB = rows.filter({ hasText: B.name });
  ok(await rowA.count() === 1 && await rowB.count() === 1 && await rows.count() === 2, `שורות המרשם: ${await rows.count()}`);
  const rt = await rowA.textContent(), st = await rowA.getByTestId('dsr-state').textContent();
  ok(rt.includes('תיקון מידע'), 'סוג הבקשה בשורה של A: ' + rt);
  ok(/נותרו (29|30) ימים/.test(st ?? ''), 'המועד בשורה של A (הכרטיס מבטיח 30 יום): ' + st);
  await noScroll('המרשם');
  if (out) { await rowA.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${out}/app-detail-correction-register-390.png`, fullPage: true }); }

  // ── 5: סגירה עם תיעוד ⇒ יורדת מהפתוחות; של B נשארת
  ok(await rowA.getByTestId('dsr-close').isDisabled(), '«טופל» פתוח בלי תיעוד');
  await rowA.getByTestId('dsr-note').fill('הכתובת עודכנה ברשומות ונשלח אישור ללקוח');
  await rowA.getByTestId('dsr-close').click();
  await p.getByTestId('toast').filter({ hasText: 'נסגרה ותועדה' }).waitFor();
  await p.waitForFunction(() => document.querySelectorAll('[data-testid="dsr-open"] [data-testid="dsr-row"]').length === 1);
  const after = await api('/dsr');
  ok(after.find(d => d.id === dA[0].id).status !== 'open', 'הבקשה של A נשארה פתוחה בשרת');
  ok(after.find(d => d.id === dB[0].id).status === 'open', 'הבקשה של B נסגרה יחד עם של A');
  const A2 = (await api('/customers')).find(c => c.id === A.id);
  ok(!A2.disputed && !A2.paused_reason, 'סגירת הבקשה שינתה את מצב הגבייה של A: ' + JSON.stringify(A2));
  ok(errors.length === 0, 'שגיאות:\n' + errors.join('\n'));
  console.log('✓ /app/ בקשת תיקון פרט אישי: כרטיס ✏️ «זו לא מחלוקת» + «§14, עד 30 יום» · התראת המרשם לצידו ⇒ קישור ⇒ שורת «תיקון מידע» עם המועד · הגבייה לא נעצרת (בקרה: מחלוקת לצד בקשה ⇒ מושהה + נרשמת) · סגירה עם תיעוד · 390px · 0 שגיאות');
} finally { await b.close(); srv.kill(); }
