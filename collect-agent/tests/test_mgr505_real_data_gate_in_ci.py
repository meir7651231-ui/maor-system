"""מנהל 505 — סגירת «שער `REAL_DATA_ALLOWED=1`» (פתוח ב-STATUS מאז 290, «הבא» (2) של 503/504).

המקור: ביקורת 176 — שרת עם `REAL_DATA_ALLOWED=1` עלה בשקט בלי יומן שלילות (`OPTOUT_LEDGER`) לא-כתיב.
התיקון (175/176) והבדיקות קיימים (`test_critic_round176_ledger_required.py`, `test_real_data_gate.py`),
אבל אף אחד לא נעל ש-CI באמת מריץ אותם. כאן: ג׳וב ה-test ב-`collect-agent.yml` מריץ pytest על כל
`testpaths` בלי `-k`/`--deselect`/`--ignore`/`-m` שיכולים להשמיט אותם, וקבצי השער לא מסומנים skip.
"""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT.parent / ".github" / "workflows" / "collect-agent.yml"
GATE_TESTS = ["test_critic_round176_ledger_required.py", "test_real_data_gate.py"]
NARROWING = ("-k ", "--deselect", "--ignore", " -m ", "--lf", "--co")


def _pytest_runs():
    job = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["test"]
    return [s["run"] for s in job["steps"] if "pytest" in str(s.get("run", "")) and "python -m pytest" in s["run"]]


def test_ci_test_job_runs_full_pytest():
    runs = _pytest_runs()
    assert runs, "ג׳וב test לא מריץ pytest"
    for r in runs:
        line = " " + " ".join(r.split()).replace("python -m pytest", "pytest") + " "
        assert not any(n in line for n in NARROWING), f"pytest ב-CI מצומצם: {r!r}"
        # בלי נתיב מפורש ⇒ testpaths=["tests"] מ-pyproject (כל הבדיקות, כולל השער)
        assert " tests/" not in line or " tests/ " in line, r


def test_gate_tests_exist_and_not_skipped():
    for name in GATE_TESTS:
        src = (ROOT / "tests" / name).read_text(encoding="utf-8")
        assert "REAL_DATA_ALLOWED" in src, name
        assert "pytest.mark.skip" not in src and "pytestmark" not in src, f"{name} מסומן skip"
        assert "importorskip" not in src, name


def test_gate_tests_inside_testpaths():
    import tomllib

    cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    paths = cfg["tool"]["pytest"]["ini_options"]["testpaths"]
    assert paths == ["tests"]
