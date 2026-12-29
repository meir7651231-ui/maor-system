"""מנהל 1108 (מבקר 907 · tttttttttttttttttttttttt 🟠): ניסוחים אחרים של בקשת העברה בנקאית — כמו 1106.

לפני: «אפשר להעביר לחשבון הבנק שלכם?» / «אפשר לעשות העברה?» / «אני רוצה להעביר בהעברה בנקאית» /
«can I wire the money?» ⇒ «לא זיהיתי»; «send me your bank details» / «תשלחו לי פרטי חשבון בנק» ⇒ «נשלח קישור
תשלום» בלי סימון. אחרי: אותה טיוטה ללקוח/ה כמו «איך משלמים?», תג `offline_method_question`,
Escalation.NORMAL, והכרטיס אומר מה נכתב (שאל/ה · רוצה · ביקש/ה).
רק כשכל ההודעה היא אחת הצורות הסגורות; כל דבר אחר נשאר כמו שהיה.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

QUESTIONS = [
    "אפשר להעביר לחשבון הבנק שלכם?", "אפשר לעשות העברה?", "אפשר לעשות העברה בנקאית?",
    "ניתן לבצע העברה בנקאית?",
    "אפשר להעביר את הכסף בהעברה בנקאית?", "היי, אפשר להעביר לחשבון שלכם?",
    "can I wire the money?", "can I transfer the money?", "Can we do a bank transfer?",
    "could I wire it to your account?",
    "can I transfer it to your bank account?",
]
WISHES = [
    "אני רוצה להעביר בהעברה בנקאית", "אני רוצה לשלם בהעברה בנקאית", "מעדיפה לשלם בהעברה",
    "אשמח להעביר לחשבון הבנק שלכם",
    "I want to wire it", "I'd rather wire the money", "we would like to do a bank transfer.",
]
REQUESTS = [
    "send me your bank details", "Send me your bank details please.", "please send me your account number",
    "תשלחו לי פרטי חשבון בנק", "שלחו לי את פרטי החשבון", "אני צריכה את מספר החשבון שלכם",
]
UNCHANGED = [
    ("אפשר להעביר לכם?", Intent.UNKNOWN), ("can I transfer?", Intent.UNKNOWN),
    ("אפשר לעשות העברה בביט?", Intent.UNKNOWN),
    ("אפשר להעביר מחר?", Intent.PROMISE), ("אעביר לכם מחר", Intent.PROMISE),
    ("עשיתי העברה בנקאית אתמול", Intent.PAID_CLAIM),
    ("אשלם אחרי שתשלחו לי פרטי בנק", Intent.HOW_TO_PAY),
    ("can I wire the money? the invoice is wrong", Intent.DISPUTE),
    ("איך משלמים?", Intent.HOW_TO_PAY), ("אפשר לשלם בביט?", Intent.HOW_TO_PAY),
]


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


def _head(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", QUESTIONS + WISHES + REQUESTS)
def test_flagged_like_1106(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY, (d.intent, d.tags)
    assert "offline_method_question" in d.tags
    assert d.escalate is Escalation.NORMAL and d.auto_send is False
    assert "על האמצעי הזה לא עניתי" in _head(d)
    assert "לענות ללקוח/ה אם אפשר לשלם בהעברה בנקאית" in d.owner_actions
    assert text[:40] in d.owner_summary            # הכרטיס מצטט את ההודעה האמיתית, לא את הנוסח הקנוני
    assert "אפשר בהעברה בנקאית?" not in d.owner_summary and "can I pay by bank transfer?" not in d.owner_summary


@pytest.mark.parametrize("text", QUESTIONS + WISHES + REQUESTS)
def test_customer_reply_and_reminders_unchanged(text):
    d = _d(text)
    assert d.reply == _d("איך משלמים?").reply
    assert d.stop is Stop.NONE and d.pause_until is None
    assert d.promise_date is None and d.paid_agorot is None


@pytest.mark.parametrize("texts,phrase", [
    (QUESTIONS, "שאל/ה אם אפשר לשלם בהעברה בנקאית "),
    (WISHES, "רוצה לשלם בהעברה בנקאית "),
    (REQUESTS, "ביקש/ה פרטי חשבון בנק כדי לשלם בהעברה בנקאית "),
])
def test_card_says_what_was_written(texts, phrase):
    for text in texts:
        assert phrase in _head(_d(text)), (text, _head(_d(text)))


@pytest.mark.parametrize("text,intent", UNCHANGED)
def test_not_caught(text, intent):
    d = _d(text)
    assert d.intent is intent, (d.intent, d.tags)
    assert "offline_method_question" not in d.tags


def test_opted_out_untouched():
    from app.conversation import State
    d = _d("send me your bank details", state=State.OPTED_OUT)
    assert "offline_method_question" not in d.tags
