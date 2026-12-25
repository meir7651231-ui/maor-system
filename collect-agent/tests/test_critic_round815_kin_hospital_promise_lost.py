"""מבקר 815 · DDDDDDDDDDDDDDDDDDDDDD 🟠: שארית ec3d88c3 (מנהל 995) — קרוב מאושפז/חולה + הבטחה ⇒ ההבטחה אבדה.

995 תיקן דמנציה/בית-אבות/סרטן של קרוב + הבטחה בפסיק או «אבל» ⇒ PROMISE 13.11. אבל אשפוז/מחלה כללית לא נכללו:
«my husband is in the hospital, I'll pay Friday» / «…but I'll pay Friday» / «בעלי מאושפז אבל אשלם ביום שישי» /
«הבן שלי חולה, אשלם ביום שישי» ⇒ CANT_PAY + השהיה 30 יום (עד 8.12); והחיבור «ו/and» גם לסרטן — «my dad has cancer
and I'll pay Friday» / «אבא שלי חולה בסרטן ואשלם ביום שישי» ⇒ CANT_PAY. קיים לפני 995 (משפחת 813).
בקרות: «my mother has cancer but I'll pay Friday» ⇒ 13.11; «my son is sick, I'll pay Friday» ⇒ 13.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

# מנהל 997: החלק של «and / ו» נסגר (ראו test_and_connector_closed_997). אשפוז / «חולה» בלי פירוט של קרוב/ה + הבטחה
# נשארים xfail — סותרים נעילה ישנה (מבקר 18) וממתינים להכרעה (שארית 995 (א): מאיר / משפט).
CASES = ["my husband is in the hospital, I'll pay Friday", "בעלי מאושפז אבל אשלם ביום שישי",
         "הבן שלי חולה, אשלם ביום שישי"]
AND_CASES_997 = ["my dad has cancer and I'll pay Friday", "אבא שלי חולה בסרטן ואשלם ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDDDDDDDD: אשפוז / «חולה» של קרוב + הבטחה — ממתין להכרעה (995 א)")
@pytest.mark.parametrize("text", CASES)
def test_kin_hospital_promise_keeps_date(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-13", (d.intent, d.promise_date, d.pause_until)


@pytest.mark.parametrize("text", AND_CASES_997)
def test_and_connector_closed_997(text):
    assert str(_d(text).promise_date) == "2026-11-13"


@pytest.mark.parametrize("text", ["my mother has cancer but I'll pay Friday", "my son is sick, I'll pay Friday"])
def test_control_promise_kept(text):
    assert str(_d(text).promise_date) == "2026-11-13"


def test_control_sensitive():
    assert "sensitive" in _d("my husband is in the hospital").tags
