"""מנהל 1048 (מבקר 858 · VVVVVVVVVVVVVVVVVVVVVVV 🟡): «ממחר» / «ממחרתיים» ⇒ עוגן (היה בלי תאריך ⇒ «עד מתי?»).

«אשלם ממחר» / «300 החל ממחר» ⇒ מחר; «ממחרתיים» ⇒ מחרתיים; «אשלם ממחר 300» ⇒ גם partial_promise (הרחבת 1011).
בקרות: שלילה, היסט מעוגן («3 ימים ממחר» נשאר של 811), סכום דו-ספרתי בלי מטבע (נשאר בלי partial), כל היתרה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "want"), [
    ("אשלם ממחר", "2026-11-09"),
    ("אשלם 300 ממחר", "2026-11-09"),
    ('אשלם 300 ש"ח החל ממחר', "2026-11-09"),
    ('אשלם 48 ש"ח ממחר', "2026-11-09"),
    ("אשלם ממחר 300", "2026-11-09"),
    ("אשלם ממחרתיים", "2026-11-10"),
    ("אשלם לך ממחרתיים 300", "2026-11-10"),
    ("אשלם 3 ימים ממחר", "2026-11-12"),
    ("אשלם 48 שעות ממחר", "2026-11-11"),
    ("אשלם 300 מחר", "2026-11-09"),
    ("לא ממחר, אשלם ביום שישי", "2026-11-13"),
])
def test_date(text, want):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert str(d.promise_date) == want, (d.promise_date, d.tags)


@pytest.mark.parametrize("text", ["אשלם ממחר 300", "אשלם 300 ממחר", "אשלם לך ממחרתיים 300"])
def test_partial(text):
    assert "partial_promise" in _d(text).tags


@pytest.mark.parametrize("text", ["אשלם ממחר", "אשלם ממחר 15", "אשלם ממחר 1200"])
def test_not_partial(text):
    assert "partial_promise" not in _d(text).tags


@pytest.mark.parametrize("text", ["לא אשלם ממחר", "ממחר אני בחופשה"])
def test_not_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE
    assert d.promise_date is None
