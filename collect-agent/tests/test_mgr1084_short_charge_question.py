"""מנהל 1084 · מבקר 890: שאלת-החיוב הקצרה ובקשת-ההצגה יצאו «❓ לא זיהיתי».

«מה החיוב?» / «מה החוב (שלי)?» / «what is the charge?» נקראות עכשיו כמו «מה החיוב הזה?» (בקשת פירוט / העתק);
«אני רוצה לראות את החשבון» כמו «… את החשבונית»; «show / tell me what I owe» כמו «what do I owe?» (סכום + קישור).
הכלל רץ רק על UNKNOWN נקי, כשכל ההודעה היא הביטוי. כרטיס בעל העסק מצטט את ההודעה המקורית.
"""
import pytest

from app.conversation import Intent, State, respond
from evals.harness import build_ctx

HE_Q, HE_SEE, EN_Q, EN_OWE = "מה החיוב הזה?", "אני רוצה לראות את החשבונית", "what is this charge?", "what do I owe?"


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text,canon,intent", [
    ("מה החיוב?", HE_Q, Intent.COPY_REQUEST),
    ("מה החוב?", HE_Q, Intent.COPY_REQUEST),
    ("מה החיוב", HE_Q, Intent.COPY_REQUEST),
    ("מה החוב שלי?", HE_Q, Intent.COPY_REQUEST),
    ("מה החיוב שלנו?", HE_Q, Intent.COPY_REQUEST),
    ("היי, מה החיוב?", HE_Q, Intent.COPY_REQUEST),
    ("מה בדיוק החיוב?", HE_Q, Intent.COPY_REQUEST),   # דרך 1082
    ("אני רוצה לראות את החשבון", HE_SEE, Intent.COPY_REQUEST),
    ("אפשר לראות את החשבון?", HE_SEE, Intent.COPY_REQUEST),
    ("what is the charge?", EN_Q, Intent.COPY_REQUEST),
    ("what's the debt?", EN_Q, Intent.COPY_REQUEST),
    ("What is my debt?", EN_Q, Intent.COPY_REQUEST),
    ("show me what I owe", EN_OWE, Intent.HOW_TO_PAY),
    ("tell me what I owe", EN_OWE, Intent.HOW_TO_PAY),
    ("Show me how much I owe", EN_OWE, Intent.HOW_TO_PAY),
    ("tell me what I owe you", EN_OWE, Intent.HOW_TO_PAY),
    ("can you tell me how much we owe?", EN_OWE, Intent.HOW_TO_PAY),
    ("show me what I owe please", EN_OWE, Intent.HOW_TO_PAY),
])
def test_reads_like_canonical(text, canon, intent):
    d, ref = _d(text), _d(canon)
    assert d.intent is intent and ref.intent is intent, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until, d.tags, d.secondary, d.escalate) == \
        (ref.reply, ref.auto_send, ref.stop, ref.pause_until, ref.tags, ref.secondary, ref.escalate)
    summary = d.owner_summary or ""
    if (ref.owner_summary or "").count(canon):
        assert text[:20] in summary and canon not in summary


@pytest.mark.parametrize("text,intent", [
    (HE_Q, Intent.COPY_REQUEST), (EN_Q, Intent.COPY_REQUEST), (HE_SEE, Intent.COPY_REQUEST),
    (EN_OWE, Intent.HOW_TO_PAY), ("כמה אני חייב?", Intent.HOW_TO_PAY),
])
def test_controls_unchanged(text, intent):
    assert _d(text).intent is intent


@pytest.mark.parametrize("text", [
    "מה החשבון?",                # חשבון בנק? לא הוכרע
    "מה החיוב על המשלוח?",       # שאלה על פריט מסוים
    "מה בדיוק אתם רוצים ממני?",
    "show me what you owe me",
    "what is the charge for shipping?",
])
def test_rule_does_not_apply(text):
    assert _d(text).intent is Intent.UNKNOWN


@pytest.mark.parametrize("text,intent", [
    ("מה החיוב? שילמתי כבר", Intent.PAID_CLAIM),
    ("show me what I owe, I already paid", Intent.PAID_CLAIM),
    ("מה החוב? תפסיקו לשלוח לי הודעות", Intent.OPT_OUT),
])
def test_other_readings_win(text, intent):
    assert _d(text).intent is intent


@pytest.mark.parametrize("text", ["מה החיוב?", "show me what I owe"])
def test_opted_out_customer_untouched(text):
    kw = {"total": 120000, "name": "דנה כהן", "state": State.OPTED_OUT.value}
    d, ref = respond(text, build_ctx(kw)), respond("שלום", build_ctx(kw))
    assert d.auto_send == ref.auto_send and not d.auto_send
