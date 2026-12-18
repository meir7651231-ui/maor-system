"""מבקר 671 (PPPPPPPPPPPPPPPP 🟠, שארית 888): שילם מלא ודורש את ההנחה שהובטחה ⇒ הדרישה נעלמת / מדווח הפוך.
מנהל 888 סימן «שילמתי בניכוי הנחה» ככרטיס ⚠️ (ייתכן שהועבר פחות). המקרה ההפוך — הלקוח שילם את כל 1,200 ₪ ותובע
את ההנחה שהובטחה לו (= החזר): «שילמתי 1200 אבל שכחתם את ההנחה» / «I paid 1200 but you forgot my discount» /
«שילמתי 1200 בלי ההנחה שהבטחתם, תחזירו לי 120» ⇒ לבעל העסק רק «ששילם/ה 1,200 ₪. התזכורות הושהו» — בלי זכר
לדרישת ההנחה/ההחזר. «שילמתי 1200 ולא קיבלתי את ההנחה שהבטחתם» ⇒ ⚠️ «ייתכן שהועבר פחות מהחוב» — הפוך מהמציאות.
בקרות: «שילמתי 1200» ⇒ «ששילם/ה 1,200» בלי הנחה; «שילמתי 1200 בניכוי ההנחה» ⇒ discount_claim (888).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPP: שילם מלא + דורש הנחה ⇒ נבלע / «הועבר פחות»")
@pytest.mark.parametrize("text", ["שילמתי 1200 אבל שכחתם את ההנחה", "I paid 1200 but you forgot my discount",
                                  "שילמתי 1200 בלי ההנחה שהבטחתם, תחזירו לי 120",
                                  "שילמתי 1200 ולא קיבלתי את ההנחה שהבטחתם"])
def test_paid_full_discount_demand_reaches_owner_correctly(text):
    pre = _pre(_d(text))
    assert "הנחה" in pre and "ייתכן שהועבר פחות" not in pre, pre


def test_control_plain_full_payment():
    pre = _pre(_d("שילמתי 1200"))
    assert "ששילם/ה 1,200" in pre and "הנחה" not in pre


def test_control_paid_net_of_discount():
    assert "discount_claim" in _d("שילמתי 1200 בניכוי ההנחה").tags


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPP: מקצה לקצה — דרישת ההחזר לא מגיעה לבעל העסק")
def test_end_to_end_refund_of_promised_discount(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200 בלי ההנחה שהבטחתם, תחזירו לי 120")
    assert "הנחה" in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_net_of_discount(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200 בניכוי ההנחה")
    assert "הנחה" in (out.get("owner_summary") or "").split("ההודעה:")[0]
