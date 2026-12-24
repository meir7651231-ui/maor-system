"""מנהל 979 · שארית 976 (א)+(ב) 🟠: תנאי על הסכום בתוך מחלוקת + תנאי בגוף שלישי שתלוי בצד של העסק.

(א) היה: «אשלם ביום חמישי רק אם תתקנו את הסכום» ⇒ מחלוקת (נעצר, מגיע לבעלים) — אבל הכרטיס אמר רק «חולק/ת על החוב»,
    בלי התנאי ובלי המועד שהלקוח/ה נקב/ה. עכשיו: אותו מסלול (מחלוקת, דחוף, השהיה) + `conditional_promise` + התנאי והמועד.
(ב) היה: «אשלם מחר כשהטכנאי יסיים», «I'll pay Friday once the technician comes back» ⇒ הבטחה רגילה עם מועד
    («רשמנו שהתשלום צפוי…»), והתזכורות חזרו במועד אף שהעסק לא עשה את חלקו. עכשיו: כמו 976 — כרטיס עם התנאי, בלי מועד.
ננעל שלא השתנה: תנאי שתלוי בלקוח/ה (משכורת, בנק, לקוח שלי, «הטכנאי שלי»), «אחרי העבודה», מחלוקת בלי הבטחה.
"""
import pathlib

import pytest

from app.conversation import Escalation, Intent, State, Stop, respond
from evals.harness import build_ctx

DISPUTE_WITH_CONDITION = [
    "אשלם ביום חמישי רק אם תתקנו את הסכום",
    "אשלם מחר בתנאי שתתקנו את הסכום",
    "אשלם מחר אם תתקנו את הסכום",
    "אשלם ברגע שהמשלוח יגיע",
    "I'll pay as soon as the delivery arrives",
]

THIRD_PARTY_CONDITION = [
    "אשלם כשהטכנאי יסיים",
    "אשלם מחר כשהטכנאי יסיים",
    "אשלם ביום חמישי אחרי שהטכנאי יגיע",
    "אשלם מחר בתנאי שהמתקין יחזור לתקן",
    "אשלם מחר אם המוצר יגיע",
    "אשלם מחר אחרי שהעבודה תסתיים",
    "I'll pay once the technician comes back",
    "I'll pay Friday once the technician comes back",
    "I'll pay tomorrow after the installer finishes",
    "I'll pay Friday when the goods arrive",
    "I'll pay Friday when the job is done",
]

UNCHANGED_WITH_DATE = [
    "אשלם מחר",
    "אשלם מחר כשהמשכורת תיכנס",
    "אשלם מחר אחרי שהבנק יאשר",
    "אשלם מחר כשהטכנאי שלי יסיים",
    "I'll pay Friday once my salary comes in",
    "I'll pay tomorrow after work",
]

UNCHANGED_NO_DATE = [
    "אשלם כשהמשכורת תיכנס",
    "אשלם אחרי העבודה",
    "אשלם כשהלקוח שלי ישלם לי",
    "I'll pay once my client pays me",
    "I'll pay when the check clears",
    "I'll pay when my technician finishes",
]

DISPUTE_NO_PROMISE = ["הסכום לא נכון", "הטכנאי לא הגיע", "לא אשלם עד שהטכנאי יגיע"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", DISPUTE_WITH_CONDITION)
def test_dispute_keeps_route_and_shows_condition(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE
    assert d.escalate is Escalation.URGENT
    assert d.stop is Stop.PAUSE and d.next_state is State.AWAITING_OWNER
    assert d.promise_date is None and d.requested_date is None
    assert "conditional_promise" in d.tags
    assert "חולק/ת" in d.owner_summary and "בתנאי" in d.owner_summary
    assert any("התנה" in a for a in d.owner_actions)
    assert not d.auto_send


def test_dispute_card_has_stated_date_and_condition_with_final_letters():
    d = _d("אשלם ביום חמישי רק אם תתקנו את הסכום")
    plain = _d("אשלם ביום חמישי")
    assert plain.promise_date.strftime("%d/%m/%Y") in d.owner_summary
    assert "«רק אם תתקנו את הסכום»" in d.owner_summary  # לא «רק אמ … הסכומ»


@pytest.mark.parametrize("text", THIRD_PARTY_CONDITION)
def test_third_party_condition_goes_to_owner(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert "conditional_promise" in d.tags
    assert d.promise_date is None and d.requested_date is None
    assert d.stop is Stop.PAUSE and d.pause_until is None
    assert d.next_state is State.AWAITING_OWNER
    assert d.escalate is not Escalation.NONE
    assert not d.auto_send
    assert d.reply and "צפוי" not in d.reply and "רשמנו" not in d.reply


def test_third_party_card_quotes_condition_and_date():
    d = _d("אשלם מחר כשהטכנאי יסיים")
    plain = _d("אשלם מחר")
    assert plain.promise_date.strftime("%d/%m/%Y") in d.owner_summary
    assert "«כשהטכנאי יסיים»" in d.owner_summary
    en = _d("I'll pay Friday once the technician comes back")
    assert "once the technician comes back" in en.owner_summary


@pytest.mark.parametrize("text", UNCHANGED_WITH_DATE)
def test_client_side_condition_stays_plain_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert "conditional_promise" not in d.tags
    assert d.promise_date is not None


@pytest.mark.parametrize("text", UNCHANGED_NO_DATE)
def test_client_side_condition_without_date_still_asks_for_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert "conditional_promise" not in d.tags
    assert d.next_state is State.AWAITING_DATE


@pytest.mark.parametrize("text", DISPUTE_NO_PROMISE)
def test_dispute_without_own_promise_not_tagged(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE
    assert "conditional_promise" not in d.tags


def test_source_guard_dispute_branch_never_touches_route():
    """הגנת-מקור: ענף 979 במחלוקת רק מוסיף לכרטיס — לא משנה תשובה / מצב / הסלמה."""
    src = pathlib.Path(__file__).resolve().parents[1].joinpath("app", "conversation.py").read_text(encoding="utf-8")
    start = src.index("    if _cond_979:")
    body = src[start:src.index("\n\n", start)]
    assert "tags.append(\"conditional_promise\")" in body
    for forbidden in ("reply =", "state =", "bump(", "primary =", "promise_date ="):
        assert forbidden not in body


@pytest.mark.xfail(strict=True, reason="שארית 979 (א): פועל לפני השם — «כשיגיע הטכנאי»")
def test_residual_verb_before_noun():
    assert "conditional_promise" in _d("אשלם מחר כשיגיע הטכנאי").tags


@pytest.mark.xfail(strict=True, reason="שארית 979 (ב): «העבודה שלכם / your work» בלי פועל סיום מהרשימה")
def test_residual_work_without_listed_completion_verb():
    assert "conditional_promise" in _d("אשלם מחר אחרי שתגמר העבודה אצלי").tags
