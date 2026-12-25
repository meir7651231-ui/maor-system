"""מנהל 998 (מבקר 816 · EEEEEEEEEEEEEEEEEEEEEE 🟠): הכחשת סירוב — «I never said I won't pay, …» —
נקראה DISPUTE (התרעת שווא + השהיה). עכשיו מסווגים לפי שאר ההודעה; מחלוקת אמיתית בשאר ההודעה נשארת מחלוקת.
"""
import pytest

from app.conversation import NEGATED_REFUSAL_TAG_998, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,intent", [
    ("I'd never refuse to pay, I'll pay Friday", Intent.PROMISE),
    ("We never said we won't pay you. We'll pay on Sunday", Intent.PROMISE),
    ("לא אמרתי שלא אשלם, תן לי עד יום שישי", Intent.PROMISE),
    ("לא אמרתי שלא אשלם, אשלם ביום ראשון", Intent.PROMISE),
    ("I never said I won't pay, I paid yesterday", Intent.PAID_CLAIM),
    ("I'm not saying I won't pay but I lost my job", Intent.CANT_PAY),
    ("לא אמרתי שלא אשלם אבל אין לי כסף עכשיו", Intent.CANT_PAY),
    ("I'm not saying I won't pay", Intent.UNKNOWN),
    ("I didn't say I won't pay", Intent.UNKNOWN),
    ("I would never refuse to pay you", Intent.UNKNOWN),
    ("לא אמרתי שלא אשלם", Intent.UNKNOWN),
    ("I don't refuse to pay but I can't right now", Intent.UNKNOWN),
    ("listen, I didn't say I won't pay, I need two more weeks", Intent.PROMISE),   # מנהל 999: המועד נרשם
    ("I never said I won't pay, I'd never refuse to pay", Intent.UNKNOWN),
])
def test_negated_refusal_reads_the_rest(text, intent):
    d = _d(text)
    assert d.intent is intent, (d.intent, d.tags)
    assert NEGATED_REFUSAL_TAG_998 in d.tags
    assert Intent.DISPUTE not in d.secondary


def test_promise_date_kept_and_full_text_on_card():
    d = _d("לא אמרתי שלא אשלם, תן לי עד יום שישי")
    assert d.promise_date is not None and d.stop is not Stop.PERMANENT
    assert "לא אמרתי" in d.owner_summary


@pytest.mark.parametrize("text", [
    "I never said I won't pay, but the invoice is wrong",
    "לא אמרתי שלא אשלם, אבל החשבונית שגויה",
    "I never said I won't pay. I won't pay.",
    "I'm not saying I won't pay, I'm saying I don't owe this",
    "לא אמרתי שאני מסרב לשלם, אני לא חייב לכם כלום",
    "I'd never refuse to pay if the invoice were correct",
    "לא אמרתי שלא אשלם, אם תתקנו את החשבונית",
    "I never refuse to pay",
    "she never said she won't pay",
    "I never said I won't pay late",
    "I refuse to pay", "I won't pay", "I will never pay", "לא אשלם בכלל",
])
def test_still_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (d.intent, d.tags)
    assert NEGATED_REFUSAL_TAG_998 not in d.tags


@pytest.mark.parametrize("text,intent", [
    ("I never said I won't pay, stop texting me", Intent.OPT_OUT),
    ("I never said I won't pay, I want to kill myself", Intent.DISTRESS),
    ("I never said I would pay", Intent.UNKNOWN),
    ("I'm not refusing to pay", Intent.UNKNOWN),
])
def test_unchanged_by_998(text, intent):
    d = _d(text)
    assert d.intent is intent, (d.intent, d.tags)
    assert NEGATED_REFUSAL_TAG_998 not in d.tags
