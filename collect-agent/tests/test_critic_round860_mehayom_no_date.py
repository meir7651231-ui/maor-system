"""מבקר 860 · XXXXXXXXXXXXXXXXXXXXXXX 🟡: שארית d211e86a (1048) — «מהיום / מעכשיו» ⇒ בלי תאריך.

1048 תיקן «אשלם ממחר» ⇒ 9.11 ו-«ממחרתיים» ⇒ 10.11 (תקין). אבל «אשלם מהיום» / «אשלם מעכשיו» / «אשלם 300 מהיום» / «אשלם
300 ש"ח החל מהיום» / «אשלם כבר מעכשיו» ⇒ PROMISE בלי תאריך — «שאלתי עד מתי», השהיה 3 ימים. מנגד «אשלם היום» / «עוד
היום» / «מהערב» / «I'll pay starting today» ⇒ 8.11 (תקין).
בקרות: «אשלם ממחר» ⇒ 9.11; «I'll pay starting today» ⇒ 8.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם מהיום", "אשלם מעכשיו", "אשלם 300 מהיום", 'אשלם 300 ש"ח החל מהיום']


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXXXXXXXXX: «אשלם מהיום» בלי תאריך")
@pytest.mark.parametrize("text", CASES)
def test_mehayom_is_today(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-08", (d.promise_date, d.tags)


CONTROLS = [("אשלם ממחר", "2026-11-09"), ("I'll pay starting today", "2026-11-08")]


@pytest.mark.parametrize(("text", "want"), CONTROLS)
def test_control(text, want):
    assert str(_d(text).promise_date) == want
