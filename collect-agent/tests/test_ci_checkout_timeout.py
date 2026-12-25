"""מנהל 274 — ריצה 833 בוטלה: שלב ה-checkout נתקע 15 דקות ובלע את כל ה-timeout של ג׳וב sqlcipher (3.11).
כל checkout ב-workflow של גבי חייב timeout קצר משלו (נכשל מהר ⇒ רואים תקלת runner, לא «בוטל» אחרי רבע שעה).

מנהל 999 — ה-fetch נתקע שוב (ריצות על 288baad8 ועל a918a26a) והפיל ריצה שלמה בלי קשר לקוד ⇒ לכל ג׳וב ניסיון שני
אחד: הראשון `continue-on-error`, השני רץ רק אם הראשון נכשל (ואם גם הוא נכשל — הג׳וב נכשל)."""
from pathlib import Path

import yaml

WF = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "collect-agent.yml"


def _checkouts(job):
    return [s for s in job["steps"] if str(s.get("uses", "")).startswith("actions/checkout")]


def test_every_checkout_has_short_timeout():
    jobs = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]
    assert len(jobs) >= 5
    for name, job in jobs.items():
        steps = _checkouts(job)
        assert steps, name
        for step in steps:
            t = step.get("timeout-minutes")
            assert isinstance(t, int) and 1 <= t <= 5, f"{name}: checkout בלי timeout קצר ({t})"
        assert sum(s["timeout-minutes"] for s in steps) < job["timeout-minutes"], name


def test_checkout_has_exactly_one_guarded_retry():
    jobs = yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]
    for name, job in jobs.items():
        steps = _checkouts(job)
        assert len(steps) == 2, name
        first, second = steps
        assert job["steps"].index(second) == job["steps"].index(first) + 1, name
        assert first.get("continue-on-error") is True and first.get("id"), name
        assert second.get("if") == f"steps.{first['id']}.outcome == 'failure'", name
        assert not second.get("continue-on-error"), f"{name}: כישלון שני חייב להפיל את הג׳וב"
        for s in steps:
            assert s.get("with", {}).get("persist-credentials") is False, name
