"""מבקר 875 · mmmmmmmmmmmmmmmmmmmmmmm 🔴: «לא אשלם עכשיו, אשלם אחרי <אירוע-חיים>» ⇒ DISPUTE (גם רגיש/מילואים).

תיקון 874 (e4f5d93c): «לא אשלם עכשיו, אשלם אחרי המשכורת / החגים / פסח / פורים» ⇒ PROMISE vague_date (תקין). אבל
אירוע-חיים שלא ברשימת המועדים-העמומים ⇒ DISPUTE 🔴 «חולק/ת על החוב»: «אחרי הלידה» / «אחרי הניתוח» (תג sensitive!) /
«אחרי המילואים» (תג reservist!) / «כשאמצא עבודה» / «אחרי החתונה» / «כשאצא מבית החולים». דווקא לקוחות במצוקה — שמבקשים
דחייה ומבטיחים — מסומנים כמתכחשים לחוב.
בקרות: «לא אשלם עכשיו, אשלם אחרי החגים» ⇒ PROMISE; «לא אשלם לך בכלל» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["לא אשלם עכשיו, אשלם אחרי הלידה", "לא אשלם עכשיו, אשלם אחרי הניתוח",
         "לא אשלם עכשיו, אשלם אחרי המילואים", "לא אשלם עכשיו, אשלם כשאמצא עבודה"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="mmmmmmmmmmmmmmmmmmmmmmm: «לא אשלם עכשיו, אשלם אחרי הלידה» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_life_event_deferral_not_dispute(text):
    d = _d(text)
    assert d.intent != Intent.DISPUTE, (d.intent, d.tags)


def test_control_promise():
    assert _d("לא אשלם עכשיו, אשלם אחרי החגים").intent == Intent.PROMISE


def test_control_dispute():
    assert _d("לא אשלם לך בכלל").intent == Intent.DISPUTE
