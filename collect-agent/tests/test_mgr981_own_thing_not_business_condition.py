"""מנהל 981 · מבקר 800 🟠 (רגרסיה מ-979): תנאי על חפץ / צד של הלקוח/ה נקרא כ«תלוי בעסק».

«אשלם מחר כשהחלק שהזמנתי לאוטו יגיע» קיבל conditional_promise, המועד (9.11) נמחק, ולבעלים נכתב «התנאי תלוי בך» —
על מוסך / ספק של הלקוח/ה. התיקון: `_BIZ3_OWN_*_981` — שם-העצם שייך ללקוח/ה דרך פסוקית / צירוף שייכות ⇒ לא תנאי עסקי.
היום בבדיקה = יום ראשון 8.11.2026.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


OWN_DATED = [
    ("אשלם מחר כשהחלק שהזמנתי לאוטו יגיע", "2026-11-09"),
    ("אשלם מחר כשהחלק שהזמנתי לרכב שלי יגיע", "2026-11-09"),
    ("אשלם מחר אחרי שהתיקון ברכב שלי יסתיים", "2026-11-09"),
    ("אשלם מחר כשההזמנה שהזמנתי מהספק שלי תגיע", "2026-11-09"),
    ("I will pay tomorrow when the order I placed with my supplier arrives", "2026-11-09"),
    ("I'll pay Friday when the parts we ordered for our shop arrive", "2026-11-13"),
    ("I'll pay Friday when the repair on my car is done", "2026-11-13"),
]


@pytest.mark.parametrize("text,day", OWN_DATED)
def test_own_thing_condition_stays_dated_promise(text, day):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" not in d.tags and str(d.promise_date) == day


@pytest.mark.parametrize("text", ["אשלם כשהחלק שהזמנתי לאוטו יגיע",
                                  "I will pay when the parts I ordered for my car arrive"])
def test_own_thing_condition_without_date_is_not_business_card(text):
    d = _d(text)
    assert "conditional_promise" not in d.tags and d.promise_date is None


# נשאר תלוי-בעסק: פסוקית שייכות בלי צד של הלקוח/ה, «מכם / with you», ושייכות אחרי הפועל (מושא, לא בעלים).
STILL_BUSINESS = [
    "אשלם מחר כשהחלק שהזמנתי יגיע",
    "אשלם מחר כשהחלק שהזמנתי מכם יגיע",
    "אשלם מחר כשהטכנאי יגיע לבית שלי",
    "אשלם מחר כשהטכנאי יתקן את הדוד שלי",
    "אשלם מחר כשהטכנאי יסיים",
    "I'll pay Friday when the parts I ordered arrive",
    "I'll pay Friday when the order I placed with you arrives",
    "I'll pay Friday when the technician fixes my boiler",
    "I'll pay Friday when your technician comes to my house",
    "I'll pay Friday when the parts for my order arrive",
]


@pytest.mark.parametrize("text", STILL_BUSINESS)
def test_business_condition_unchanged(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags and d.promise_date is None


def test_dispute_path_delivery_condition_unchanged():
    d = _d("אשלם ברגע שהמשלוח יגיע")
    assert d.intent is Intent.DISPUTE and "conditional_promise" in d.tags


def test_own_garage_finishing_the_repair_is_not_business_condition():
    assert "conditional_promise" not in _d("אשלם מחר כשהמוסך שלי יסיים את התיקון").tags
