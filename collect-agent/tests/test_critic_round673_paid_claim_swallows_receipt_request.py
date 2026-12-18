"""מבקר 673 (RRRRRRRRRRRRRRRR 🟠): «שילמתי 1200, איפה הקבלה?» ⇒ בקשת הקבלה נבלעת.
«איפה הקבלה?» לבד ⇒ receipt_request: ללקוח «נשלח לכם קבלה ברגע שהתשלום יאומת», לבעל העסק «ביקש/ה קבלה». אבל ברגע
שהלקוח מצרף את טענת התשלום — וזה המקרה הנפוץ: «שילמתי 1200, איפה הקבלה?», «שילמתי 1200, מתי אקבל את הקבלה?»,
«שילמתי 1200, אפשר קבלה?», «שילמתי 1200 ועדיין לא הגיעה קבלה», «I paid 1200, where is my receipt?» ⇒ PAID_CLAIM רגיל:
ללקוח «עצרנו את התזכורות ונבדוק את התשלום», לבעל העסק «טוען/ת ששילם/ה 1,200 ₪» — בלי מילה על הקבלה. גם «שילמתי, תשלחו
קבלה» (COPY_REQUEST משני) ⇒ הסיכום לבעל העסק בלי קבלה. בדיקות קודמות (286 / 848 / 468) נעלו רק את הכוונה PAID_CLAIM.
בקרות: «איפה הקבלה?» ⇒ receipt_request; «שילמתי 1200» ⇒ בלי «קבלה».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRR: טענת תשלום + בקשת קבלה ⇒ הקבלה נבלעת")
@pytest.mark.parametrize("text", ["שילמתי 1200, איפה הקבלה?", "שילמתי 1200, מתי אקבל את הקבלה?",
                                  "שילמתי 1200, אפשר קבלה?", "שילמתי 1200 ועדיין לא הגיעה קבלה",
                                  "I paid 1200, where is my receipt?", "שילמתי, תשלחו קבלה"])
def test_receipt_request_with_paid_claim_reaches_owner(text):
    assert "קבלה" in _pre(_d(text)), _pre(_d(text))


def test_control_receipt_alone():
    d = _d("איפה הקבלה?")
    assert "receipt_request" in d.tags and "קבלה" in _pre(d)


def test_control_plain_paid():
    assert "קבלה" not in _pre(_d("שילמתי 1200"))


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRR: מקצה לקצה — בעל העסק לא יודע שביקשו קבלה")
def test_end_to_end_paid_where_is_receipt(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200, איפה הקבלה?")
    assert "קבלה" in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_receipt_alone(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "איפה הקבלה?")
    assert "קבלה" in (out.get("owner_summary") or "").split("ההודעה:")[0]
