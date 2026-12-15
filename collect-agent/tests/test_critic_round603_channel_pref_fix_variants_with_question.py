"""critic סבב 603 · ZZZZZZZZZZZZZ 🟡 (גבי מנוע) — תקיפת 631900cd (LLLLLLLLLLLLL): העדפת ערוץ בניסוח אחר + שאלה.

התיקון מזהה «תשלחו/תכתבו לי (מעכשיו) רק ב<ערוץ>» ו«מעכשיו רק ב<ערוץ>» ⇒ channel_pref + השהיה. ניסוחים אחרים — «רק מייל
בבקשה», «אני מעדיפה מייל», «עדיף בוואטסאפ», «מעכשיו תכתבו לי למייל ולא לנייד», «תעבירו את התקשורת למייל», «please only
email me», «email only please», «I prefer WhatsApp», «from now on email me instead» — לבדם ⇒ unknown + כרטיס, אבל עם
«איך משלמים?» / «כמה אני חייבת?» ⇒ how_to_pay נקי, escalate=none. מקצה לקצה (SMS, אומת ל-3): needs_owner=0, בלי השהיה,
טיוטת קישור-תשלום **ב-SMS** (הערוץ שהלקוחה ביקשה לעזוב), תקציר «שאל/ה איך משלמים» בלי ההעדפה.
בקרה: «תשלחו לי רק במייל. איך משלמים?» ⇒ channel_pref + השהיה.
"""
import pytest

from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


PREF = ["רק מייל בבקשה. איך משלמים?", "אני מעדיפה מייל. איך משלמים?", "עדיף בוואטסאפ. איך משלמים?",
        "מעכשיו תכתבו לי למייל ולא לנייד. איך משלמים?", "תעבירו את התקשורת למייל. כמה אני חייבת?",
        "please only email me. how do I pay?", "email only please, how do I pay?", "I prefer WhatsApp. how do I pay?",
        "from now on email me instead. what's the balance?"]


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZ: העדפת ערוץ מחוץ לתבנית + שאלה ⇒ how_to_pay נקי ב-SMS")
@pytest.mark.parametrize("t", PREF)
def test_channel_pref_with_question_not_clean(t):
    d = _d(t)
    assert d.escalate != Escalation.NONE, (d.intent, d.escalate, d.tags)


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZ: מקצה לקצה — needs_owner=0, קישור ב-SMS")
def test_inbound_prefer_email_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", PREF[1])
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1, (dict(row), out["intent"], out.get("owner_summary"))


def test_control_fixed_phrasing():
    d = _d("תשלחו לי רק במייל. איך משלמים?")
    assert "channel_pref" in d.tags and d.stop == Stop.PAUSE
    assert _d("אני מעדיפה מייל").escalate != Escalation.NONE
