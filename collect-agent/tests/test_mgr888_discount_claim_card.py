"""מנהל 888 (מבקר 669 · NNNNNNNNNNNNNNNN): טענת תשלום «בניכוי הנחה» לא מדווחת לבעל העסק כתשלום מלא.
לפני: «שילמתי 1200 פחות 10% הנחה שסיכמנו» ⇒ «דנה כהן טוען/ת ששילם/ה 1,200 ₪» — בבנק 1,080, ובעל העסק לא יודע על
טענת ההנחה. עכשיו: כרטיס ⚠️ עם טענת ההנחה (והערכה כשנאמר אחוז אחד), תג discount_claim, פעולה, ו-paid_agorot ריק
(הסכום שהועבר לא ידוע — לא ממציאים). התשובה ללקוח לא מאשרת הנחה ולא משתנה.
"""
import pytest

from app.conversation import DISCOUNT_CLAIM_TAG, Intent, _discount_claimed_888, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


FULL_WITH_DISCOUNT = [
    "שילמתי 1200 פחות 10% הנחה שסיכמנו", "שילמתי עם ההנחה שהבטחתם", "שילמתי 1200 אחרי הנחה",
    "שילמתי בניכוי ההנחה", "שילמתי 1200 מינוס 10% הנחה", "שילמתי לפי ההנחה שסיכמנו", "שילמתי. ההנחה שסיכמנו ירדה",
    "I paid 1200 minus the 10% discount we agreed", "I paid with the discount",
    "I paid 1200 less the discount you promised", "I paid after the 10% discount", "I paid net of the discount",
]


@pytest.mark.parametrize("text", FULL_WITH_DISCOUNT)
def test_discount_claim_card(text):
    d = _d(text)
    pre = _pre(d)
    assert d.intent == Intent.PAID_CLAIM
    assert DISCOUNT_CLAIM_TAG in d.tags
    assert "ששילם/ה 1,200" not in pre and "הנחה" in pre and "1,200 ₪" in pre and "הושהו" in pre
    assert d.paid_agorot is None
    assert any("הנחה" in a for a in d.owner_actions)
    assert "הנחה" not in (d.reply or "")          # ללקוח לא מאשרים ולא מזכירים הנחה


@pytest.mark.parametrize("text,est", [("שילמתי 1200 פחות 10% הנחה שסיכמנו", "1,080 ₪"),
                                      ("I paid 1200 minus the 10% discount we agreed", "1,080 ₪"),
                                      ("שילמתי עם הנחה של 25 אחוז", "900 ₪")])
def test_estimate_when_single_percent(text, est):
    assert f"כ-{est}" in _pre(_d(text))


@pytest.mark.parametrize("text", ["שילמתי עם ההנחה שהבטחתם", "שילמתי 1200 בניכוי 5% הנחה ו-3% עמלה"])
def test_no_estimate_without_single_percent(text):
    pre = _pre(_d(text))
    assert DISCOUNT_CLAIM_TAG in _d(text).tags and "כ-" not in pre


@pytest.mark.parametrize("text,paid", [("שילמתי 1,080 אחרי ההנחה שסיכמנו", 108000),
                                       ("שילמתי 600 עם הנחה של 10 אחוז", 60000), ("שילמתי פחות 10% הנחה", None)])
def test_partial_keeps_amount_and_gets_note(text, paid):
    d = _d(text)
    assert "partial" in d.tags and DISCOUNT_CLAIM_TAG in d.tags and d.paid_agorot == paid
    assert "ששילם/ה חלק" in _pre(d) and "בניכוי הנחה" in _pre(d)
    assert sum("הנחה" in a for a in d.owner_actions) == 1


NOT_A_DISCOUNT_CLAIM = [
    "שילמתי 1200", "שילמתי", "שילמתי הכל, בלי הנחה", "שילמתי את החשבון, לא קיבלתי הנחה", "שילמתי. אפשר הנחה בפעם הבאה?",
    "שילמתי, תודה על ההנחה", "I paid in full, no discount", "I paid 1200 without any discount", "I paid 1200",
    "שילמתי 600", "I paid. can I get a discount next time?",
    "I paid 1200 with Discount bank transfer", "I paid via Discount Bank", "שילמתי דרך בנק דיסקונט",
]


@pytest.mark.parametrize("text", NOT_A_DISCOUNT_CLAIM)
def test_controls_unchanged(text):
    d = _d(text)
    assert DISCOUNT_CLAIM_TAG not in d.tags and "בניכוי הנחה" not in _pre(d)
    assert _discount_claimed_888(text) == (False, None)


def test_full_payment_card_unchanged():
    d = _d("שילמתי 1200")
    assert _pre(d).startswith("דנה כהן טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו עד שתבדקו.") and d.paid_agorot == 120000


def test_discount_request_is_not_a_paid_claim_card():
    # מבקר 593 — בקשת הנחה כתנאי נשארת כרטיס «בתנאי של הנחה», לא טענת תשלום
    d = _d("אם תעשו לי הנחה אשלם מחר")
    assert DISCOUNT_CLAIM_TAG not in d.tags and "conditional_discount" in d.tags


def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200 פחות 10% הנחה שסיכמנו")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "ששילם/ה 1,200" not in pre and "בניכוי הנחה" in pre and "1,080 ₪" in pre
