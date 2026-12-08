"""גבי בדיקות (8.12, מנהל 363) · ה-500 הנדיר ב-GET /dashboard חייב להשאיר stack trace ב-CI.

נבדק אמפירית: שרת שעולה כמו ב-e2e (DEMO=1, --log-level info, stdout+stderr לקובץ דרך srvStdio) עם /dashboard
שזורק ⇒ הלוג מכיל את שורת ה-500 ו-traceback מלא (~230 שורות, עד app/main.py:718), גם אחרי סינון ההסתרה.
הפער שנמצא: צעד ההדפסה בכישלון מציג `tail -n 200` לכל קובץ ⇒ 500 באמצע ריצה נחתך מפלט ה-CI. התיקון:
scripts/e2e_tracebacks.py מוציא כל 5xx וכל traceback במלואו, בצעד `if: failure()`. השרשרת ננעלת כאן.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT.parent / ".github" / "workflows" / "collect-agent.yml"
E2E = ROOT / "web" / "e2e"
SCRIPT = ROOT / "scripts" / "e2e_tracebacks.py"

LOG = """\
INFO:     Uvicorn running on http://127.0.0.1:8150
INFO:     127.0.0.1:1 - "GET /dashboard HTTP/1.1" 200 OK
INFO:     127.0.0.1:2 - "GET /dashboard HTTP/1.1" 500 Internal Server Error
ERROR:    Exception in ASGI application
  + Exception Group Traceback (most recent call last):
  |   File "/x/starlette/_utils.py", line 77, in collapse_excgroups
  |     yield
  | ExceptionGroup: unhandled errors in a TaskGroup (1 sub-exception)
  +-+---------------- 1 ----------------
    | Traceback (most recent call last):
    |   File "/x/app/main.py", line 718, in dashboard
    |     return gzip_json(request, svc.dashboard())
    | sqlite3.OperationalError: database is locked
    +------------------------------------
INFO:     127.0.0.1:3 - "GET /me HTTP/1.1" 200 OK
Traceback (most recent call last):
  File "/x/app/service.py", line 10, in dashboard
    rows = self.db.q(sql)
sqlite3.OperationalError: database is locked
INFO:     127.0.0.1:4 - "POST /plan HTTP/1.1" 503 Service Unavailable
"""


def _run(d: Path) -> str:
    return subprocess.run([sys.executable, "-I", str(SCRIPT), str(d)], capture_output=True, text=True,  # noqa: S603
                          check=True, encoding="utf-8").stdout


def test_extracts_every_5xx_and_whole_tracebacks(tmp_path):
    (tmp_path / "server-a.log").write_text(LOG, encoding="utf-8")
    (tmp_path / "server-ok.log").write_text('INFO: 127.0.0.1:1 - "GET /me HTTP/1.1" 200 OK\n', encoding="utf-8")
    out = _run(tmp_path)
    assert "server-a.log: 2 תשובות 5xx · 2 tracebacks" in out
    assert "server-a.log:3:" in out and "server-a.log:20:" in out       # שורות ה-500 וה-503, עם מספר שורה
    assert out.count("main.py\", line 718, in dashboard") == 1             # ה-traceback המקונן במלואו
    assert out.count("sqlite3.OperationalError: database is locked") == 2
    assert "GET /me" not in out                                           # בקשה תקינה לא נכנסת לבלוק
    assert "server-ok.log" not in out


def test_long_traceback_is_not_cut(tmp_path):
    frames = "".join(f'  File "/x/m{i}.py", line {i}, in f{i}\n    g{i}()\n' for i in range(150))   # 300 שורות
    (tmp_path / "server-b.log").write_text(
        '"GET /dashboard HTTP/1.1" 500 Internal Server Error\nTraceback (most recent call last):\n'
        + frames + "RuntimeError: deep\n", encoding="utf-8")
    out = _run(tmp_path)
    assert 'm0.py", line 0' in out and 'm149.py", line 149' in out and "RuntimeError: deep" in out


def test_no_logs_is_explained_not_crashing(tmp_path):
    assert "אין קובצי לוג" in _run(tmp_path)


def test_ci_keeps_the_whole_chain():
    wf = WF.read_text(encoding="utf-8")
    assert 'E2E_LOG_DIR=$RUNNER_TEMP/shots' in wf                         # הלוגים נכתבים לתיקייה שעולה
    assert re.search(r"if: failure\(\)\s+uses: actions/upload-artifact@v4\s+with:\s+name: web-e2e-shots\s+"
                     r"path: \$\{\{ runner\.temp \}\}/shots", wf), "ה-artifact של הצילומים+הלוגים חסר"
    assert re.search(r"if: failure\(\)\s+run: python3 -I \.\./scripts/e2e_tracebacks\.py \"\$E2E_LOG_DIR\"", wf)


def test_every_e2e_that_starts_the_python_server_writes_a_log():
    # e2e חדש שמעלה uvicorn בלי srvStdio ⇒ אין לוג ⇒ 500 עתידי שוב בלי traceback
    missing = [f.name for f in sorted(E2E.glob("*.mjs"))
               if "uvicorn" in (t := f.read_text(encoding="utf-8")) and "srvStdio(" not in t]
    assert not missing, f"e2e שמעלים שרת בלי srvStdio: {missing}"
