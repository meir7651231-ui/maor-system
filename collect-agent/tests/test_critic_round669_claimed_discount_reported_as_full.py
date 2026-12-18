"""מבקר 669 (NNNNNNNNNNNNNNNN 🟠): «שילמתי 1200 פחות 10% הנחה שסיכמנו» ⇒ לבעל העסק «שילם/ה 1,200 ₪».
החוב 1,200 ₪. «שילמתי 1200 פחות 10% הנחה שסיכמנו» / «I paid 1200 minus the 10% discount we agreed» ⇒ PAID_CLAIM עם
paid=1,200, ולבעל העסק: «דנה כהן טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» — בפועל הועברו 1,080 ₪ והלקוח טוען להנחה
שבעל העסק אולי לא נתן. «שילמתי עם ההנחה שהבטחתם» ⇒ אותו «ששילם/ה 1,200 ₪». בעל העסק יראה בבנק 1,080 בלי לדעת על
טענת ההנחה; ללקוח «תודה… עצרנו את התזכורות».
בקרות: «שילמתי 1,080 אחרי ההנחה שסיכמנו» ⇒ חלקי 1,080 (partial); «שילמתי 1200» ⇒ 1,200 ₪.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNN: טענת הנחה ⇒ «ששילם/ה 1,200 ₪» לבעל העסק")
@pytest.mark.parametrize("text", ["שילמתי 1200 פחות 10% הנחה שסיכמנו", "I paid 1200 minus the 10% discount we agreed",
                                  "שילמתי עם ההנחה שהבטחתם"])
def test_claimed_discount_not_reported_as_full_payment(text):
    assert "ששילם/ה 1,200" not in _pre(_d(text)), _pre(_d(text))


def test_control_explicit_discounted_amount_is_partial():
    d = _d("שילמתי 1,080 אחרי ההנחה שסיכמנו")
    assert d.paid_agorot == 108000 and "partial" in d.tags


def test_control_full_payment():
    assert "ששילם/ה 1,200" in _pre(_d("שילמתי 1200"))


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNN: מקצה לקצה — «ששילם/ה 1,200 ₪»")
def test_end_to_end_discount_claim(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200 פחות 10% הנחה שסיכמנו")
    assert "ששילם/ה 1,200" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_full(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200")
    assert "ששילם/ה 1,200" in (out.get("owner_summary") or "").split("ההודעה:")[0]
