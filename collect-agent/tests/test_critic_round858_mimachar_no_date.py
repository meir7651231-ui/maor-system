"""מבקר 858 · VVVVVVVVVVVVVVVVVVVVVVV 🟡: «ממחר» (מ + מחר) ⇒ בלי תאריך, מול «מיום שישי» ⇒ 13.11.

«אשלם ממחר» / «אשלם 300 ממחר» / «אשלם 300 ש"ח החל ממחר» / «אשלם 48 ש"ח ממחר» ⇒ PROMISE בלי תאריך — «שאלתי עד מתי»,
השהיה 3 ימים; «אשלם ממחר 300» ⇒ גם בלי partial. מנגד «אשלם 300 מיום שישי» ⇒ 13.11, «I'll pay 300 starting tomorrow» ⇒
9.11, «אשלם 300 ש"ח מחר» ⇒ 9.11 (תקין) — רק התחילית «מ» על «מחר» מפילה את העוגן.
בקרות: «אשלם 300 מיום שישי» ⇒ 13.11; «I'll pay 300 starting tomorrow» ⇒ 9.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם ממחר", "אשלם 300 ממחר", 'אשלם 300 ש"ח החל ממחר', "אשלם ממחר 300"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVVVVVVVVV: «אשלם ממחר» בלי תאריך")
@pytest.mark.parametrize("text", CASES)
def test_mimachar_is_tomorrow(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-09", (d.promise_date, d.tags)


CONTROLS = [("אשלם 300 מיום שישי", "2026-11-13"), ("I'll pay 300 starting tomorrow", "2026-11-09")]


@pytest.mark.parametrize(("text", "want"), CONTROLS)
def test_control(text, want):
    assert str(_d(text).promise_date) == want
