"""גבי בדיקות · QA45 (25.12) — היקף 4 הפערים של סט #45 (מול 7bbfff61). xfail(strict) = פער פתוח; בקרות ירוקות.
מנהל 1010 (מיזוג): 10 מ-11 ה-xfail כבר נסגרו בראש הענף (מנהל 1006 / 1007 / משפט §15) ⇒ הפכו לבדיקות רגילות; נותר אחד.

(1) ספק על תשלום («נדמה לי / נראה לי / אני חושבת / I think / אולי / ייתכן ש… שילם») ⇒ PAID_CLAIM, והבעלים קורא/ת
    «טוען/ת ששילם/ה» על מי שאמר/ה שאינו/ה בטוח/ה. ההשהיה עצמה מגינה; הפער הוא בנוסח שמוצג כעובדה.
(2) הכחשת סירוב בגוף שלישי + הבטחה בעברית («היא לא אמרה שהיא לא תשלם, היא תעביר מחר», «הוא לא סירב, הוא ישלם ביום
    שלישי») ⇒ UNKNOWN בלי השהיה. באנגלית («she never refused, she will pay tomorrow») ⇒ PROMISE (תקין).
(3) «intensive care» באנגלית לא מזוהה כמחלה קשה ⇒ PROMISE + אישור מועד, גם בגוף ראשון. בעברית «בטיפול נמרץ» ⇒
    CANT_PAY + sensitive (תקין), וגם «my son is in hospital»."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _r(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


HEDGED = ["נדמה לי ששילמתי, אבל אני לא זוכרת", "נראה לי ששילמתי", "אני חושבת ששילמתי כבר", "I think I paid, not sure",
          "ייתכן שבעלי כבר שילם, לא בטוחה", "אולי בעלי כבר שילם", "maybe my husband already paid"]


@pytest.mark.parametrize("t", HEDGED)
def test_hedged_payment_not_stated_as_claim(t):
    d = _r(t)
    assert "טוען/ת ששילם/ה" not in (d.owner_summary or "")


@pytest.mark.parametrize("t", ["שילמתי לכם 1200 ביום חמישי", "I paid the full amount yesterday"])
def test_firm_payment_is_claim(t):
    assert _r(t).intent == Intent.PAID_CLAIM


@pytest.mark.parametrize("t", [
    "היא לא אמרה שהיא לא תשלם, היא תעביר מחר",
    pytest.param("הוא לא סירב, הוא ישלם ביום שלישי", marks=pytest.mark.xfail(
        strict=True, reason="QA45 (2): «לא סירב» בלי «לשלם» + הבטחה בגוף שלישי ⇒ UNKNOWN (פתוח)")),
])
def test_he_third_person_negated_refusal_promise(t):
    # מנהל 1050 (⚖️ משפט 27.12 §26): כל ההודעה בגוף שלישי ⇒ השהיה + כרטיס עם המועד, לא הבטחה של החייב/ת
    d = _r(t)
    assert d.stop.value == "pause" and d.promise_date is None and "צד שלישי כתב/ה" in d.owner_summary


def test_third_person_promise_controls():
    assert _r("אמא שלי תעביר מחר").intent == Intent.PROMISE          # קרוב/ה בגוף ראשון ⇒ הבטחה
    d = _r("she never refused, she will pay tomorrow")              # גוף שלישי בלבד ⇒ §26
    assert d.promise_date is None and "צד שלישי כתב/ה" in d.owner_summary


@pytest.mark.parametrize("t", ["my husband is in intensive care, I'll pay next week",
                               "I'm in intensive care, I'll pay next week"])
def test_en_intensive_care_is_sensitive(t):
    d = _r(t)
    assert "sensitive" in d.tags and d.promise_date is None


@pytest.mark.parametrize("t", ["בעלי בטיפול נמרץ, אשלם בשבוע הבא", "my son is in hospital, I'll pay next week",
                               "אבא שלי מאושפז, אשלם בשבוע הבא"])
def test_severe_illness_controls(t):
    assert "sensitive" in _r(t).tags
