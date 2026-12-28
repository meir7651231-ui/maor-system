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


@pytest.mark.xfail(strict=True, reason="ppppppppppppppppppppppp: «לא אצליח לשלם השבוע, אשלם בשבוע הבא» ⇒ CANT_PAY")
@pytest.mark.parametrize("text", CASES)
def test_atsliach_then_promise(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE and d.promise_date is not None, (d.intent, d.tags)


def test_control_promise():
    d = _d("לא אוכל לשלם השבוע, אשלם בשבוע הבא")
    assert d.intent == Intent.PROMISE and str(d.promise_date) == "2026-11-19"


def test_control_cant_pay():
    assert _d("לא אצליח לשלם השבוע").intent == Intent.CANT_PAY
