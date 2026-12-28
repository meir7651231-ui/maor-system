"""מנהל 1069 · מבקר 877 🔴: «לא אשלם עכשיו, אשלם אחרי הכימותרפיה / ההלוויה» ⇒ היה «🔴 חולק/ת על החוב» (עם תג sensitive).

1068 קיבל רק אירועי-חיים מרשימה סגורה. עכשיו: כשההמשך לבדו כבר נקרא «מצב רגיש» / «מילואים» עם השהיה — מתקבלת הקריאה
הזו גם בלי הרשימה. לקוח באבל / בטיפול רפואי לא מסומן כמתכחש לחוב. הבקרות: מה שנשאר מחלוקת.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "לא אשלם עכשיו, אשלם אחרי הכימותרפיה", "לא אשלם עכשיו, אשלם אחרי ההלוויה",
    "לא אשלם עכשיו, אשלם כשאחזור מהשבעה", "לא אשלם עכשיו, אשלם אחרי שאבא יצא מאשפוז",
    "לא אשלם היום, אשלם אחרי הכימותרפיה",
])
def test_sensitive_continuation_is_hardship_pause(text):
    d = _d(text)
    assert d.intent == Intent.CANT_PAY, (d.intent, d.tags)
    assert {"sensitive", "reservist"} & set(d.tags)
    assert d.stop is Stop.PAUSE


@pytest.mark.parametrize("text", [
    "לא אשלם עכשיו, אשלם אחרי מותי",
    "לא אשלם עכשיו, אשלם אחרי המשפט",
    "לא אשלם עכשיו, אשלם אחרי שאקבל את הסחורה",
    "לא אשלם לכם, אשלם אחרי הכימותרפיה",               # בלי מועד בפסוקית שנשללה
    "לא אשלם עכשיו, אשלם אחרי הכימותרפיה, החשבון שגוי",
])
def test_still_dispute(text):
    assert _d(text).intent == Intent.DISPUTE
