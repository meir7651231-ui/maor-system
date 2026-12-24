"""מבקר 802 · QQQQQQQQQQQQQQQQQQQQQ 🟠: שארית 96019e91 (מנהל 981) — בעל-מקצוע **שהלקוח/ה שכר/ה** נקרא כ«צד של העסק».

981 החריג חפץ של הלקוח/ה («כשהחלק שהזמנתי לאוטו יגיע» ⇒ שוב PROMISE 9.11), אבל לא בעל-מקצוע שהלקוח/ה עצמו/ה הביא/ה:
«אשלם מחר כשהטכנאי ששכרתי יסיים», «I will pay tomorrow when the technician I hired finishes», «…when the plumber I
called finishes» ⇒ conditional_promise, promise_date נמחק (צריך 9.11), pause_until=None, ולבעלים «התנאי תלוי בך».
גם (ב): «I will pay tomorrow when the product I bought from you arrives» ⇒ **לא** מותנה (product חסר ברשימה האנגלית),
בעוד «אשלם מחר כשהמוצר שקניתי מכם יגיע» ⇒ conditional_promise.
בקרות: «אשלם מחר כשהאינסטלטור שלי יסיים» ⇒ PROMISE 9.11; «when the technician you sent finishes» ⇒ conditional_promise.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

HIRED = ["אשלם מחר כשהטכנאי ששכרתי יסיים", "I will pay tomorrow when the technician I hired finishes",
         "I will pay tomorrow when the plumber I called finishes"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQQQQQQ: «הטכנאי ששכרתי» ⇒ תלוי-בעסק, המועד נמחק")
@pytest.mark.parametrize("text", HIRED)
def test_own_hired_contractor_keeps_date(text):
    d = _d(text)
    assert "conditional_promise" not in d.tags and str(d.promise_date) == "2026-11-09", (d.tags, d.promise_date)


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQQQQQQ: «the product I bought from you» ⇒ לא מותנה")
def test_product_bought_from_you_is_conditional():
    assert "conditional_promise" in _d("I will pay tomorrow when the product I bought from you arrives").tags


def test_control_own_plumber_keeps_date():
    d = _d("אשלם מחר כשהאינסטלטור שלי יסיים")
    assert "conditional_promise" not in d.tags and str(d.promise_date) == "2026-11-09"


@pytest.mark.parametrize("text", ["I will pay when the technician you sent finishes",
                                  "אשלם מחר כשהמוצר שקניתי מכם יגיע"])
def test_control_business_condition(text):
    assert "conditional_promise" in _d(text).tags
