"""מנהל 1082 · מבקר 888: «בדיוק» / «exactly» ביטלו את זיהוי שאלת-החיוב ⇒ «❓ לא זיהיתי».

«מה החיוב הזה בדיוק?» נקראת עכשיו כמו «מה החיוב הזה?» (בקשת פירוט / העתק). הכלל רץ רק על UNKNOWN נקי,
ורק כשההודעה בלי מילת-החיזוק היא בקשת העתק נקייה. כרטיס בעל העסק מצטט את ההודעה המקורית.
"""
import pytest

from app.conversation import Intent, State, respond
from evals.harness import build_ctx


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text,canon", [
    ("מה החיוב הזה בדיוק?", "מה החיוב הזה?"),
    ("מה זה החיוב הזה בדיוק?", "מה זה החיוב הזה?"),
    ("על מה הכסף בדיוק?", "על מה הכסף?"),
    ("מה החשבונית הזאת בדיוק?", "מה החשבונית הזאת?"),
    ("מה בדיוק החיוב הזה?", "מה החיוב הזה?"),
    ("what exactly is this charge?", "what is this charge?"),
    ("what is this charge exactly?", "what is this charge?"),
    ("What precisely is this charge?", "What is this charge?"),
])
def test_exactly_reads_like_plain_question(text, canon):
    d, ref = _d(text), _d(canon)
    assert d.intent is Intent.COPY_REQUEST and ref.intent is Intent.COPY_REQUEST, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until, d.tags, d.secondary, d.escalate) == \
        (ref.reply, ref.auto_send, ref.stop, ref.pause_until, ref.tags, ref.secondary, ref.escalate)
    summary = d.owner_summary or ""
    if (ref.owner_summary or "").count(canon):
        assert text in summary and canon not in summary


@pytest.mark.parametrize("text", ["מה החיוב הזה?", "על מה בדיוק החיוב?", "what is this charge?"])
def test_controls_unchanged(text):
    assert _d(text).intent is Intent.COPY_REQUEST


@pytest.mark.parametrize("text", [
    "בדיוק", "exactly", "כמה בדיוק אני חייב?", "מה בדיוק אתם רוצים?", "what exactly do you want?",
    "בדיוק בדיוק מה החיוב הזה?",   # פעמיים ⇒ לא נוגעים
])
def test_rule_does_not_apply(text):
    assert _d(text).intent is Intent.UNKNOWN


@pytest.mark.parametrize("text,intent", [
    ("מה החיוב הזה בדיוק? שילמתי כבר", Intent.PAID_CLAIM),
    ("מה החיוב הזה בדיוק? תפסיקו לשלוח הודעות", Intent.OPT_OUT),
])
def test_other_readings_win(text, intent):
    assert _d(text).intent is intent


def test_opted_out_customer_untouched():
    text = "מה החיוב הזה בדיוק?"
    d = respond(text, build_ctx({"total": 120000, "name": "דנה כהן", "state": State.OPTED_OUT.value}))
    ref = respond("שלום", build_ctx({"total": 120000, "name": "דנה כהן", "state": State.OPTED_OUT.value}))
    assert d.auto_send == ref.auto_send and not d.auto_send
