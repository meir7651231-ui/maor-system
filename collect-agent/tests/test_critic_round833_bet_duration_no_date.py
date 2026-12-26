"""מבקר 833 · WWWWWWWWWWWWWWWWWWWWWW 🟡: «אשלם בשלושה ימים» / «ביומיים» / «בשבוע» ⇒ PROMISE בלי תאריך (שאלת «עד מתי»).

«ב-» + משך = בתוך המשך: «אשלם בשלושה ימים» / «אשלם ב-3 ימים» / «אשלם ביומיים» / «אשלם בחמישה ימים» / «אשלם בשבוע» /
«אשלם בשבועיים» ⇒ PROMISE vague (None) — הסוכן שואל «עד מתי» ומשהה 3 ימים, אף שהמועד נאמר. המקבילות «אשלם תוך שלושה
ימים» / «אשלם בעוד שלושה ימים» / «I'll pay in three days» ⇒ 11.11 (תקין). (היום 8.11.)
בקרות: «אשלם תוך שלושה ימים» / «I'll pay in three days» ⇒ 11.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = [("אשלם בשלושה ימים", "2026-11-11"), ("אשלם ב-3 ימים", "2026-11-11"),
         ("אשלם ביומיים", "2026-11-10"), ("אשלם בשבוע", "2026-11-15")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWWWWWWWW: «אשלם בשלושה ימים» ⇒ בלי תאריך")
@pytest.mark.parametrize(("text", "want"), CASES)
def test_bet_duration_has_date(text, want):
    d = _d(text)
    assert str(d.promise_date) == want, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["אשלם תוך שלושה ימים", "I'll pay in three days"])
def test_control_within(text):
    assert str(_d(text).promise_date) == "2026-11-11"
