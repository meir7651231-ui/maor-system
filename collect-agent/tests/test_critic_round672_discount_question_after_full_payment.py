"""מבקר 672 (QQQQQQQQQQQQQQQQ 🟠, שארית 890): שילם מלא ושואל «איפה ההנחה?» ⇒ לבעל העסק רק «ששילם/ה 1,200 ₪».
מנהל 890 סימן «שילמתי 1200 אבל שכחתם את ההנחה» / «…לא קיבלתי את ההנחה» ככרטיס ⚠️ discount_missing_claim, אבל כשהדרישה
מנוסחת כשאלה / המתנה / בקשת הפרש: «שילמתי 1200, איפה ההנחה?», «שילמתי 1200, מה עם ההנחה שהבטחתם?», «שילמתי 1200
ועדיין מחכה להנחה», «שילמתי 1200, תחזירו את ההפרש של ההנחה», «I paid 1200, where's the discount you promised?» ⇒
«דנה כהן טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו» — בלי זכר להנחה / להחזר שהלקוח תובע.
בקרות: «שילמתי 1200 אבל שכחתם את ההנחה» ⇒ discount_missing_claim (890); «שילמתי 1200» ⇒ בלי הנחה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQ: «איפה ההנחה?» אחרי תשלום מלא ⇒ נבלע")
@pytest.mark.parametrize("text", ["שילמתי 1200, איפה ההנחה?", "שילמתי 1200, מה עם ההנחה שהבטחתם?",
                                  "שילמתי 1200 ועדיין מחכה להנחה", "שילמתי 1200, תחזירו את ההפרש של ההנחה",
                                  "I paid 1200, where's the discount you promised?"])
def test_discount_question_after_full_payment_reaches_owner(text):
    assert "הנחה" in _pre(_d(text)), _pre(_d(text))


def test_control_890_phrase():
    assert "discount_missing_claim" in _d("שילמתי 1200 אבל שכחתם את ההנחה").tags


def test_control_plain_payment():
    assert "הנחה" not in _pre(_d("שילמתי 1200"))


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQ: מקצה לקצה — «איפה ההנחה?» לא מגיע לבעל העסק")
def test_end_to_end_where_is_discount(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200, מה עם ההנחה שהבטחתם?")
    assert "הנחה" in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_890(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200 אבל שכחתם את ההנחה")
    assert "הנחה" in (out.get("owner_summary") or "").split("ההודעה:")[0]
