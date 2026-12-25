"""מבקר 815 · DDDDDDDDDDDDDDDDDDDDDD 🟠: שארית ec3d88c3 (מנהל 995) — קרוב מאושפז/חולה + הבטחה ⇒ ההבטחה אבדה.

995 תיקן דמנציה/בית-אבות/סרטן של קרוב + הבטחה בפסיק או «אבל» ⇒ PROMISE 13.11. אבל אשפוז/מחלה כללית לא נכללו:
«my husband is in the hospital, I'll pay Friday» / «…but I'll pay Friday» / «בעלי מאושפז אבל אשלם ביום שישי» /
«הבן שלי חולה, אשלם ביום שישי» ⇒ CANT_PAY + השהיה 30 יום (עד 8.12); והחיבור «ו/and» גם לסרטן — «my dad has cancer
and I'll pay Friday» / «אבא שלי חולה בסרטן ואשלם ביום שישי» ⇒ CANT_PAY. קיים לפני 995 (משפחת 813).
בקרות: «my mother has cancer but I'll pay Friday» ⇒ 13.11; «my son is sick, I'll pay Friday» ⇒ 13.11.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

# מנהל 997: החלק של «and / ו» נסגר (ראו test_and_connector_closed_997). אשפוז / «חולה» בלי פירוט של קרוב/ה + הבטחה
# הכרעת ראש-הצוות 25.12 (גבי מנוע): אשפוז / בית חולים ⇒ ההגנה מנצחת (רגיש + השהיה + כרטיס; המועד רק נכתב בכרטיס);
# «חולה» כללי בלי אשפוז + הבטחה מפורשת עם מועד ⇒ נרשם מועד.
HOSPITAL = ["my husband is in the hospital, I'll pay Friday", "בעלי מאושפז אבל אשלם ביום שישי",
            "בעלי מאושפז, אשלם ביום שישי"]
SICK = ["הבן שלי חולה, אשלם ביום שישי", "אני חולה, אשלם ביום שישי", "הבת שלי חולה אבל אשלם ביום שישי"]
AND_CASES_997 = ["my dad has cancer and I'll pay Friday", "אבא שלי חולה בסרטן ואשלם ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", HOSPITAL)
def test_hospital_protection_wins(text):
    d = _d(text)
    assert "sensitive" in d.tags and d.stop is Stop.PAUSE and d.promise_date is None, (d.intent, d.promise_date)
    assert "13.11" in d.owner_summary   # המועד שנאמר מופיע בכרטיס


@pytest.mark.parametrize("text", SICK)
def test_generic_sick_promise_keeps_date(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-13", (d.intent, d.promise_date, d.pause_until)


SICK_CTL = ["הבן שלי חולה", "הבן שלי חולה, הוא ישלם ביום שישי", "הבן שלי חולה, אולי אשלם ביום שישי",
            "אבא שלי נפטר, אשלם ביום שישי"]


@pytest.mark.parametrize("text", SICK_CTL)
def test_sick_controls_stay_sensitive(text):
    d = _d(text)
    assert "sensitive" in d.tags and d.promise_date is None


@pytest.mark.parametrize("text", AND_CASES_997)
def test_and_connector_closed_997(text):
    assert str(_d(text).promise_date) == "2026-11-13"


@pytest.mark.parametrize("text", ["my mother has cancer but I'll pay Friday", "my son is sick, I'll pay Friday"])
def test_control_promise_kept(text):
    assert str(_d(text).promise_date) == "2026-11-13"


def test_control_sensitive():
    assert "sensitive" in _d("my husband is in the hospital").tags
