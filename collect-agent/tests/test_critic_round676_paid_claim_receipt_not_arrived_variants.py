"""מבקר 676 (UUUUUUUUUUUUUUUU 🟠): טענת תשלום + «הקבלה לא הגיעה» באנגלית / בלי ה׳ הידיעה ⇒ התלונה נבלעת (שארית 894).
894 תופס «שילמתי, הקבלה לא הגיעה», «paid, never got the invoice», «paid, no receipt yet» — אבל «paid, the receipt never
arrived», «paid, the invoice never came», «paid, receipt didn't arrive», «I paid, receipt not received yet»,
«paid, I still don't have the receipt», «שילמתי, עדיין אין קבלה», «שילמתי, קבלה עוד לא הגיעה»
⇒ PAID_CLAIM רגיל, tags בלי
receipt_request, בעל העסק רואה רק «טוען/ת ששילם/ה 1,200 ₪». לבד אותן תלונות ⇒ receipt_request.
בקרות: «paid, never got the invoice» / «שילמתי, הקבלה לא הגיעה» ⇒ receipt_request; «שילמתי, הקבלה הגיעה» /
«paid, receipt arrived thanks» / «paid, receipt not needed» ⇒ בלי.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUU — תלונה שהקבלה לא הגיעה נבלעת בטענת תשלום")
@pytest.mark.parametrize("text", ["paid, the receipt never arrived", "paid, the invoice never came",
                                  "paid, receipt didn't arrive", "I paid, receipt not received yet",
                                  "paid, I still don't have the receipt", "שילמתי, עדיין אין קבלה",
                                  "שילמתי, קבלה עוד לא הגיעה"])
def test_paid_claim_with_receipt_not_arrived_reaches_owner(text):
    d = _d(text)
    assert "receipt_request" in d.tags, (d.intent, d.tags, _pre(d))


@pytest.mark.parametrize("text", ["the receipt never arrived", "receipt not received yet",
                                  "I still don't have the receipt", "עדיין אין קבלה", "קבלה עוד לא הגיעה"])
def test_control_alone_is_caught(text):
    assert "receipt_request" in _d(text).tags


@pytest.mark.parametrize("text", ["paid, never got the invoice", "שילמתי, הקבלה לא הגיעה", "paid, no receipt yet"])
def test_control_894_phrasing(text):
    assert "receipt_request" in _d(text).tags


@pytest.mark.parametrize("text", ["שילמתי, הקבלה הגיעה", "paid, receipt arrived thanks", "paid, receipt not needed"])
def test_control_no_request(text):
    d = _d(text)
    assert "receipt_request" not in d.tags and "ביקש" not in _pre(d)


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUU — מקצה לקצה")
def test_end_to_end_receipt_never_arrived(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "paid, the receipt never arrived")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "ביקש" in pre, pre


def test_control_end_to_end_894_phrasing(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "paid, never got the invoice")
    assert "ביקש" in (out.get("owner_summary") or "").split("ההודעה:")[0]
