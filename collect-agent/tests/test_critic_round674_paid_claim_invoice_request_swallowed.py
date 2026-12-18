"""מבקר 674 (SSSSSSSSSSSSSSSS 🟠): טענת תשלום + בקשת חשבונית/אישור/קבלה-למייל ⇒ הבקשה נבלעת (שארית 892).
מנהל 892 סגר את 673 («שילמתי 1200, איפה הקבלה?» ⇒ receipt_request + «🧾 ביקש/ה קבלה» לבעל העסק). אבל רק לניסוחי
«קבלה» מסוימים. «שילמתי, אשמח לחשבונית», «העברתי 1200, צריך חשבונית מס», «paid, please send the invoice», «שילמתי,
תשלחו אישור תשלום», «שילמתי 1200 — קבלה למייל בבקשה», «שילמתי 1200, יש לכם קבלה?» ⇒ PAID_CLAIM רגיל, tags ריקים,
בעל העסק רואה רק «טוען/ת ששילם/ה 1,200 ₪». לבד אותן בקשות כן נקלטות: «תשלחו חשבונית מס» / «please send the invoice»
⇒ COPY_REQUEST; «קבלה למייל בבקשה» ⇒ receipt_request. כלומר טענת התשלום מוחקת אותן.
בקרות: «שילמתי 1200, איפה הקבלה?» ⇒ receipt_request (892); «שילמתי 1200» / «שילמתי 1200, קיבלתי את הקבלה, תודה» ⇒ בלי.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


def _asked(d):
    pre = _pre(d)
    return "receipt_request" in d.tags or "קבלה" in pre or "חשבונית" in pre or "אישור" in pre


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSSS — טענת תשלום בולעת בקשת חשבונית/אישור")
@pytest.mark.parametrize("text", ["שילמתי, אשמח לחשבונית", "העברתי 1200, צריך חשבונית מס",
                                  "paid, please send the invoice", "שילמתי, תשלחו אישור תשלום",
                                  "שילמתי 1200 — קבלה למייל בבקשה", "שילמתי 1200, יש לכם קבלה?"])
def test_paid_claim_with_invoice_request_reaches_owner(text):
    d = _d(text)
    assert _asked(d), (d.intent, d.tags, _pre(d))


@pytest.mark.parametrize("text", ["תשלחו חשבונית מס", "please send the invoice", "קבלה למייל בבקשה"])
def test_control_request_alone_is_caught(text):
    d = _d(text)
    assert d.intent.name == "COPY_REQUEST" or "receipt_request" in d.tags


def test_control_892_phrase():
    assert "receipt_request" in _d("שילמתי 1200, איפה הקבלה?").tags


@pytest.mark.parametrize("text", ["שילמתי 1200", "שילמתי 1200, קיבלתי את הקבלה, תודה"])
def test_control_no_request(text):
    d = _d(text)
    assert "receipt_request" not in d.tags and "ביקש" not in _pre(d)


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSSS — מקצה לקצה")
def test_end_to_end_paid_wants_invoice(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, אשמח לחשבונית")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חשבונית" in pre or "קבלה" in pre, pre


def test_control_end_to_end_892_phrase(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200, איפה הקבלה?")
    assert "קבלה" in (out.get("owner_summary") or "").split("ההודעה:")[0]
