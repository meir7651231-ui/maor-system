"""מנהל 1076 · מבקר 882 + 883: שתי הודעות קצרות על «מה החיוב הזה» יצאו «❓ לא זיהיתי».

(1) «I don't recognize this charge» / «never heard of this invoice» ⇒ כמו «this is not my debt» (מחלוקת + השהיה).
(2) «מה החיוב הזה?» / «על מה הכסף?» ⇒ כמו «מה זה החיוב הזה?» (בקשת פירוט / העתק).
הכלל רץ רק על UNKNOWN נקי ורק כשכל ההודעה היא הביטוי.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "I don't recognize this charge", "I dont recognise this charge", "we don't recognize this bill",
    "I do not recognize that invoice", "I didn't recognize this payment", "never heard of this charge",
    "I've never heard of this invoice", "we have never heard about this debt",
    "hi, I don't recognize this charge.", "sorry, never heard of this bill at all",
])
def test_en_unrecognized_reads_like_not_my_debt(text):
    d, ref = _d(text), _d("this is not my debt")
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and not d.secondary, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.tags, d.pause_until) == (ref.reply, ref.auto_send, ref.tags, ref.pause_until)
    assert not d.auto_send
    assert text in (d.owner_summary or "") and "this is not my debt" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", [
    "מה החיוב הזה?", "מה החיוב הזה", "מה החוב הזה?", "מה התשלום הזה", "מה החשבון הזה?", "מה החשבונית הזאת?",
    "מה החשבונית הזו", "על מה הכסף?", "על מה הכסף הזה", "על מה החשבון הזה?", "בשביל מה הכסף?",
    "שלום, מה החיוב הזה?",
])
def test_he_what_is_this_charge_reads_like_copy_request(text):
    d, ref = _d(text), _d("מה זה החיוב הזה?")
    assert d.intent is Intent.COPY_REQUEST and not d.secondary, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until, d.tags) == \
        (ref.reply, ref.auto_send, ref.stop, ref.pause_until, ref.tags)
    assert text in (d.owner_summary or "") and "מה זה החיוב הזה?" not in (d.owner_summary or "")


@pytest.mark.parametrize("text,intent", [
    ("I don't recognize this number", Intent.UNKNOWN), ("I don't recognize you", Intent.UNKNOWN),
    ("never heard of you", Intent.UNKNOWN), ("I recognize this charge", Intent.UNKNOWN),
    ("I don't recognize this charge, I paid already", Intent.PAID_CLAIM),
    ("I don't recognize this charge but I'll pay tomorrow", Intent.PROMISE),
    ("מה החיוב", Intent.UNKNOWN), ("מה החשבון", Intent.UNKNOWN),
    ("מה החיוב הזה ולמה כל כך הרבה", Intent.UNKNOWN),
    ("מה החיוב הזה? לא הזמנתי כלום", Intent.DISPUTE), ("מה החיוב הזה?? תפסיקו", Intent.OPT_OUT),
    ("על מה הכסף ששילמתי?", Intent.PAID_CLAIM),
])
def test_not_widened(text, intent):
    assert _d(text).intent is intent


@pytest.mark.xfail(strict=True, reason="שארית 1076 (א): אי-הכרת חיוב + בקשת פרטים באותה הודעה ⇒ UNKNOWN")
def test_remainder_unrecognized_plus_details():
    assert _d("I don't recognize this charge, please send details").intent is not Intent.UNKNOWN
