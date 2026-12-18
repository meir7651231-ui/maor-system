"""מבקר 675 (TTTTTTTTTTTTTTTT 🟠): טענת תשלום + תלונה שהקבלה/החשבונית לא הגיעה בסדר מילים אחר ⇒ נבלעת (שארית 892/893).
892/893 תופסים «שילמתי 1200 ועדיין לא הגיעה קבלה», «שילמתי, לא הגיעה לי חשבונית», «שילמתי 1200, איפה הקבלה?» — אבל
כשהשם בא לפני הפועל או כשהמילה היא «חשבונית» ב«איפה»: «שילמתי, הקבלה לא הגיעה», «שילמתי, איפה החשבונית?», «שילמתי
ואין לי קבלה», «שילמתי, הקבלה שגויה», «paid, never got the invoice», «paid, where is the invoice?» ⇒ PAID_CLAIM רגיל,
tags ריקים, בעל העסק רואה רק «טוען/ת ששילם/ה 1,200 ₪». לבד, «אין לי קבלה» / «הקבלה שגויה» ⇒ receipt_request.
בקרות: «שילמתי 1200 ועדיין לא הגיעה קבלה» / «שילמתי 1200, איפה הקבלה?» ⇒ receipt_request;
«שילמתי, את הקבלה כבר קיבלתי» / «שילמתי, אל תשלחו קבלה» / «שילמתי 1200» ⇒ בלי.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTT — תלונת קבלה בסדר מילים אחר נבלעת בטענת תשלום")
@pytest.mark.parametrize("text", ["שילמתי, הקבלה לא הגיעה", "שילמתי, איפה החשבונית?", "שילמתי ואין לי קבלה",
                                  "שילמתי, הקבלה שגויה", "paid, never got the invoice",
                                  "paid, where is the invoice?"])
def test_paid_claim_with_receipt_complaint_reaches_owner(text):
    d = _d(text)
    assert "receipt_request" in d.tags or "invoice_fix" in d.tags, (d.intent, d.tags, _pre(d))


@pytest.mark.parametrize("text", ["אין לי קבלה", "הקבלה שגויה"])
def test_control_alone_is_caught(text):
    assert "receipt_request" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי 1200 ועדיין לא הגיעה קבלה", "שילמתי 1200, איפה הקבלה?",
                                  "שילמתי, לא הגיעה לי חשבונית"])
def test_control_892_893_phrasing(text):
    assert "receipt_request" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי, את הקבלה כבר קיבלתי", "שילמתי, אל תשלחו קבלה", "שילמתי 1200"])
def test_control_no_request(text):
    d = _d(text)
    assert "receipt_request" not in d.tags and "ביקש" not in _pre(d)


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTT — מקצה לקצה")
def test_end_to_end_receipt_did_not_arrive(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, הקבלה לא הגיעה")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "ביקש" in pre, pre


def test_control_end_to_end_893_phrasing(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, לא הגיעה לי חשבונית")
    assert "ביקש" in (out.get("owner_summary") or "").split("ההודעה:")[0]
