"""מבקר 790 · EEEEEEEEEEEEEEEEEEEEE 🟠: «אין סיכוי שלא אשלם מחר» ⇒ 🔴 DISPUTE — הבטחה חזקה (שלילה כפולה) נקראת כמחלוקת.

«אין סיכוי שלא אשלם מחר» = «בטוח אשלם מחר», אבל «לא אשלם» הפנימי מכריע: «אין סיכוי שלא אשלם מחר» / «אין מצב שלא
אשלם מחר» / «אין סיכוי שלא אשלם ביום שישי» / «לא יכול להיות שלא אשלם מחר» / «there's no way I won't pay tomorrow» /
«no chance I won't pay Friday» ⇒ «🔴 חולק/ת על החוב», בלי promise_date — ההבטחה אובדת והתרעת-מחלוקת שקרית.
בקרות: «בטוח שאשלם מחר» / «אין ספק שאשלם מחר» ⇒ PROMISE 9.11.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

DOUBLE = [("אין סיכוי שלא אשלם מחר", "2026-11-09"), ("אין מצב שלא אשלם מחר", "2026-11-09"),
          ("אין סיכוי שלא אשלם ביום שישי", "2026-11-13"), ("there's no way I won't pay tomorrow", "2026-11-09")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEEEEEEE: «אין סיכוי שלא אשלם מחר» ⇒ DISPUTE")
@pytest.mark.parametrize(("text", "date"), DOUBLE)
def test_double_negation_is_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", ["בטוח שאשלם מחר", "אין ספק שאשלם מחר"])
def test_control_sure_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-09"


def test_control_real_refusal_dispute():
    assert _d("בחיים לא אשלם עד יום שישי").intent is Intent.DISPUTE
