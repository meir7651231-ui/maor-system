"""מנהל 820 — סגירת מבקר 610 (GGGGGGGGGGGGGG): תלונה שבה ההודעות עצמן הן הנושא ⇒ השהיה + כרטיס, לא רק כרטיס.

שלוש הרכבות ב-`app/conversation.py` (`_SOFT_NO_CONTACT_610` / `_610_HE`): [נמאס / די] + [הודעות] · [הודעות] +
[תואר מטרד] · [הצפה] + [אותי]. הבקרות השליליות נועלות שהנושא חייב להיות הודעה, ושלילה לא נתפסת.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

VARIANTS = [
    "I am so tired of getting these reminders", "I've had enough of your texts",
    "the reminders are getting ridiculous",
    "you are bombarding me with messages", "these daily messages are driving me crazy",
    "sick and tired of you texting me",
    "כל ההודעות האלה ממש מעצבנות", "אתם מפציצים אותי בסמסים", "התזכורות כבר מוגזמות",
]
CLEAN = [
    "I'm tired of your excuses", "the amount is ridiculous", "your messages are not annoying, thanks",
    "ההודעות שלכם לא מציקות לי", "is one reminder enough with the invoice?", "I didn't get your messages",
    "לא קיבלתי את ההודעות שלכם", "ההודעות שלכם לא מגיעות", "can you send the reminders by email?",
    "I'm sick of my bank",
    "תודה על התזכורות", "the messages are fine", "שלחתם לי הודעות על חוב אחר",
    "I'm fed up with this invoice, it's wrong",
    "your message is unclear", "the reminders are helpful", "כמה אני חייבת?",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", VARIANTS)
def test_complaint_about_messages_pauses_with_card(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE, (d.intent, d.stop, d.tags)
    assert "soft_no_contact" in d.tags
    assert d.pause_until is None


@pytest.mark.parametrize("text", CLEAN)
def test_not_swallowed(text):
    d = _d(text)
    assert "soft_no_contact" not in d.tags, (d.intent, d.stop, d.tags)


def test_end_to_end_paused_not_opted_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "the reminders are getting ridiculous")
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert row["paused_reason"] and not row["opted_out"], dict(row)
