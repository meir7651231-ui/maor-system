"""מנהל 1051 · סגירת מבקר 860 — «אשלם מהיום / מעכשיו» ⇒ היום, ככלל-נפילה אחרון בלבד.

הניסיון הראשון (כלל ליד «היום») דרס מועדים מפורשים: «אשלם מעכשיו ועד יום שישי» ⇒ היום במקום 13.11, «מהיום בעוד שבוע»
⇒ היום במקום 15.11, «שנה מהיום» ⇒ היום מומצא. הבדיקות כאן נועלות שהכלל לא דורס מועד אחר, לא ממציא «היום» אחרי יחידת
משך לא-מפוענחת, ולא חל על הרגל / סירוב / אי-יכולת.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


TODAY = ["אשלם מהיום", "אשלם מעכשיו", "אשלם כבר מעכשיו", "אשלם 300 מהיום", 'אשלם 300 ש"ח החל מהיום']


@pytest.mark.parametrize("text", TODAY)
def test_today(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert str(d.promise_date) == "2026-11-08"


EXPLICIT_WINS = [
    ("אשלם מעכשיו ועד יום שישי", "2026-11-13"),
    ("אשלם מהיום בעוד שבוע", "2026-11-15"),
    ("אשלם מהיום ב-15.11", "2026-11-15"),
    ("אשלם 300 מהיום עד יום שישי", "2026-11-13"),
    ("אשלם מהיום 300 ועוד 300 ביום שישי", "2026-11-13"),
    ("אשלם 48 שעות מהיום", "2026-11-10"),
    ("אשלם שבוע מהיום", "2026-11-15"),
    ("אשלם 3 ימים מעכשיו", "2026-11-11"),
    ("אשלם חצי שעה מעכשיו", "2026-11-08"),
    ("אשלם ממחר", "2026-11-09"),
]


@pytest.mark.parametrize(("text", "want"), EXPLICIT_WINS)
def test_explicit_date_wins(text, want):
    assert str(_d(text).promise_date) == want


NO_INVENTED_TODAY = ["אשלם שנה מהיום", "אשלם רבעון מהיום", "אשלם חצי שנה מהיום", "מהיום והלאה אשלם בזמן",
                     "אשלם מהיום אחרי המשכורת"]


@pytest.mark.parametrize("text", NO_INVENTED_TODAY)
def test_no_invented_today(text):
    assert _d(text).promise_date is None


NOT_PROMISE = ["לא אשלם מהיום", "אני לא יכול לשלם מהיום", "מהיום אני מובטל"]


@pytest.mark.parametrize("text", NOT_PROMISE)
def test_not_a_promise(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE
    assert d.promise_date is None
