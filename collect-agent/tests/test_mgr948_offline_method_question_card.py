"""מנהל 948 (מבקר 769 · JJJJJJJJJJJJJJJJJJJJ): שאלה על אמצעי תשלום שמחוץ לקישור — הכרטיס נוקב באמצעי ועולה לבעל העסק.

לפני: «do you take cash?» / «אפשר לשלם במזומן?» / «אפשר בצ'ק?» / «אפשר לשלם בביט?» ⇒ HOW_TO_PAY נקי, כרטיס גנרי
«שאל/ה איך משלמים — נשלח קישור תשלום», בלי הסלמה — בעל העסק לא יודע שנשאלה שאלה שרק הוא יכול לענות עליה.
אחרי: אותה טיוטה ללקוח/ה (הנוסח תלוי בהכרעת מוצר 940 — לא נגענו), והכרטיס: «שאל/ה אם אפשר לשלם במזומן (על האמצעי
הזה לא עניתי — רק אתם יודעים)», Escalation.NORMAL, תג `offline_method_question`, פעולה «לענות ללקוח/ה אם אפשר…».
"""
import pytest

from app.conversation import Escalation, Intent, Stop, _offline_method_948, normalize, respond
from evals.harness import build_ctx

FLAGGED = [
    ("do you take cash?", "מזומן"), ("can I pay cash?", "מזומן"), ("אפשר לשלם במזומן?", "מזומן"),
    ("אפשר לשלם במזומן כשאגיע?", "מזומן"),
    ("can I pay by check?", "צ׳ק"), ("can I pay by cheque?", "צ׳ק"), ("do you accept checks?", "צ׳ק"),
    ("אפשר בצ'ק?", "צ׳ק"), ("אפשר לשלם בצ׳קים?", "צ׳ק"),
    # מנהל 1106 (מבקר 905): גם העברה בנקאית — הקישור לא עושה העברה, ופרטי החשבון רק אצל בעל העסק
    ("אפשר לשלם בהעברה בנקאית?", "העברה בנקאית"), ("can I pay by bank transfer?", "העברה בנקאית"),
]
# הקישור עונה (נשאל גם אמצעי שבקישור) או שהאמצעי נשלל ⇒ הכרטיס הגנרי, בלי התג
NOT_FLAGGED = [
    "how can I pay?", "can I pay online?", "can I pay by card?", "איך משלמים?", "אפשר לשלם בכרטיס אשראי?",
    "אפשר לשלם במזומן או בכרטיס?", "do you take cash or card?",
    "can I pay by card instead of cash?", "אפשר לשלם בכרטיס במקום במזומן?",
    # ביט / פייבוקס / פייפאל — דף התשלום עשוי להציע אותם; נשארים כרגיל («בביט» נעול גם ב-test_mgr730).
    # העברה בנקאית עברה ל-FLAGGED ב-1106 (מבקר 905).
    "אפשר לשלם בביט?", "can I pay with bit?", "do you take bit?", "אפשר בפייבוקס?", "do you take paypal?",
]


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


def _head(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text,method", FLAGGED)
def test_offline_method_named_in_card_and_escalated(text, method):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY
    assert "offline_method_question" in d.tags
    assert d.escalate is Escalation.NORMAL
    assert f"שאל/ה אם אפשר לשלם ב{method} " in _head(d), d.owner_summary
    assert "על האמצעי הזה לא עניתי" in _head(d)
    assert f"לענות ללקוח/ה אם אפשר לשלם ב{method}" in d.owner_actions


@pytest.mark.parametrize("text,_method", FLAGGED)
def test_customer_reply_and_reminders_unchanged(text, _method):
    """הטיוטה ללקוח/ה והתזכורות — כמו לפני 948 (מה עונים על מזומן = הכרעת מוצר 940)."""
    d = _d(text)
    plain = _d("how can I pay?")
    assert d.reply == plain.reply
    assert d.auto_send is False            # מחכה לאישור בעל העסק — גם ב-safe_auto (ראו test_safe_auto_*)
    assert d.stop is Stop.NONE and d.pause_until is None
    assert d.promise_date is None and d.paid_agorot is None


@pytest.mark.parametrize("text", NOT_FLAGGED)
def test_link_answers_or_method_negated_stays_generic(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY
    assert "offline_method_question" not in d.tags
    assert "שאל/ה איך משלמים" in _head(d)
    assert d.escalate is Escalation.NONE


@pytest.mark.parametrize("text", ["איך משלמים? אין לי מזומן", "how do I pay? not cash please",
                                  "cash flow problem, how do I pay?", "במזומן אני לא יכולה, איך משלמים?",
                                  "cash I can't do, how do I pay?"])
def test_negated_method_not_named(text):
    d = _d(text)
    assert "offline_method_question" not in d.tags
    assert "שאל/ה איך משלמים" in _head(d)


@pytest.mark.parametrize("text,intent", [
    ("I paid cash", Intent.PAID_CLAIM), ("שילמתי במזומן", Intent.PAID_CLAIM),
    ("I'll pay cash tomorrow", Intent.PROMISE), ("אשלם במזומן מחר", Intent.PROMISE),
    ("can I pay a bit later?", Intent.PROMISE),
])
def test_other_intents_untouched(text, intent):
    d = _d(text)
    assert d.intent is intent
    assert "offline_method_question" not in d.tags


def test_two_methods_both_named():
    d = _d("אפשר לשלם במזומן או בצ'ק?")
    assert "offline_method_question" in d.tags
    assert "ב" + "מזומן / צ׳ק" in _head(d)


def test_helper_pure():
    f = lambda s: _offline_method_948(normalize(s))  # noqa: E731
    assert f("אפשר לשלם במזומן?") == "מזומן"
    assert f("can I pay a bit later?") is None
    assert f("אין לי מזומן") is None
    assert f("no cash on me") is None
    assert f("cash or card?") is None
    assert f("איך משלמים?") is None
