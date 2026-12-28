"""מבקר 878 · ppppppppppppppppppppppp 🟠: «לא אצליח לשלם השבוע, אשלם בשבוע הבא» ⇒ CANT_PAY — ההבטחה אובדת.

תיקון 876 (817d66e4) זיהה «לא אוכל / נוכל / אצליח לשלם החודש» כקושי (תקין). כשהמשפט ממשיך בהבטחה: «לא אוכל לשלם השבוע,
אשלם בשבוע הבא» / «לא נוכל ..., נשלם בשבוע הבא» / «לא אוכל לשלם בזמן, אשלם ביום חמישי» ⇒ PROMISE (תקין). אבל עם «אצליח»:
«לא אצליח לשלם השבוע, אשלם בשבוע הבא» / «..., אשלם 300 בשבוע הבא» / «לא אצליח לשלם החודש, אשלם בחודש הבא» ⇒ CANT_PAY
«סיפר/ה על קושי. טיוטת הצעה: 3 תשלומים» — המועד והסכום שהלקוח הבטיח נזרקים ומוצעת פריסה שלא ביקש.
בקרות: «לא אוכל לשלם השבוע, אשלם בשבוע הבא» ⇒ PROMISE 19.11; «לא אצליח לשלם השבוע» לבד ⇒ CANT_PAY.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אצליח לשלם השבוע, אשלם בשבוע הבא", "לא אצליח לשלם השבוע, אשלם 300 בשבוע הבא",
         "לא אצליח לשלם החודש, אשלם בחודש הבא", "לא נצליח לשלם השבוע, נשלם בשבוע הבא"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# מנהל 1071: נסגר — «אצליח / נצליח» נוספו לרשימת הפועל ב-`_NOT_NEAR` (היו רק «אוכל / נוכל»).
@pytest.mark.parametrize("text", CASES)
def test_atsliach_then_promise(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE and d.promise_date is not None, (d.intent, d.tags)


def test_control_promise():
    d = _d("לא אוכל לשלם השבוע, אשלם בשבוע הבא")
    assert d.intent == Intent.PROMISE and str(d.promise_date) == "2026-11-19"


def test_control_cant_pay():
    assert _d("לא אצליח לשלם השבוע").intent == Intent.CANT_PAY


# מנהל 1071 — נעילות סביב התיקון: מה שלא הבטחה נשאר כמו קודם.
@pytest.mark.parametrize("text,intent", [
    ("לא אצליח לשלם השבוע, פוטרתי", Intent.CANT_PAY),
    ("לא אצליח לשלם השבוע, אשלם כשאוכל", Intent.CANT_PAY),
    ("לא אצליח לשלם השבוע, אולי בשבוע הבא", Intent.UNKNOWN),
    ("לא אצליח לשלם השבוע, לא קיבלתי את הסחורה", Intent.DISPUTE),
    ("לא נצליח לשלם החודש", Intent.CANT_PAY),
])
def test_mgr1071_not_a_promise(text, intent):
    d = _d(text)
    assert d.intent == intent and d.promise_date is None, (d.intent, d.tags)


@pytest.mark.parametrize("text,date", [
    ("השבוע לא אצליח, בשבוע הבא כן", "2026-11-19"),
    ("לא אצליח להעביר היום, אעביר מחר", "2026-11-09"),
])
def test_mgr1071_more_promises(text, date):
    d = _d(text)
    assert d.intent == Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.tags)


def test_mgr1071_partial_amount_tagged():
    d = _d("לא אצליח לשלם השבוע, אשלם 300 בשבוע הבא")
    assert d.intent == Intent.PROMISE and "partial_promise" in d.tags
