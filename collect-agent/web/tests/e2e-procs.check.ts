// הפעלה 235 (QA, «הבא» 2 מ-234): שרתים שבדיקות הדפדפן מרימות לא נשארים יתומים.
// הבאג: a11y.mjs ו-shots.mjs הרימו `npx vite preview` ועצרו ב-srv.kill() — נהרג רק npx, vite (נכד) נשאר על הפורט בכל
// ריצה, גם בהצלחה. ושאר הסקריפטים רשמו process.on('exit') בלבד ⇒ ב-SIGINT/SIGTERM השרת נשאר.
// עכשיו כל spawn ב-e2e/ עובר דרך spawnServer (lib.mjs): קבוצת תהליכים משלו, נהרגת ב-kill() וביציאה בכל דרך.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const LIB = fileURLToPath(new URL('../e2e/lib.mjs', import.meta.url));

const alive = (pid: number) => { try { process.kill(pid, 0); return true; } catch { return false; } };
const sleep = (ms: number) => new Promise(r => setTimeout(r, ms));
async function gone(pid: number) { for (let i = 0; i < 40 && alive(pid); i++) await sleep(50); return !alive(pid); }

// תהליך node שמרים «שרת» שהוא מעטפת (כמו npx) עם נכד ארוך-חיים (כמו vite), מדפיס את pid הנכד, ואז נגמר בדרך אחרת.
type Mode = 'kill' | 'ok' | 'throw' | 'sigint' | 'sigterm';
function runChild(mode: Mode): Promise<{ code: number | null; grandchild: number }> {
  const body = `import { spawnServer } from ${JSON.stringify(LIB)};
const srv = spawnServer('sh', ['-c', 'sleep 300 & echo $!; wait'], { stdio: ['ignore', 'pipe', 'ignore'] });
srv.stdout.once('data', async b => {
  console.log('gc=' + String(b).trim());
  const m = ${JSON.stringify(mode)};
  if (m === 'kill') { srv.kill(); await new Promise(r => setTimeout(r, 300)); process.exit(0); }
  if (m === 'ok') process.exit(0);
  if (m === 'throw') throw new Error('נפילה באמצע');
  setInterval(() => {}, 1000);
});`;
  return new Promise((res, rej) => {
    let gc = 0;
    const c = spawn(process.execPath, ['--input-type=module', '-e', body], { stdio: ['ignore', 'pipe', 'ignore'] });
    c.stdout.on('data', b => {
      const m = /gc=(\d+)/.exec(String(b));
      if (!m) return;
      gc = Number(m[1]);
      if (mode === 'sigint') c.kill('SIGINT');
      if (mode === 'sigterm') c.kill('SIGTERM');
    });
    c.on('error', rej);
    c.on('exit', code => res({ code, grandchild: gc }));
  });
}

for (const [mode, code] of [['kill', 0], ['ok', 0], ['throw', 1], ['sigint', 130], ['sigterm', 143]] as const) {
  test(`spawnServer: ${mode} ⇒ גם הנכד (vite מתחת ל-npx) מת, קוד ${code}`, async () => {
    const r = await runChild(mode);
    assert.ok(r.grandchild > 0, 'הנכד הופעל');
    try {
      assert.equal(r.code, code);
      assert.ok(await gone(r.grandchild), `נכד ${r.grandchild} נשאר יתום אחרי ${mode}`);
    } finally { try { process.kill(r.grandchild, 'SIGKILL'); } catch { /* מת */ } }
  });
}

// מנהל 689: `\bexec\(` תפס גם `/regex/.exec(url)` (ui-notices-lists.mjs:44) ⇒ job ה-web נפל ב-CI על קוד תקין.
// עכשיו: קריאה חשופה ל-spawn/fork/exec (לא מתודה של אובייקט אחר), trackProc ישיר, ייבוא spawn/fork/exec/execSync
// מ-child_process, או ייבוא של המודול כולו (cp.exec — אחרת המתודה הייתה עוקפת את המגן). execFileSync מותר (סינכרוני, לא שרת).
const DIRECT_SPAWN = new RegExp([
  String.raw`(^|[^\w.])(spawn|fork|exec|execFile)\(`,
  String.raw`trackProc\(`,
  String.raw`\{[^}]*\b(spawn|fork|exec|execSync)\b[^}]*\}\s*from\s*['"](node:)?child_process['"]`,
  String.raw`import\s+(\*\s+as\s+)?\w+\s+from\s*['"](node:)?child_process['"]`,
  String.raw`(require|import)\(\s*['"](node:)?child_process['"]`,
  // מנהל 691 (מבקר 445 · CCCCCCCC): רשימת-היתר במקום רשימת-איסור — כל שורה שמזכירה child_process ואינה *בדיוק*
  // הייבוא החד-שורתי של execFileSync נתפסת: execFile אסינכרוני, ייבוא מפוצל עם כינוי (שורת הסגירה «} from …»),
  // createRequire(...)('child_process'), וכל שם שיתווסף ל-API בעתיד.
  String.raw`^(?!import \{ execFileSync \} from '(node:)?child_process';\s*$).*child_process`,
].join('|'));

test('מגן-מקור (מנהל 689): מתודת exec של ביטוי רגולרי אינה spawn; ייבוא/קריאה ישירים עדיין נתפסים', () => {
  for (const l of [
    "const id = +/inbox\\/(\\d+)\\/done/.exec(route.request().url())[1];",
    "const m = RX.exec(text);",
    "import { execFileSync } from 'node:child_process';",
    "const srv = spawnServer('python3', []);",
  ]) assert.ok(!DIRECT_SPAWN.test(l), `חיובי-שגוי: ${l}`);
  for (const l of [
    "const srv = spawn('python3', []);",
    "  exec('npx vite preview');",
    "fork('./x.mjs');",
    "trackProc(p);",
    "import { spawn } from 'node:child_process';",
    "import { execFileSync, exec } from 'node:child_process';",
    "import { execSync } from 'child_process';",
    "import * as cp from 'node:child_process';",
    "import cp from 'node:child_process';",
    "const cp = await import('node:child_process');",
    "const { spawn: s } = require('child_process');",
    // מנהל 691 (CCCCCCCC)
    "import { execFile } from 'node:child_process';",
    "const p = execFile('npx', ['vite', 'preview']);",
    "} from 'node:child_process';",
    "import { execFileSync as run, spawn as launch } from 'node:child_process';",
    "import { execFileSync, execFile } from 'node:child_process';",
    "const cp = createRequire(import.meta.url)('child_process');",
    "import {execFileSync} from 'node:child_process'; import('node:child_process').then(m => m.spawn('x'));",
  ]) assert.ok(DIRECT_SPAWN.test(l), `לא נתפס: ${l}`);
});

test('מגן-מקור: כל spawn ב-e2e/ עובר דרך spawnServer (לא spawn/trackProc ישיר)', () => {
  const dir = new URL('../e2e/', import.meta.url);
  const bad: string[] = [];
  for (const f of readdirSync(dir)) {
    if (!f.endsWith('.mjs') || f === 'lib.mjs') continue;
    readFileSync(new URL(f, dir), 'utf8').split('\n').forEach((l, i) => {
      if (DIRECT_SPAWN.test(l)) bad.push(`${f}:${i + 1}`);
    });
  }
  assert.deepEqual(bad, []);
});
