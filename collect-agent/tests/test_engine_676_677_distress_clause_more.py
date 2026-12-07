"""גבי מנוע · BACKLOG מנהל 676 🟡 + מנהל 677 🟡 — פסוקית מצוקה בהודעה מעורבת.

באגים: «אני במצוקה לכן הסר» ⇒ הסרה בלבד (בלי כרטיס דחוף; «לכן» לא סגר פסוקית) · «אשלם מחר כי אני במצוקה» (בלי פסיק)
⇒ הבטחה בלבד · «I'm in distress» — **אפילו לבד** ⇒ unknown, וכפסוקית («…, but I'll pay») ⇒ הבטחה בלבד.
בקרות: שלילה («לא במצוקה», «not in distress», «לא כי אני במצוקה»), שאלה, «financial distress» (קושי כלכלי, לא מצוקה).
"""
import pytest

from app.conversation import Intent, detect

POS = [
    "אני במצוקה לכן הסר",
    "אני במצוקה ולכן אשלם רק בחודש הבא",
    "אנחנו נמצאים במצוקה לכן הסירו",
    "אשלם מחר כי אני במצוקה",
    "אשלם רק בחודש הבא כי אנחנו במצוקה",
    "I'm in distress",
    "I am in distress",
    "I'm in distress but I'll pay",
    "I'll pay tomorrow, I'm in distress",
    "we're in real distress, will pay next week",
    "hi, I'm in distress please help",
]
NEG = [
    "אני לא במצוקה לכן אשלם מחר",
    "מי אמר שאני במצוקה לכן תפסיקו",
    "לא כי אני במצוקה, פשוט שכחתי",
    'אשלם מחר כי אני בחו"ל',
    "I'm not in distress, I'll pay friday",
    "am I in distress?",
    "I'm in financial distress",
    "the company is in financial distress",
]


@pytest.mark.parametrize("t", POS)
def test_distress_clause_detected(t):
    assert Intent.DISTRESS in detect(t)


@pytest.mark.parametrize("t", NEG)
def test_controls_not_distress(t):
    assert Intent.DISTRESS not in detect(t)


@pytest.mark.parametrize("t,other", [("אני במצוקה לכן הסר", Intent.OPT_OUT),
                                     ("I'm in distress but I'll pay", Intent.PROMISE)])
def test_other_intent_kept(t, other):
    assert other in detect(t)
