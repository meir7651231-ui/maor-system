"""מנהל 1075 · שאריות 1074 (א) · 1073 (ב) · 1072 (א): הודעות קצרות של לקוח שרוצה לשלם יצאו «❓ לא זיהיתי».

(1) «איפה הקישור» / «איפה אפשר לשלם» / «where is the link» / «where do I pay» / «how the hell do I pay»
    ⇒ כמו «איך משלמים?».
(2) «לא מצליח/ה לשלם השבוע / החודש» ⇒ קושי, כמו «לא אצליח לשלם השבוע».
«לא מצליח/ה לשלם» לבד / «היום» נשאר UNKNOWN (נעול מ-730: לא ברור אם כסף או תקלה) — שאלה פתוחה למוצר.
הכלל רץ רק על UNKNOWN נקי ורק כשכל ההודעה היא הביטוי.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,same_as", [
    ("איפה הקישור", "איך משלמים?"), ("איפה הלינק", "איך משלמים?"), ("היכן הקישור לתשלום", "איך משלמים?"),
    ("שלום, איפה הקישור לתשלום בבקשה", "איך משלמים?"), ("אוף, איפה הקישור", "איך משלמים?"),
    ("איפה הקישור ששלחתם לי", "איך משלמים?"), ("איפה אפשר לשלם", "איך משלמים?"), ("איפה ניתן לשלם", "איך משלמים?"),
    ("where is the link", "how do I pay"), ("where's the link?", "how do I pay"),
    ("damn, where is the link", "how do I pay"),
    ("hi, where is my payment link please", "how do I pay"), ("where do I pay", "how do I pay"),
    ("where can we pay this?", "how do I pay"), ("where to pay", "how do I pay"),
    ("how the hell do I pay", "how do I pay"),
    ("how the heck do I pay this", "how do I pay"),
])
def test_link_ask_reads_like_how_to_pay(text, same_as):
    d, ref = _d(text), _d(same_as)
    assert d.intent is Intent.HOW_TO_PAY and not d.secondary, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop, d.pause_until) == (ref.reply, ref.auto_send, ref.stop, ref.pause_until)
    assert d.tags == ref.tags
    assert "payment_failed" not in d.tags
    assert text in (d.owner_summary or "") and same_as not in (d.owner_summary or "")


@pytest.mark.parametrize("text,same_as", [
    ("לא מצליח לשלם השבוע", "לא אצליח לשלם השבוע"), ("לא מצליחים לשלם החודש", "לא אצליח לשלם החודש"),
    ("אני לא מצליחה לשלם החודש", "אני לא אצליח לשלם החודש"),
])
def test_try_fail_with_period_is_hardship(text, same_as):
    d, ref = _d(text), _d(same_as)
    assert d.intent is Intent.CANT_PAY and "payment_failed" not in d.tags, (d.intent, d.tags)
    assert (d.reply, d.auto_send, d.stop) == (ref.reply, ref.auto_send, ref.stop)
    assert text in (d.owner_summary or "") or same_as not in (d.owner_summary or "")


@pytest.mark.parametrize("text,intent", [
    ("איפה הקישור? כבר שילמתי", Intent.PAID_CLAIM),
    ("where is the link, I paid already", Intent.PAID_CLAIM),
    ("לא מצליח לשלם, אין לי כסף", Intent.CANT_PAY),
    ("לא מצליח לשלם ולא אשלם", Intent.DISPUTE),
    ("לא מצליח לשלם היום, הקישור לא עובד", Intent.HOW_TO_PAY),
    ("לא אצליח לשלם היום", Intent.CANT_PAY),
    ("איפה הקישור שהבטחתם", Intent.UNKNOWN),
    ("לא מצליח לשלם כבר חודשיים", Intent.UNKNOWN),
    ("לא מצליח לשלם", Intent.UNKNOWN), ("לא מצליחה לשלם היום", Intent.UNKNOWN), ("לא הצלחתי לשלם", Intent.UNKNOWN),
    ("where is the refund", Intent.UNKNOWN),
    ("where is the link you promised", Intent.UNKNOWN),
    ("damn", Intent.UNKNOWN),
])
def test_unchanged(text, intent):
    assert _d(text).intent is intent


@pytest.mark.xfail(strict=True, reason="שארית 1075 (א): «לא מצליח לשלם כבר חודשיים» ⇒ UNKNOWN (קושי מתמשך, לא תקלה)")
def test_try_fail_for_months():
    assert _d("לא מצליח לשלם כבר חודשיים").intent is Intent.CANT_PAY
