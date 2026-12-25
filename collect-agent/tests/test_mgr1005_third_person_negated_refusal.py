"""מנהל 1005 · מבקר 821 (JJJJJJJJJJJJJJJJJJJJJJ 🟠): הכחשת-סירוב בגוף שלישי + הבטחה עם מועד ⇒ PROMISE עם המועד.

היה: «She didn't refuse to pay, she'll pay Friday» ⇒ DISPUTE; «היא לא סירבה לשלם, היא תשלם ביום שישי» ⇒ UNKNOWN —
המועד אבד. המסלול צר: רק כשהשאר לבדו הוא הבטחה עם מועד; כל השאר נשאר כמו שהיה.
"""
import pytest

from app.conversation import THIRD_NEGATED_REFUSAL_TAG_1005, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


FIXED = [
    ("She didn't refuse to pay, she'll pay Friday", "2026-11-13"),
    ("My wife didn't refuse to pay, she'll pay Friday", "2026-11-13"),
    ("he never said he won't pay, he'll pay Friday", "2026-11-13"),
    ("היא לא סירבה לשלם, היא תשלם ביום שישי", "2026-11-13"),
    ("אשתי לא אמרה שלא תשלם, היא תשלם ביום שישי", "2026-11-13"),
    ("הוא לא סירב לשלם, הוא ישלם מחר", "2026-11-09"),
    ("בעלי לא מסרב לשלם, הוא ישלם ביום שישי", "2026-11-13"),
    ("היא לא סירבה לשלם אבל היא תשלם ביום שישי", "2026-11-13"),
]


@pytest.mark.parametrize("text,date", FIXED)
def test_third_person_negated_refusal_is_promise_with_date(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (d.intent, d.tags)
    assert str(d.promise_date) == date
    assert THIRD_NEGATED_REFUSAL_TAG_1005 in d.tags


UNCHANGED_DISPUTE = [
    "She didn't refuse to pay",
    "She didn't refuse to pay, she'll pay Friday but the invoice is wrong",
    "She didn't refuse to pay, the invoice is wrong",
    "She didn't refuse to pay, she won't pay",
    "he never said he won't pay, he'll pay if you fix the invoice",
    "She didn't refuse to pay, she'll pay Friday?",
    "She didn't refuse to pay, she'll pay",
    "היא לא סירבה לשלם, החשבונית שגויה",
]


@pytest.mark.parametrize("text", UNCHANGED_DISPUTE)
def test_locked_still_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)
    assert d.promise_date is None
    assert THIRD_NEGATED_REFUSAL_TAG_1005 not in d.tags


@pytest.mark.parametrize("text", ["היא לא סירבה לשלם", "היא לא סירבה לשלם, היא תשלם אם תתקנו את החשבונית"])
def test_locked_still_unknown(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN and d.promise_date is None
    assert THIRD_NEGATED_REFUSAL_TAG_1005 not in d.tags


def test_lawyer_subject_stays_legal():
    d = _d("my lawyer never said he won't pay, he'll pay Friday")
    assert d.intent is Intent.LEGAL


@pytest.mark.parametrize("text", ["she'll pay Friday", "she never refused to pay, she'll pay Friday",
                                  "I didn't refuse to pay, I'll pay Friday", "לא סירבתי לשלם, אשלם ביום שישי"])
def test_controls_untouched_by_new_gate(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-13"
    assert THIRD_NEGATED_REFUSAL_TAG_1005 not in d.tags
