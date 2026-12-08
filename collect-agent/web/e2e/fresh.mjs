// גבי בדיקות (8.12, מבקר 261 — ראש צוות אישר שלבים 1+2): e2e מקומי לא מדווח «✓» על web/dist ישן.
//
// רקע: ב-429 דווח «e2e ✓» על app-staff-settings, אבל השרת הגיש dist ישן; ה-e2e נשבר באמת רק אחרי build טרי.
// ב-CI אין פער (npm run build על checkout נקי לפני כל e2e) — הפער בהרצה מקומית אחרי fetch/מיזוג/עריכה ב-web/src.
//
// שלב 1 · assertFreshDist(): לפני שכל שרת שמגיש את הממשק עולה (spawnServer ב-lib.mjs), אותו מבחן כמו
//   `WEB_BUILD=check scripts/web_build.sh` (dist/index.html חסר, או קובץ מקור חדש ממנו) — מיושם כאן ב-fs בלבד,
//   כי ב-e2e/ אסור תהליך-בן חוסם (מנהל 693) ואסור spawn מחוץ ל-spawnServer (tests/e2e-procs.check.ts).
//   השקילות לסקריפט ננעלת ב-tests/test_qa_e2e_fresh_dist.py. ישן ⇒ נכשל מיד עם הקובץ שחדש מה-dist.
//   לא בונים כאן: build בתוך e2e מסתיר שהקוד השתנה ומאט כל הרצה. E2E_ALLOW_STALE=1 ⇒ אזהרה במקום כישלון.
// שלב 2 · מזהה build: `npm run build` כותב dist/build-id.txt = hash של קובצי המקור (אותם נתיבים ש-web_build.sh
//   סורק). כל e2e מדפיס פעם אחת `🧱 e2e dist=<id> src=<id>` — את השורה הזו מצטטים בכל דיווח «e2e ✓».
//   dist≠src ⇒ ישן גם אם חותמות הזמן מטעות (למשל מקור שהוחזר לגרסה אחרת עם mtime ישן).
//
//   node e2e/fresh.mjs write [web]   — אחרי vite build (ב-package.json)
//   node e2e/fresh.mjs check [web]   — בדיקה ידנית; יציאה 0 עדכני / 1 ישן
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
export const WEB_DIR = resolve(HERE, '..');
// אותה רשימה כמו SRC_PATHS ב-scripts/web_build.sh (ננעל ב-tests/test_qa_e2e_fresh_dist.py)
export const SRC_PATHS = ['src', 'public', 'index.html', 'package.json', 'package-lock.json', 'vite.config.ts', 'tsconfig.json'];
const ID_FILE = join('dist', 'build-id.txt');

function files(web, p) {
  const full = join(web, p);
  if (!existsSync(full)) return [];
  if (!statSync(full).isDirectory()) return [full];
  return readdirSync(full, { withFileTypes: true }).flatMap(e => files(web, join(p, e.name)));
}

/** hash יציב של קובצי המקור: נתיב יחסי (עם /) + תוכן, בסדר ממוין. 12 תווים. */
export function srcBuildId(web = WEB_DIR) {
  const h = createHash('sha256');
  for (const f of SRC_PATHS.flatMap(p => files(web, p)).sort()) {
    h.update(relative(web, f).split(sep).join('/')); h.update('\0'); h.update(readFileSync(f)); h.update('\0');
  }
  return h.digest('hex').slice(0, 12);
}

export function distBuildId(web = WEB_DIR) {
  const f = join(web, ID_FILE);
  return existsSync(f) ? readFileSync(f, 'utf8').trim() : null;
}

export function writeBuildId(web = WEB_DIR) {
  const id = srcBuildId(web);
  writeFileSync(join(web, ID_FILE), id + '\n');
  return id;
}

/** כמו stale() ב-scripts/web_build.sh: הסיבה ש-dist ישן (נתיב יחסי / 'missing'), או null כשעדכני */
export function staleReason(web = WEB_DIR) {
  const dist = join(web, 'dist', 'index.html');
  if (!existsSync(dist)) return 'missing';
  const t = statSync(dist).mtimeMs;
  for (const p of SRC_PATHS) {
    const hit = files(web, p).find(f => statSync(f).mtimeMs > t);
    if (hit) return relative(web, hit).split(sep).join('/');
  }
  return null;
}

/** מצב ה-dist מול המקור, בלי להפיל: { fresh, line, why } */
export function distStatus(web = WEB_DIR) {
  const stale = staleReason(web);
  const src = srcBuildId(web), dist = distBuildId(web);
  const line = `🧱 e2e dist=${dist ?? 'none'} src=${src}`;
  if (stale === 'missing') return { fresh: false, line, why: 'web/dist/index.html חסר' };
  if (stale) return { fresh: false, line, why: `${stale} חדש מ-web/dist` };
  if (dist && dist !== src) return { fresh: false, line, why: `dist נבנה ממקור אחר (dist=${dist}, src=${src})` };
  return { fresh: true, line, why: '' };
}

let _checked = false;
/** שלב 1: נכשל (throw) על dist ישן. פעם אחת לתהליך; מדפיס את שורת ה-build (שלב 2). */
export function assertFreshDist(web = WEB_DIR, env = process.env) {
  if (_checked) return;
  _checked = true;
  const st = distStatus(web);
  console.log(st.line);
  if (st.fresh) return;
  const msg = `web/dist ישן: ${st.why}. הריצו: bash scripts/web_build.sh (מתוך collect-agent) — e2e על dist ישן מדווח ✓ על ממשק אחר (מבקר 261)`;
  if (env.E2E_ALLOW_STALE === '1') { console.warn(`⚠️ E2E_ALLOW_STALE=1 — ממשיכים בכל זאת. ${msg}`); return; }
  throw new Error(msg);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [cmd, web = WEB_DIR] = process.argv.slice(2);
  if (cmd === 'write') console.log(`🧱 build-id ${writeBuildId(resolve(web))}`);
  else if (cmd === 'check') {
    const st = distStatus(resolve(web));
    console.log(st.line);
    if (!st.fresh) { console.error(`❌ ${st.why}`); process.exit(1); }
  } else { console.error('שימוש: node e2e/fresh.mjs write|check [web]'); process.exit(2); }
}
