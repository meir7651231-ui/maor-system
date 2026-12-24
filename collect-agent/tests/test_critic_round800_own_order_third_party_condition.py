"""מבקר 800 · OOOOOOOOOOOOOOOOOOOOO 🟠: רגרסיה מ-63c40d1e (מנהל 979) — תנאי על חפץ/צד של הלקוח/ה נקרא כ«תלוי בעסק».

_BIZ3_COND_*_979 חוסם רק «של(י|נו)» מיד אחרי שם-העצם, אבל לא פסוקית-שייכות: «כשהחלק שהזמנתי לאוטו יגיע», «אחרי
שהתיקון ברכב שלי יסתיים», «when the order I placed with my supplier arrives», «when the parts I ordered for my car».
התוצאה: תגית conditional_promise, promise_date נמחק (היה 9.11), pause_until=None, ולבעלים נכתב «התנאי תלוי בך»
— על מוסך/ספק של הלקוח/ה. לפני 63c40d1e: PROMISE 9.11 + השהיה ל-10.11.
בקרות: «אשלם מחר כשהטכנאי יסיים» / «when your technician finishes» ⇒ conditional_promise (תקין);
«אשלם מחר כשהמשכורת תיכנס» ⇒ PROMISE 9.11.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

OWN_DATED = ["אשלם מחר כשהחלק שהזמנתי לאוטו יגיע", "אשלם מחר אחרי שהתיקון ברכב שלי יסתיים",
             "I will pay tomorrow when the order I placed with my supplier arrives"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOOOOOO: «כשהחלק שהזמנתי לאוטו» ⇒ תלוי-בעסק, המועד נמחק")
@pytest.mark.parametrize("text", OWN_DATED)
def test_own_condition_keeps_promise_date(text):
    d = _d(text)
    assert "conditional_promise" not in d.tags and str(d.promise_date) == "2026-11-09", (d.tags, d.promise_date)


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOOOOOO: «the parts I ordered for my car» ⇒ תלוי-בעסק")
def test_own_parts_not_business_condition():
    assert "conditional_promise" not in _d("I will pay when the parts I ordered for my car arrive").tags


@pytest.mark.parametrize("text", ["אשלם מחר כשהטכנאי יסיים", "I will pay when your technician finishes"])
def test_control_business_condition(text):
    assert "conditional_promise" in _d(text).tags


def test_control_salary_condition_keeps_date():
    d = _d("אשלם מחר כשהמשכורת תיכנס")
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-09"
