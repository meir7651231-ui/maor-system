"""מנהל 1074 · מבקר 881: קריאת ביניים / ברכה לפני «the link is not working» ⇒ 💳 payment_failed, לא «❓ לא זיהיתי».

`_cant_pay_is_technical_886` דרש שמלבד תיאור התקלה לא תישאר אף מילה. «damn», «ugh», «hi», «sorry» לפני התקלה או
«today / again» אחריה השאירו שארית ⇒ הלקוח/ה שנתקע/ה בתשלום לא קיבל/ה כרטיס 💳. עכשיו מילים אלה אינן נספרות, ורק כשהתקלה
היא קישור שבור באנגלית. כל תוכן אמיתי נוסף (קושי, מחלוקת, הסרה, הבטחה, גסות מכוונת) ⇒ כמו קודם.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "damn, the link is not working", "damn it, the link does not work", "dammit the link is broken",
    "ugh, the link does not work", "ugh!! the link doesn't work", "argh, link not working",
    "oh no, the link is not working", "oops, the link doesn't work", "shit, the link is not working",
    "hi, the link is not working", "hello the link does not work", "sorry, the link is not working",
    "the link is not working today", "damn, the link is not working again", "the link is still not working",
    "the link still doesn't work",
])
def test_filler_around_broken_link(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and "payment_failed" in d.tags, (d.intent, d.tags)
    assert "abusive" not in d.tags and d.stop is Stop.NONE
    assert not d.auto_send                                  # טיוטת הקישור מחכה לאישור בעל העסק
    assert text[:20] in (d.owner_summary or "")             # הכרטיס מצטט את ההודעה כפי שנכתבה


@pytest.mark.parametrize("text,intent", [
    ("damn, the link is not working and I lost my job", Intent.CANT_PAY),
    ("sorry, the link is not working, I have no money", Intent.CANT_PAY),
    ("damn, the link is not working, I'm not paying", Intent.DISPUTE),
    ("hey, the link is not working, stop texting me", Intent.OPT_OUT),
    ("the link is not working, I'll pay tomorrow", Intent.PROMISE),
    ("damn you, the link is not working", Intent.ABUSIVE),
    ("damn, the link is not working, never ordered this", Intent.UNKNOWN),
    ("damn", Intent.UNKNOWN),
    ("sorry", Intent.UNKNOWN),
])
def test_real_content_unchanged(text, intent):
    d = _d(text)
    assert d.intent is intent, (d.intent, d.tags)
    if intent is not Intent.HOW_TO_PAY:
        assert "payment_failed" not in d.tags


@pytest.mark.xfail(strict=True, reason="שארית 1074 (א): «damn, where is the link» ⇒ UNKNOWN (גם בלי «damn»)")
def test_where_is_the_link():
    assert _d("damn, where is the link").intent is Intent.HOW_TO_PAY


@pytest.mark.xfail(strict=True, reason="שארית 1074 (ב): «I forgot to pay» / «damn, I forgot to pay» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", ["I forgot to pay", "damn, I forgot to pay"])
def test_forgot_to_pay(text):
    assert _d(text).intent is not Intent.UNKNOWN
