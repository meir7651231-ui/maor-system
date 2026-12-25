"""מבקר 824 · MMMMMMMMMMMMMMMMMMMMMM 🟠: «אשלח לך מחר 1200» / «אשלח בביט ביום שישי» ⇒ UNKNOWN (ההבטחה לא זוהתה).

«אשלח לך מחר 1200» / «אשלח לך 1200 מחר» / «אשלח 300 בביט מחר» / «אשלח לך בביט ביום שישי» / «אשלח לך את ה-1200 ביום
שישי» ⇒ UNKNOWN — בלי מועד ובלי מעקב. המקבילות «אעביר לך מחר 1200» / «אשלם לך מחר 1200» / «I'll send 1200 tomorrow»
/ «אשלח לך את הכסף מחר» ⇒ PROMISE 9.11 (תקין) — רק «אשלח» + סכום/ביט נופל. קיים מזמן (HEAD~40).
בקרות: «אעביר לך מחר 1200» / «אשלח לך את הכסף מחר» ⇒ 9.11; «אשלח לך מחר את המסמך» לא PROMISE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = [("אשלח לך מחר 1200", "2026-11-09"), ("אשלח 300 בביט מחר", "2026-11-09"),
         ("אשלח לך בביט ביום שישי", "2026-11-13"), ("אשלח לך את ה-1200 ביום שישי", "2026-11-13")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMMMMMMMM: «אשלח לך מחר 1200» ⇒ UNKNOWN")
@pytest.mark.parametrize(("text", "want"), CASES)
def test_will_send_amount_is_promise(text, want):
    d = _d(text)
    assert str(d.promise_date) == want, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["אעביר לך מחר 1200", "אשלח לך את הכסף מחר"])
def test_control_promise(text):
    assert str(_d(text).promise_date) == "2026-11-09"


def test_control_document_not_promise():
    assert _d("אשלח לך מחר את המסמך").intent is not Intent.PROMISE
