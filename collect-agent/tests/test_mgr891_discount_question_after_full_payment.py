"""מנהל 891 (מבקר 672 · QQQQQQQQQQQQQQQQ, שארית 890): שילם מלא ותובע את ההנחה כשאלה / המתנה / בקשת הפרש.
לפני התיקון: «שילמתי 1200, איפה ההנחה?» ⇒ «ששילם/ה 1,200 ₪» בלי זכר לדרישה. עכשיו: אותו כרטיס ⚠️ של 890
(discount_missing_claim), הסכום ששולם נשאר, ושום הנחה / החזר לא מאושרים ללקוח.
"""
import pytest

from app.conversation import DISCOUNT_CLAIM_TAG, DISCOUNT_MISSING_TAG, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


ASKED = [
    "שילמתי 1200, איפה ההנחה?",
    "שילמתי 1200, מה עם ההנחה שהבטחתם?",
    "שילמתי 1200 ומה קורה עם ההנחה",
    "שילמתי 1200 ועדיין מחכה להנחה",
    "שילמתי 1200, אנחנו ממתינים להנחה",
    "שילמתי 1200, תחזירו את ההפרש של ההנחה",
    "שילמתי 1200, תחזירו לי את ההנחה",
    "I paid 1200, where's the discount you promised?",
    "I paid 1200, what about my 10% discount?",
    "I paid 1200 and I'm still waiting for my discount",
    "I paid 1200, please refund the discount",
]


@pytest.mark.parametrize("text", ASKED)
def test_discount_asked_after_full_payment_reaches_owner(text):
    d = _d(text)
    pre = _pre(d)
    assert d.intent.name == "PAID_CLAIM"
    assert DISCOUNT_MISSING_TAG in d.tags and DISCOUNT_CLAIM_TAG not in d.tags
    assert pre.startswith("⚠️") and "ששילם/ה 1,200 ₪" in pre and "הנחה" in pre
    assert "לא אישרתי ללקוח/ה הנחה או החזר" in pre and "ייתכן שהועבר פחות" not in pre
    assert d.paid_agorot == 120000
    reply = d.reply or ""
    assert "הנחה" not in reply and "החזר" not in reply and "זיכוי" not in reply


@pytest.mark.parametrize("text, expect", [
    ("שילמתי 1200, תחזירו את ההפרש של ההנחה", "מבקש/ת החזר."),
    ("I paid 1200, please refund the discount", "מבקש/ת החזר."),
    ("שילמתי 1200, איפה ההנחה?", "ייתכן שמצפה להחזר / זיכוי."),
])
def test_refund_wording_without_invented_amount(text, expect):
    pre = _pre(_d(text))
    assert expect in pre and "החזר של" not in pre, pre


@pytest.mark.parametrize("text", [
    "שילמתי 1200",
    "שילמתי 1200 ואני לא צריך הנחה",
    "שילמתי 1200, לא ביקשתי הנחה",
    "שילמתי 1200 והחבר שלי קיבל הנחה, למה אני לא?",
    "שילמתי 1200 אבל שכחתי לבקש את ההנחה",
    "שילמתי 1200, תודה על ההנחה",
    "I paid 1200 via Discount Bank",
])
def test_controls_no_missing_discount(text):
    assert DISCOUNT_MISSING_TAG not in _d(text).tags


def test_partial_payment_asking_where_discount_keeps_partial_card():
    d = _d("שילמתי 1000, איפה ההנחה?")
    assert "partial" in d.tags and DISCOUNT_MISSING_TAG in d.tags and d.paid_agorot == 100000
