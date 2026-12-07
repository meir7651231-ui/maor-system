"""גבי מנוע · BACKLOG מנהל 677 🟠.

באג: «אם אשלם מחר, תפסיקו?» (שאלה מותנית בתשלום) ⇒ opt_out ⇒ הסרה **לצמיתות** של לקוחה שבעצם מבטיחה לשלם.
תיקון: תנאי-תשלום של הלקוח עצמו + בקשת עצירה אחריו, בלי מילת תמידיות/הסרה ⇒ הבטחה בלבד.
כלל הלולאה (צמצום כוונה מגינה): בקשות הסרה אמיתיות — כולל «אם אפשר, תפסיקו» — עדיין נתפסות.
"""
import pytest

from app.conversation import Intent, detect

COND_QUESTION = [
    "אם אשלם מחר, תפסיקו?",
    "אם אשלם מחר, תפסיקו",
    "אם אשלם תפסיקו לשלוח?",
    "כשאעביר את הכסף תפסיקו לשלוח?",
    "אחרי שאסדיר את החוב תפסיקו?",
]
REAL_OPTOUT = [
    "תפסיקו",
    "תפסיקו לשלוח לי",
    "אם אפשר, תפסיקו לשלוח לי",
    "אם אשלם מחר, תסירו אותי מהרשימה",
    "אם אשלם מחר תפסיקו להטריד אותי?",
    "אם אשלם מחר, תפסיקו. ובכלל תסירו אותי",
    "אשלם מחר, תפסיקו",
    "אם אשלם, תפסיקו לשלוח לי לעולם",
]


@pytest.mark.parametrize("t", COND_QUESTION)
def test_pay_conditional_stop_is_promise_not_optout(t):
    got = detect(t)
    assert Intent.OPT_OUT not in got
    assert Intent.PROMISE in got


@pytest.mark.parametrize("t", REAL_OPTOUT)
def test_real_optout_still_caught(t):
    assert Intent.OPT_OUT in detect(t)
