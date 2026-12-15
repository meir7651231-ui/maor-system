"""מנהל 813 · סגירת ZZZZZZZZZZZZZ (מבקר 603): העדפת ערוץ מחוץ לתבנית של 589 + שאלה.

הבאג: «אני מעדיפה מייל. איך משלמים?» / «please only email me. how do I pay?» ⇒ how_to_pay נקי — בלי כרטיס, בלי השהיה,
וטיוטת קישור-תשלום ב-SMS, הערוץ שהלקוחה ביקשה לעזוב. התיקון: `_channel_pref_603` — מילת ערוץ + סמן העדפה צמוד ⇒
channel_pref + השהיה + כרטיס. הבדיקות השליליות נועלות שהסמן חייב להיות צמוד לערוץ: אמצעי תשלום, «קיבלתי רק מייל אחד»
ובקשת העתק למייל אינם העדפת ערוץ.
"""
import pytest

from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


PREF = ["אני מעדיף לקבל הודעות בוואטסאפ, איך משלמים?", "מעדיפה שתכתבו לי במייל. כמה אני חייבת?",
        "רק בוואטסאפ. איך משלמים?", "איך משלמים? רק מייל בבקשה", "מעתה שלחו לי למייל. כמה נשאר?",
        "להעביר את כל ההודעות לוואטסאפ בבקשה. איך משלמים?", "תכתבו למייל ולא בסמס. איך משלמים?",
        "I'd prefer to be contacted by email. how do I pay?", "text me only, how much do I owe?",
        "only by email please. how do I pay?", "from now on, please whatsapp me. how do I pay?",
        "please switch me to email. how do I pay?", "I would rather get reminders by email, what's the balance?"]

NOT_PREF = ["קיבלתי רק מייל אחד. איך משלמים?", "אני מעדיפה לשלם בטלפון. איך משלמים?", "אפשר לשלם בטלפון?",
            "רק עכשיו ראיתי את המייל, איך משלמים?", "שלחתם לי מייל ולא הבנתי, כמה אני חייבת?",
            "קיבלתי סמס ולא מייל, איך משלמים?", "עדיף לי לשלם בהעברה, איך משלמים?",
            "I only got an email yesterday. how do I pay?", "can I pay by phone?",
            "I'd prefer to pay by card, how do I pay?", "the text only says pay, how do I pay?"]


@pytest.mark.parametrize("t", PREF)
def test_pref_with_question_pauses_and_reaches_owner(t):
    d = _d(t)
    assert "channel_pref" in d.tags and d.stop == Stop.PAUSE and d.escalate != Escalation.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("t", NOT_PREF)
def test_not_a_channel_pref(t):
    d = _d(t)
    assert "channel_pref" not in d.tags, (d.intent, d.tags)


def test_inbound_english_pref_pauses_customer(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "please only email me. how do I pay?")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
    c = svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")
    assert c["paused_reason"] == "channel_pref", c["paused_reason"]
