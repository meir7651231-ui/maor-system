"""מנהל 558 (תשתית, «הבא» 2 מ-557 — «בידוד test_wait_loud מ-.venv קיים»).

שוחזר: `collect-agent/.venv` שבור של מפתח (קישור מת) + `pytest tests/test_wait_loud.py` ⇒ demo.sh הריץ
`rm -rf .venv` — ה-venv של המפתח נמחק (והבדיקה עצמה נכשלה על «לא אמורה לשנות את .venv»). אותו מסלול
מתקין תלויות ב-venv קיים חסר-תלויות (רשת), ושני רסיסים מקבילים בנו .venv משותף (483).
התיקון: `DEMO_NO_VENV=1` ⇒ demo.sh לא נוגע ב-.venv; כל בדיקה שמריצה את demo.sh האמיתי מתוך העץ — דרך
`tests/demo_env.isolated_demo_env`.
"""
import os
import re
import shutil
import subprocess  # nosec B404
import sys
from pathlib import Path

import pytest

from tests.demo_env import isolated_demo_env

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo.sh"
BASH = shutil.which("bash")


def _block(src):
    i = src.index('if [[ "${DEMO_NO_VENV:-}" == "1" ]]; then')
    j = src.index('python3 -c "$DEPS" 2>/dev/null || {', i)
    return src[i:j]


def test_no_venv_branch_wraps_every_venv_touch():
    src = DEMO.read_text(encoding="utf-8")
    head = src[:src.index('if [[ "${DEMO_NO_VENV:-}" == "1" ]]; then')]
    tail = src[src.index('python3 -c "$DEPS" 2>/dev/null || {'):]
    code = lambda t: "\n".join(ln for ln in t.splitlines() if not ln.lstrip().startswith("#"))  # noqa: E731
    # כל שימוש ב-.venv (rm/-m venv/PATH/pip) — רק בענף ה-else
    assert ".venv" not in code(head) and ".venv" not in code(tail)
    blk = _block(src)
    no_venv, rest = blk.split("\nelse\n", 1)
    assert ".venv" not in code(no_venv) and "pip install" not in no_venv
    assert "rm -rf .venv" in rest and "pip install" in rest and rest.rstrip().endswith("fi\nfi")


def test_every_in_tree_demo_run_is_isolated():
    # בדיקה שמריצה את demo.sh של העץ (לא עותק ב-tmp) חייבת לעבור דרך isolated_demo_env
    for f in sorted((ROOT / "tests").glob("test_*.py")):
        s = f.read_text(encoding="utf-8")
        if not re.search(r'subprocess\.run\(\[BASH, str\((ROOT / "demo\.sh"|DEMO)\)', s):
            continue
        runs = len(re.findall(r'subprocess\.run\(\[BASH, str\((ROOT / "demo\.sh"|DEMO)\)', s))
        assert s.count("isolated_demo_env(") >= runs, f.name


def test_isolated_env_helper():
    e = isolated_demo_env({"PATH": "/x", "A": "1"})
    assert e["DEMO_NO_VENV"] == "1" and e["A"] == "1"
    assert e["PATH"].split(os.pathsep)[0] == os.path.dirname(sys.executable)
    assert isolated_demo_env({"PATH": "/x"}, keep_path=True)["PATH"] == "/x"


def _copy_demo(work):
    work.mkdir()
    shutil.copy(DEMO, work / "demo.sh")
    v = work / ".venv" / "bin"
    v.mkdir(parents=True)
    (v / "python3").symlink_to(work / "nope" / "python3")   # .venv שבור של מפתח
    (work / ".venv" / "MARKER").write_text("mine")
    return work


@pytest.mark.skipif(not BASH, reason="צריך bash")
def test_broken_dev_venv_survives_no_venv_run(tmp_path):
    # demo.sh בעותק: python3 בלי התלויות (מפרש מערכת ריק) ⇒ חייב לעצור בהסבר, לא למחוק/לבנות .venv
    work = _copy_demo(tmp_path / "w")
    b = tmp_path / "bin"
    b.mkdir()
    (b / "python3").write_text('#!/bin/sh\nexec "%s" -I -S "$@"\n' % sys.executable)  # -S: בלי site ⇒ בלי תלויות
    (b / "python3").chmod(0o755)
    env = {"PATH": f"{b}{os.pathsep}/usr/bin{os.pathsep}/bin", "DEMO_NO_VENV": "1", "SKIP_WEB": "1",
           "HOME": str(tmp_path)}
    r = subprocess.run([BASH, str(work / "demo.sh"), "--check"], cwd=work, env=env,  # noqa: S603  # nosec B603
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 1 and "חסרות תלויות" in r.stderr, (r.returncode, r.stdout[-400:], r.stderr[-400:])
    assert (work / ".venv" / "MARKER").read_text() == "mine"
    assert os.path.islink(work / ".venv/bin/python3")
    assert "יוצר" not in r.stdout and "מתקין" not in r.stdout, r.stdout


@pytest.mark.skipif(not BASH, reason="צריך bash")
def test_no_venv_rejects_old_python(tmp_path):
    work = _copy_demo(tmp_path / "w")
    b = tmp_path / "bin"
    b.mkdir()
    (b / "python3").write_text('#!/bin/sh\necho "Python 3.9.6"; exit 1\n')
    (b / "python3").chmod(0o755)
    env = {"PATH": f"{b}{os.pathsep}/usr/bin{os.pathsep}/bin", "DEMO_NO_VENV": "1", "SKIP_WEB": "1"}
    r = subprocess.run([BASH, str(work / "demo.sh"), "--check"], cwd=work, env=env,  # noqa: S603  # nosec B603
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 1 and "DEMO_NO_VENV=1" in r.stderr and "3.11" in r.stderr, r.stderr[-400:]
    assert (work / ".venv" / "MARKER").exists()
