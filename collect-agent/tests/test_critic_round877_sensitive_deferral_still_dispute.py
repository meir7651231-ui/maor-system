"""מבקר 877 · ooooooooooooooooooooooo 🔴: «לא אשלם עכשיו, אשלם אחרי הכימותרפיה / הלוויה» ⇒ DISPUTE (עם תג sensitive!).

תיקון 875 (2c514c1f): «לא אשלם עכשיו, אשלם אחרי הלידה / הניתוח / השבעה / המילואים / האשפוז» ⇒ PROMISE / CANT_PAY
sensitive|reservist (תקין). אבל מילים רגישות אחרות — שהמנוע עצמו מתייג sensitive — עדיין ⇒ DISPUTE 🔴 «חולק/ת על החוב»:
«אחרי הכימותרפיה» / «אחרי ההלוויה» / «כשאחזור מהשבעה» / «אחרי שאבא יצא מאשפוז». (בלי «לא אשלם עכשיו» — «אשלם אחרי
הכימותרפיה» ⇒ CANT_PAY sensitive, תקין.) לקוח באבל/בטיפול רפואי מסומן כמתכחש לחוב.
בקרות: «לא אשלם עכשיו, אשלם אחרי הניתוח» ⇒ לא DISPUTE; «לא אשלם עכשיו, אשלם אחרי מותי» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אשלם עכשיו, אשלם אחרי הכימותרפיה", "לא אשלם עכשיו, אשלם אחרי ההלוויה",
         "לא אשלם עכשיו, אשלם כשאחזור מהשבעה", "לא אשלם עכשיו, אשלם אחרי שאבא יצא מאשפוז"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ooooooooooooooooooooooo: «לא אשלם עכשיו, אשלם אחרי הכימותרפיה» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_sensitive_deferral_not_dispute(text):
    d = _d(text)
    assert d.intent != Intent.DISPUTE, (d.intent, d.tags)


def test_control_fixed():
    assert _d("לא אשלם עכשיו, אשלם אחרי הניתוח").intent != Intent.DISPUTE


def test_control_dispute():
    assert _d("לא אשלם עכשיו, אשלם אחרי מותי").intent == Intent.DISPUTE
