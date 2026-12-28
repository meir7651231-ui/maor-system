"""מנהל 1003 · שארית 1002 (א) 🟠 · ⚖️ משפט 25.12 §13 חידוד 2: עוד מחלה קשה מפורשת + מועד ⇒ ההגנה מנצחת.

לפני התיקון «חליתי קשה, אשלם מחר», «אני מושתלת כליה, אשלם מחר», «I have MS, I'll pay Friday», «I have heart problems…»,
«I'm not well at all…» ⇒ PROMISE עם מועד (תזכורת ביום ש«הובטח»), ולבדם ⇒ «לא ברור» בלי השהיה.
עכשיו (`_SEVERE_ILL_1003`): CANT_PAY + רגיש + דחוף + השהיה, בלי אישור מועד. «חליתי» / «not well» לבדם נשארים הבטחה.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "חליתי קשה, אשלם מחר", "אני מושתלת כליה, אשלם מחר", "יש לי טרשת נפוצה, אשלם ביום שישי",
    "יש לי בעיות לב, אשלם מחר", "אבא שלי חלה קשה, אשלם מחר", "עברתי השתלת כליה, אשלם בשבוע הבא",
    "I have MS, I'll pay Friday", "I have heart problems, I'll pay Friday", "I'm not well at all, I'll pay Friday",
    "my husband has Parkinson's, I'll pay Friday", "I'm waiting for a kidney transplant, I'll pay Friday",
    "I was diagnosed with MS, I'll pay Friday",
])
def test_more_severe_illness_with_date_protection_wins(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.promise_date is None and "sensitive" in d.tags, (d.intent, d.tags)
    assert d.stop == Stop.PAUSE and d.escalate == Escalation.URGENT and not d.auto_send
    assert "רשמנו" not in (d.reply or "")          # §13 חידוד 1: בלי מענה שמאשר מועד


@pytest.mark.parametrize("text", ["יש לי מחלת לב", "I have MS", "she is not doing well at all", "אני מושתל"])
def test_more_severe_illness_alone_is_sensitive_pause(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and "sensitive" in d.tags and d.stop == Stop.PAUSE and not d.auto_send


@pytest.mark.parametrize("text,date", [
    ("חליתי, אשלם מחר", "2026-11-09"), ("I'm not well, I'll pay Friday", "2026-11-13"),
    ("אני לא מרגיש טוב, אשלם מחר", "2026-11-09"),
    ("I spoke with Ms Levi, I'll pay Friday", "2026-11-13"),
    ("business is not doing well at all, I'll pay Friday", "2026-11-13"),
    ("I got MS Office, I'll pay Friday", "2026-11-13"),
    ("יש לי בעיה בחשבון, אשלם מחר", "2026-11-09"), ("הבעיה היא לא בלב העניין, אשלם מחר", "2026-11-09"),
])
def test_general_and_lookalikes_still_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date and "sensitive" not in d.tags


def test_ms_title_is_not_illness_and_debtor_surname_is_third_person():
    """«Ms.» אינו MS (מחלה). מנהל 1053 (משפט §24 + §26): תואר + שם משפחת החייבת + «will pay» + מועד ⇒ צד שלישי כתב/ה —
    השהיה עד הכרעת בעל העסק, לא «התחייב/ה» (הבדיקה נעלה עד 1053 PROMISE ל-13.11)."""
    d = _d("Ms. Cohen will pay Friday")
    assert "sensitive" not in d.tags and d.intent is Intent.UNKNOWN and d.stop == Stop.PAUSE
    assert "third_person_promise" in d.tags and "13.11" in d.owner_summary and d.reply is None


def test_stronger_intents_still_win():
    assert _d("I have heart problems, I won't pay").intent is Intent.DISPUTE
    d = _d("יש לי טרשת נפוצה, תפסיקו לשלוח")
    assert d.intent is Intent.OPT_OUT and d.stop == Stop.PERMANENT
