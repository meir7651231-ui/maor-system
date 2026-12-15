"""מנהל 819 (סוגר מבקר 608 · EEEEEEEEEEEEEE): «אל תפנו אליי» בהווה / כתלונה / כבקשה מנומסת ⇒ השהיה + כרטיס, כמו ניסוחי
606. וריאנטים שמחוץ לרשימת המבקר, ובקרות שליליות: אי-נוחות מתשלום / מחיר, פנייה לצד שלישי, בקשה ליצור קשר — לא נבלעים.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

VARIANTS = ["מציק לי שאתם כותבים לי", "לא נוח לי כשאתם מתקשרים אליי", "ממש מפריע לי שאתם כל הזמן שולחים לי הודעות",
            "אני לא אוהב שפונים אליי", "לא נעים לי שאני מקבלת הודעות", "מעדיפה אם לא הייתם כותבים לי",
            "מטריד אותי שאתם מתקשרים אליי", "I really don't like it when you text me",
            "I do not enjoy getting your reminders", "I'm not happy about being contacted",
            "I'd be better off without your texts", "would you please not message me",
            "I'm uncomfortable with you calling me", "can u not text me", "I don't appreciate you texting me",
            "we aren't comfortable getting these messages"]

NOT_A_REQUEST = ["לא נוח לי לשלם עכשיו", "מפריע לי שאתם פונים לבעלי", "לא נוח לי היום, אשלם מחר",
                 "אני לא אוהבת לשלם באשראי", "מפריע לי המחיר", "לא נעים לי שאני מאחרת בתשלום",
                 "I don't like paying by card", "I don't like that you called my husband",
                 "I'm not comfortable paying online", "I'm not happy with the invoice",
                 "could you not charge me twice?", "I'd be happier with a discount", "Could you text me the link?",
                 "I don't like the amount", "can you call me tomorrow", "I'm not comfortable with the price",
                 "כמה אני חייבת?", "שילמתי כבר", "אשלם ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", VARIANTS)
def test_variant_pauses_with_card(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and "soft_no_contact" in d.tags, (d.intent, d.stop, d.tags)
    assert d.escalate != Escalation.NONE and d.pause_until is None


@pytest.mark.parametrize("text", NOT_A_REQUEST)
def test_not_swallowed(text):
    assert "soft_no_contact" not in _d(text).tags


def test_promise_and_question_stay_clean():
    assert _d("אשלם ביום שישי").intent == Intent.PROMISE
    d = _d("כמה אני חייבת?")
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE


@pytest.mark.parametrize("text", ["אל תפנו אליי", "can you stop texting me", "נמאס לי מההודעות שלכם"])
def test_explicit_stays_permanent(text):
    d = _d(text)
    assert d.stop == Stop.PERMANENT and "soft_no_contact" not in d.tags


def test_end_to_end_paused_until_owner(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "לא נוח לי כשאתם מתקשרים אליי")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert not row["opted_out"] and row["paused_reason"], dict(row)
