"""מנהל 841 (מבקר 627, XXXXXXXXXXXXXX 🟠, פרטיות): «אעביר לה (את ההודעה)» של צד שלישי אינו הבטחת תשלום.
היה: PROMISE ⇒ השהיית הבטחה + טיוטת «תודה דנה! עד איזה תאריך…» לאדם אחר, בלי כרטיס.
עכשיו: unknown ⇒ כרטיס לבעל העסק, בלי השהיה ובלי תשובה אוטומטית. צר: מילת כסף / ספרה / מועד ⇒ נשאר הבטחה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

PASS_ON = [
    "דנה היא אחותי, אעביר לה",
    "אני אעביר לה את ההודעה",
    "אני אעביר לו את ההודעה",
    "אעביר להם את ההודעה",
    "אעביר את ההודעה לדנה",
    "נעביר לו את המסר, תודה",
    "אני בעלה, אעביר לה.",
]
STILL_PROMISE = [
    "אעביר לה מחר",
    "אעביר לך מחר",
    "אעביר לכם",
    "אעביר לה את הכסף מחר",
    "אעביר לו את הכסף",
    "אעביר לה 500",
    "אעביר לה ואשלם מחר",
    "אעביר לה את החוב",
    "אעביר את הכסף מחר",
    "אעביר לה את ההודעה שאשלם ביום ראשון",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", PASS_ON)
def test_pass_on_is_unknown_without_reply(text):
    d = _d(text)
    assert d.intent == Intent.UNKNOWN
    assert d.promise_date is None
    assert not d.reply


@pytest.mark.parametrize("text", STILL_PROMISE)
def test_money_or_date_stays_promise(text):
    assert _d(text).intent == Intent.PROMISE


def test_kin_phone_still_wrong_person():
    assert _d("זה הטלפון של אמא שלי, אעביר לה").intent == Intent.WRONG_PERSON


@pytest.mark.parametrize("text", ["אני אעביר לה את ההודעה", "אעביר את ההודעה לדנה"])
def test_end_to_end_card_and_no_promise_pause(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1
    paused = [r["paused_reason"] or "" for r in svc.db.q("SELECT paused_reason FROM customers")]
    assert not any(p.startswith("promise") for p in paused)
