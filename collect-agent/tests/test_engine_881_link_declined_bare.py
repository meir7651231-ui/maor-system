"""גבי מנוע 28.12 · מבקר 881 (המימוש: מנהל 1074; כאן בקרות-קצה) · עיצוב («אשלם מחר, בלי קישור בבקשה» = סירוב לקישור)."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["damn, the link is not working", "oh no, the link is not working",
                                  "אוף הקישור לא עובד", "אוף, הקישור לא עובד"])
def test_881_interjection_then_broken_link(text):
    d = _d(text)
    assert "payment_failed" in d.tags and d.intent is Intent.HOW_TO_PAY


def test_881_abuse_not_softened():
    assert _d("damn you, the link is not working").intent is Intent.ABUSIVE


def test_881_bare_interjection_untouched():
    assert _d("ugh").intent is Intent.UNKNOWN


@pytest.mark.parametrize("text", ["אשלם מחר, בלי קישור בבקשה", "אשלם מחר בלי קישור",
                                  "I'll pay tomorrow, no link please", "I'll pay tomorrow without the link, thanks"])
def test_design_bare_link_decline(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "link_declined" in d.tags and "https://" not in (d.reply or "")


@pytest.mark.parametrize("text", ["הגיעה הודעה בלי קישור, אשלם מחר", "I got the SMS, no link please",
                                  "בלי קישור אני לא יכול לשלם", "אשלם מחר"])
def test_design_missing_link_complaint_not_decline(text):
    assert "link_declined" not in _d(text).tags
