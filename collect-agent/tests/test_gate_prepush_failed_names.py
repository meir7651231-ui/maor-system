"""גבי backend 24.12 — שער ה-push מציג את שם הבדיקה שנכשלה.

הבאג: 23.12 השער נפל פעם אחת («1 failed, 34074 passed») על commit שעבר בהרצה החוזרת, ושם הבדיקה אבד: ה-hook הדפיס רק
`tail -n 25` ומחק את הלוג — שורת `FAILED` שמחוץ ל-25 השורות האחרונות (כמה כשלים, traceback ארוך, פלט worker) נעלמה.
עכשיו: `-rfE` מפורש · כל שורות FAILED/ERROR מכל הלוג מודפסות · הלוג המלא נשמר ונתיבו מודפס.
מריץ את ה-hook האמיתי בריפו זמני עם python מזויף (כמו test_mgr573).
"""
from __future__ import annotations

from tests.test_mgr573_prepush_gabi_gate import _commit, _fake, _git, _push, repo  # noqa: F401

NOISE = "\\n".join(f"noise line {i}" for i in range(40))


def _fake_py(bindir, log, body):
    p = bindir / "fakepy"
    p.write_text(f'#!/bin/bash\necho "py $*" >> "{log}"\n[ "$1" = "-c" ] && exit 0\n{body}\n', encoding="utf-8")
    p.chmod(0o755)


def _red(rp, tmp_path, body):
    r, b = rp
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 9\n")
    _fake(b, "ruff", 0, log)
    _fake_py(b, log, body)
    keep = tmp_path / "keep"
    keep.mkdir()
    res = _push(r, b, base, env_extra={"GABI_KEEP_LOG_DIR": str(keep)})
    return res, log, keep


def test_failed_names_shown_even_outside_tail(repo, tmp_path):  # noqa: F811
    body = ('printf "FAILED tests/test_a.py::test_one - AssertionError\\nERROR tests/test_b.py::test_two - boom\\n'
            + NOISE + '\\n2 failed, 10 passed\\n"; exit 1')
    res, log, keep = _red(repo, tmp_path, body)
    assert res.returncode == 1
    assert "FAILED tests/test_a.py::test_one" in res.stderr, res.stderr
    assert "ERROR tests/test_b.py::test_two" in res.stderr, res.stderr
    assert "בדיקות שנכשלו" in res.stderr
    kept = list(keep.glob("gabi-pytest-*.log"))
    assert len(kept) == 1 and "test_one" in kept[0].read_text(encoding="utf-8")
    assert f"לוג מלא: {kept[0]}" in res.stderr
    assert "-rfE" in log.read_text(encoding="utf-8"), "הסיכום מתבקש במפורש"


def test_no_failed_line_says_so(repo, tmp_path):  # noqa: F811
    res, _, keep = _red(repo, tmp_path, 'echo "INTERNALERROR> worker crashed"; exit 1')
    assert res.returncode == 1
    assert "לא נמצאה שורת FAILED/ERROR" in res.stderr, res.stderr
    assert list(keep.glob("gabi-pytest-*.log"))


def test_green_gate_unchanged(repo, tmp_path):  # noqa: F811
    r, b = repo
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 8\n")
    _fake(b, "ruff", 0, log)
    _fake_py(b, log, 'echo "5 passed"; exit 0')
    keep = tmp_path / "keep"
    keep.mkdir()
    res = _push(r, b, base, env_extra={"GABI_KEEP_LOG_DIR": str(keep)})
    assert res.returncode == 0, res.stderr
    assert "5 passed" in res.stdout and "בדיקות שנכשלו" not in res.stderr
    assert not list(keep.glob("*.log")), "בהצלחה לא נשאר לוג"
