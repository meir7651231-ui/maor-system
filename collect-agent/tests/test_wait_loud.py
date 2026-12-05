"""הפעלה 197 — «פקודה חסרה/שרת שלא עלה ⇒ ממשיך בשקט» («הבא» 2 מ-195).

לולאות ההמתנה לשרת היו `curl … && break` (demo.sh, smoke_server.sh) ו-`if ((await fetch…).ok) break`
(5 סוויטות web/e2e). בלי curl (exit 127), או כשהשרת קרס בעלייה, הלולאה נגמרה בשקט והריצה נפלה אחר כך
בשגיאה לא קשורה («Connection refused», «fetch failed», timeout של playwright), בלי הלוג של השרת.
עכשיו: curl נבדק מראש ב-demo.sh; תהליך שמת ⇒ עצירה מיידית עם הלוג; לא עלה בזמן ⇒ הודעה ברורה ו-exit 1.
"""
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.demo_env import isolated_demo_env

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo.sh"
SMOKE = ROOT / "scripts" / "smoke_server.sh"
E2E = ROOT / "web" / "e2e"
BASH = shutil.which("bash")
NODE = shutil.which("node")

SILENT_SH = re.compile(r"for\s+_?\w*\s+in\s+\$\(seq[^;]*\);\s*do\s+curl[^;]*&&\s*break")
SILENT_JS = re.compile(r"\.ok\)\s*break;\s*\}\s*catch")


def _code(src):
    return "\n".join(ln for ln in src.splitlines() if not ln.lstrip().startswith("#"))


def test_no_silent_curl_wait_loops_in_shell_scripts():
    for f in [DEMO, *sorted((ROOT / "scripts").glob("*.sh"))]:
        assert not SILENT_SH.search(_code(f.read_text(encoding="utf-8"))), f.name


def test_demo_checks_curl_and_uses_wait_up_with_liveness():
    src = DEMO.read_text(encoding="utf-8")
    assert src.index("command -v curl") < src.index("wait_up \"http")
    assert src.count('wait_up "http') == 2
    body = src[src.index("wait_up() {"):src.index("\n}\n", src.index("wait_up() {"))]
    assert 'kill -0 "$2"' in body and "exit 1" in body and "-m 2" in body


def test_smoke_wait_fails_loud():
    src = _code(SMOKE.read_text(encoding="utf-8"))
    assert 'kill -0 "$PID"' in src and '[ -n "$UP" ] ||' in src


def test_every_e2e_server_suite_waits_loudly():
    spawners = [f for f in E2E.glob("*.mjs") if "app.main:_lazy_app" in f.read_text(encoding="utf-8")]
    assert len(spawners) >= 6, spawners
    for f in spawners:
        s = f.read_text(encoding="utf-8")
        assert not SILENT_JS.search(s), f.name
        assert "waitHealthy(" in s or "throw new Error('לא עלה" in s, f.name


def test_every_spawned_python_process_is_watched():
    # הפעלה 198: rebuild.mjs המתין ל-mock ולשרת בלולאה שזרקה רק אחרי 20 שניות ולא זיהתה תהליך שמת.
    # כל spawn של python3 בסוויטות e2e ⇒ waitHealthy משלו (שמזהה יציאה מיידית).
    for f in E2E.glob("*.mjs"):
        s = f.read_text(encoding="utf-8")
        spawned = s.count("spawn('python3'")
        if f.name == "lib.mjs" or not spawned:
            continue
        assert s.count("waitHealthy(") >= spawned, (f.name, spawned)
        assert "const up = async" not in s, f.name


@pytest.mark.skipif(not NODE, reason="node לא מותקן")
def test_wait_healthy_path_and_any_status():
    # ה-mock עונה 401/404 על /users/me בלי טוקן — anyStatus מקבל כל תשובה; בלי anyStatus — ממשיך לחכות
    r = _run_node("""
      import http from 'node:http'; import { waitHealthy } from './lib.mjs';
      const s = http.createServer((q, a) => { a.statusCode = q.url === '/users/me' ? 401 : 500; a.end(); });
      await new Promise(r => s.listen(0, '127.0.0.1', r)); const b = 'http://127.0.0.1:' + s.address().port;
      await waitHealthy(b, null, { path: '/users/me', anyStatus: true, tries: 3, ms: 10 }); console.log('ANY-OK');
      try { await waitHealthy(b, null, { path: '/users/me', tries: 3, ms: 10 }); console.log('STRICT-PASSED'); }
      catch (e) { console.log('STRICT-THREW ' + e.message); }
      s.close();
    """)
    assert "ANY-OK" in r.stdout and "STRICT-THREW" in r.stdout and "/users/me" in r.stdout, r.stdout + r.stderr


def _run_node(js):
    return subprocess.run([NODE, "--input-type=module", "-e", js], cwd=E2E, capture_output=True,  # noqa: S603
                          text=True, timeout=30)


@pytest.mark.skipif(not NODE, reason="node לא מותקן")
def test_wait_healthy_throws_when_server_exits():
    t0 = time.monotonic()
    r = _run_node("""
      import { spawn } from 'node:child_process'; import { waitHealthy } from './lib.mjs';
      const srv = spawn(process.execPath, ['-e', 'process.exit(3)']);
      try { await waitHealthy('http://127.0.0.1:9', srv); console.log('PASSED'); }
      catch (e) { console.log('ERR ' + e.message); }""")
    assert "ERR" in r.stdout and "קוד 3" in r.stdout, r.stdout + r.stderr
    assert time.monotonic() - t0 < 10   # מיידי, לא אחרי 20 שניות


@pytest.mark.skipif(not NODE, reason="node לא מותקן")
def test_wait_healthy_throws_on_spawn_error_and_timeout():
    r = _run_node("""
      import { spawn } from 'node:child_process'; import { waitHealthy } from './lib.mjs';
      const a = spawn('no-such-binary-gabi-197');
      try { await waitHealthy('http://127.0.0.1:9', a); console.log('PASSED-A'); }
      catch (e) { console.log('A ' + e.message); }
      try { await waitHealthy('http://127.0.0.1:9', null, { tries: 3, ms: 10 }); console.log('PASSED-B'); }
      catch (e) { console.log('B ' + e.message); }""")
    assert "A " in r.stdout and "לא הופעל" in r.stdout, r.stdout + r.stderr
    assert "B " in r.stdout and "לא עלה" in r.stdout and "PASSED" not in r.stdout, r.stdout


def _python_with_deps():
    try:
        subprocess.run([sys.executable, "-c", "import fastapi, httpx, uvicorn, cryptography, pydantic"],
                       check=True, capture_output=True)
    except subprocess.CalledProcessError:
        return None
    return sys.executable


def _mirror_bins_without(dest: Path, dirs, exclude: str) -> None:
    """מראה של תיקיות bin בלי פקודה אחת. lexists ולא exists: ב-ubuntu /bin ⇒ /usr/bin, ושם יש
    קישורים שבורים (grub-ntldr-img) — exists() מחזיר False עליהם ⇒ הקישור נוצר פעמיים ⇒ FileExistsError
    (CI ריצה 534, הפעלה 198)."""
    dest.mkdir(exist_ok=True)
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for p in Path(d).iterdir():
            if p.name != exclude and not os.path.lexists(dest / p.name):
                (dest / p.name).symlink_to(p)


def test_mirror_bins_survives_dangling_links_and_duplicate_dirs(tmp_path):
    # ראי של סביבת ה-runner: אותה תיקייה פעמיים (/bin ⇒ /usr/bin) ובה קישור שבור
    src = tmp_path / "usrbin"
    src.mkdir()
    (src / "curl").write_text("")
    (src / "ok").write_text("")
    (src / "dangling").symlink_to(tmp_path / "nope")
    alias = tmp_path / "bin"
    alias.symlink_to(src)
    dest = tmp_path / "out"
    _mirror_bins_without(dest, (str(src), str(alias), str(tmp_path / "missing")), "curl")
    names = sorted(x.name for x in dest.iterdir())
    assert names == ["dangling", "ok"]


@pytest.mark.skipif(not BASH or not _python_with_deps(), reason="צריך bash ופייתון עם התלויות")
def test_demo_without_curl_fails_with_clear_message(tmp_path):
    # PATH מלאכותי: כל /usr/bin ו-/bin חוץ מ-curl, ו-python3 = המפרש הנוכחי (עם התלויות)
    b = tmp_path / "bin"
    _mirror_bins_without(b, ("/usr/bin", "/bin"), "curl")
    # הפעלה 215: עטיפת exec ולא symlink — symlink למפרש של venv חיצוני מאבד את ה-venv (pyvenv.cfg נחפש
    # ליד הקישור) ⇒ «חסרות תלויות» ⇒ demo.sh בנה collect-agent/.venv מהקישור הזמני ⇒ קישור מת בריצה הבאה.
    for n in ("python3", "python"):
        (b / n).unlink(missing_ok=True)
        (b / n).write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        (b / n).chmod(0o755)
    venv = ROOT / ".venv"
    before = os.readlink(venv / "bin" / "python3") if os.path.islink(venv / "bin" / "python3") else venv.exists()
    env = isolated_demo_env({**os.environ, "PATH": str(b), "SKIP_WEB": "1", "PORT": "8971"}, keep_path=True)
    r = subprocess.run([BASH, str(DEMO), "--check"], cwd=ROOT, env=env, capture_output=True,  # noqa: S603
                       text=True, timeout=60)
    assert r.returncode == 1 and "חסר curl" in r.stderr, (r.returncode, r.stderr[-800:])
    after = os.readlink(venv / "bin" / "python3") if os.path.islink(venv / "bin" / "python3") else venv.exists()
    assert after == before, "הבדיקה לא אמורה ליצור/לשנות את collect-agent/.venv"
    assert "יוצר סביבה מקומית" not in r.stdout, r.stdout[-500:]


@pytest.mark.skipif(not BASH or not shutil.which("curl") or not _python_with_deps(),
                    reason="צריך bash, curl ופייתון עם התלויות")
def test_demo_server_crash_at_boot_fails_fast_with_log():
    # הפורט תפוס (שרת יתום / תוכנה אחרת) ⇒ uvicorn יוצא מיד. קודם: 15 שניות המתנה ואז שגיאה בלי הלוג.
    hold = socket.socket()
    hold.bind(("127.0.0.1", 0))
    hold.listen(1)
    port = hold.getsockname()[1]
    # מנהל 301: GI_PORT היה port+7 ⇒ ב-CI עמוס הפורט נתפס ע״י בדיקה אחרת והמוק נפל לפני השרת (ריצה 921).
    # פורט פנוי אמיתי מהמערכת, משוחרר רגע לפני ההרצה.
    with socket.socket() as gi:
        gi.bind(("127.0.0.1", 0))
        gi_port = gi.getsockname()[1]
    env = isolated_demo_env({**os.environ, "SKIP_WEB": "1", "PORT": str(port), "GI_PORT": str(gi_port)})
    t0 = time.monotonic()
    try:
        r = subprocess.run([BASH, str(DEMO), "--check"], cwd=ROOT, env=env, capture_output=True,  # noqa: S603
                           text=True, timeout=90)
    finally:
        hold.close()
    assert r.returncode == 1, (r.returncode, r.stdout[-500:], r.stderr[-800:])
    assert "שרת גבי יצא לפני שעלה" in r.stderr, r.stderr[-800:]
    log = r.stderr.lower()
    assert "already in use" in log or "address" in log, r.stderr[-800:]  # הלוג של השרת מוצג
    assert time.monotonic() - t0 < 30
