"""מנהל 1106 (מבקר 905 · rrrrrrrrrrrrrrrrrrrrrrrr 🟠): שאלה על העברה בנקאית — הכרטיס נוקב באמצעי ועולה לבעל העסק.

לפני: «אפשר בהעברה בנקאית?» / «can I pay by bank transfer?» / «can I pay by wire transfer?» / «מה מספר החשבון שלכם?» ⇒
HOW_TO_PAY נקי, «שאל/ה איך משלמים — נשלח קישור תשלום», בלי הסלמה (וב-safe_auto נשלח לבד) — אף שהקישור לא עושה העברה
ופרטי החשבון נמצאים רק אצל בעל העסק. אחרי: כמו מזומן / צ׳ק ב-948 — אותה טיוטה ללקוח/ה, תג `offline_method_question`,
Escalation.NORMAL, הכרטיס «שאל/ה אם אפשר לשלם בהעברה בנקאית (על האמצעי הזה לא עניתי — רק אתם יודעים)».
לא חל: ביט / פייבוקס / פייפאל (הכרעת מוצר 948), «העברה בביט», העברה לצד אמצעי שבקישור, העברה שנשללה, וכוונות אחרות.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, _offline_method_948, normalize, respond
from evals.harness import build_ctx

LABEL = "העברה בנקאית"
FLAGGED = [
    "אפשר בהעברה בנקאית?", "אפשר לשלם בהעברה בנקאית?", "אפשר לשלם בהעברה?", "איך משלמים בהעברה בנקאית?",
    "אפשר לשלם בהעברה? מה פרטי החשבון?", "מה מספר החשבון שלכם?",
    "can I pay by bank transfer?", "can I pay by wire transfer?", "do you accept bank transfers?",
    "Hi, what's the process for paying by bank transfer?",
]
NOT_FLAGGED = [
    "אפשר לשלם בביט?", "can I pay with bit?", "אפשר בפייבוקס?", "can I pay with paypal?", "do you take paypal?",
    "אפשר בהעברה או בכרטיס?", "can I pay by bank transfer or card?", "איך משלמים?", "how can I pay?",
]


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


def _head(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", FLAGGED)
def test_transfer_named_in_card_and_escalated(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY
    assert "offline_method_question" in d.tags
    assert d.escalate is Escalation.NORMAL and d.auto_send is False
    assert f"שאל/ה אם אפשר לשלם ב{LABEL} " in _head(d), d.owner_summary
    assert "על האמצעי הזה לא עניתי" in _head(d)
    assert f"לענות ללקוח/ה אם אפשר לשלם ב{LABEL}" in d.owner_actions


@pytest.mark.parametrize("text", FLAGGED)
def test_customer_reply_and_reminders_unchanged(text):
    d = _d(text)
    assert d.reply == _d("איך משלמים?").reply
    assert d.stop is Stop.NONE and d.pause_until is None
    assert d.promise_date is None and d.paid_agorot is None


@pytest.mark.parametrize("text", NOT_FLAGGED)
def test_wallets_and_link_methods_stay_generic(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY
    assert "offline_method_question" not in d.tags
    assert "שאל/ה איך משלמים" in _head(d)
    assert d.escalate is Escalation.NONE


@pytest.mark.parametrize("text,intent", [
    ("עשיתי העברה בנקאית אתמול", Intent.PAID_CLAIM), ("I paid by bank transfer", Intent.PAID_CLAIM),
    ("אעשה העברה מחר", Intent.PROMISE), ("מה מספר החשבונית?", Intent.COPY_REQUEST),
])
def test_other_intents_untouched(text, intent):
    d = _d(text)
    assert d.intent is intent
    assert "offline_method_question" not in d.tags


def test_cash_and_transfer_both_named():
    d = _d("אפשר לשלם במזומן או בהעברה?")
    assert "offline_method_question" in d.tags
    assert "במזומן / העברה בנקאית" in _head(d)


def test_refused_online_names_the_transfer():
    """1105 + 1106: «I don't trust links, can I pay by bank transfer?» — בלי קישור, והכרטיס נוקב בהעברה."""
    d = _d("I don't trust links, can I pay by bank transfer?")
    assert d.intent is Intent.HOW_TO_PAY and "refused_online" in d.tags and "offline_method_question" in d.tags
    assert f"שאל/ה אם אפשר לשלם ב{LABEL} " in _head(d)
    assert "http" not in d.reply


def test_helper_pure():
    f = lambda s: _offline_method_948(normalize(s))  # noqa: E731
    assert f("אפשר בהעברה בנקאית?") == LABEL
    assert f("can I pay by wire transfer?") == LABEL
    assert f("מה פרטי הבנק?") == LABEL
    assert f("אפשר העברה בביט?") is None
    assert f("אין לי העברה") is None and f("בלי העברה בנקאית") is None
    assert f("wireless payment?") is None
    assert f("מה מספר החשבונית?") is None
    assert f("can I pay a bit later?") is None
