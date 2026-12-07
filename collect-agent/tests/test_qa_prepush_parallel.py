"""גבי בדיקות (7.12, בקשת המקשר) · שער ה-pre-push של collect-agent רץ במקביל.

הבעיה: pytest סדרתי ≈ 8.5 דק׳ (504 ש׳ כאן, 16,477 עוברות) והענף collect-agent זז בערך כל 10 דק׳ ⇒ כמעט כל push
נדחה («cannot lock ref»): עיצוב ושיווק נדחו 8 פעמים כל אחד.
התיקון: pytest-xdist (נעול ב-requirements-dev.lock) + `-n auto --dist loadfile` בשער. אותן בדיקות בדיוק — לא מדלגים
ולא מצמצמים. loadfile ולא load: בקרות ב-test_paid_never_reminded_fuzz / test_customer_wishes_fuzz קוראות מצב-מודול
שהזרעים מילאו ⇒ ב-load הן מדלגות («רץ רק יחד עם כל הזרעים») והאינווריאנט נשאר בלי בקרה. loadgroup + xdist_group לא
מחזיק את הקבוצה עם pytest 9.2 (נבדק על קובץ מינימלי). אומת: 16,505 בדיקות, תוצאה זהה לכל אחת מול הרצה סדרתית
(junitxml), 140 ש׳ במקום 504.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.test_mgr573_prepush_gabi_gate import HOOK, _commit, _fake, _git, _push, repo  # noqa: F401 — fixture

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def gate(request):
    return request.getfixturevalue("repo")   # אותו מאגר-בדיקה של mgr573 (hook אמיתי, python/ruff מזויפים)


def _src() -> str:
    return HOOK.read_text(encoding="utf-8")


def test_gate_runs_pytest_in_parallel_by_file():
    s = _src()
    assert '-m pytest -q -x -p no:cacheprovider $GABI_XDIST' in s
    assert 'GABI_XDIST="-n ${GABI_PYTEST_WORKERS:-auto} --dist loadfile"' in s


def test_gate_never_skips_or_narrows_tests_by_itself():
    # המקביליות רק מחלקת; אסור שהשער עצמו יוסיף -k / -m / --deselect / --ignore / -p no:xdist-like צמצום
    line = next(ln for ln in _src().splitlines() if '-m pytest -q -x' in ln)
    assert not re.search(r"\s(-k|-m\s|--deselect|--ignore|--lf|--last-failed|--sw)\b", line.split("-m pytest", 1)[1])


def test_xdist_is_locked_with_hashes():
    lock = (ROOT / "requirements-dev.lock").read_text(encoding="utf-8")
    assert re.search(r"^pytest-xdist==[\d.]+ \\\n\s+--hash=sha256:", lock, re.M)
    assert re.search(r"^execnet==[\d.]+ \\\n\s+--hash=sha256:", lock, re.M)
    assert "pytest-xdist" in (ROOT / "pyproject.toml").read_text(encoding="utf-8")


def test_hook_passes_parallel_flags_when_xdist_present(gate, tmp_path):
    r, b = gate
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 5\n")
    _fake(b, "ruff", 0, log)
    _fake(b, "fakepy", 0, log)   # עונה 0 גם ל-«import xdist»
    res = _push(r, b, base)
    assert res.returncode == 0, res.stderr
    calls = log.read_text(encoding="utf-8")
    assert "-m pytest -q -x -p no:cacheprovider -n auto --dist loadfile" in calls


def test_hook_falls_back_to_serial_without_xdist(gate, tmp_path):
    r, b = gate
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 6\n")
    _fake(b, "ruff", 0, log)
    p = b / "fakepy"   # «import pytest» עובר, «import xdist» נכשל, ההרצה עוברת
    p.write_text(f'#!/bin/bash\necho "py $*" >> "{log}"\n[[ "$2" == *xdist* ]] && exit 1\nexit 0\n', encoding="utf-8")
    p.chmod(0o755)
    res = _push(r, b, base)
    assert res.returncode == 0, res.stderr
    calls = log.read_text(encoding="utf-8")
    assert "-m pytest -q -x -p no:cacheprovider" in calls and "-n auto" not in calls
    assert "xdist לא מותקן" in res.stdout + res.stderr


def test_workers_1_means_serial(gate, tmp_path):
    r, b = gate
    log = tmp_path / "calls.log"
    base = _git(r, "rev-parse", "HEAD")
    _commit(r, "collect-agent/a.py", "X = 7\n")
    _fake(b, "ruff", 0, log)
    _fake(b, "fakepy", 0, log)
    res = _push(r, b, base, env_extra={"GABI_PYTEST_WORKERS": "1"})
    assert res.returncode == 0, res.stderr
    assert " -n " not in log.read_text(encoding="utf-8")
