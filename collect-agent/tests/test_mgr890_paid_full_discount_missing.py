"""מנהל 890 (מבקר 671 · PPPPPPPPPPPPPPPP, שארית 888): שילם מלא ותובע הנחה שהובטחה ולא נוכתה.
לפני התיקון: «שילמתי 1200 אבל שכחתם את ההנחה» ⇒ «ששילם/ה 1,200 ₪» בלי זכר לדרישה; «…ולא קיבלתי את ההנחה
שהבטחתם» ⇒ ⚠️ «ייתכן שהועבר פחות» (הפוך). עכשיו: תג discount_missing_claim, הסכום ששולם נשאר כפי שנטען,
הדרישה (וסכום ההחזר אם נאמר) עולים לבעל העסק, ושום הנחה / החזר לא מאושרים ללקוח.
"""
import pytest

from app.conversation import DISCOUNT_CLAIM_TAG, DISCOUNT_MISSING_TAG, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


MISSING = [
    "שילמתי 1200 אבל שכחתם את ההנחה",
    "שילמתי 1200 ושכחתם את ההנחה",
    "שילמתי 1200. שכחתם את ההנחה?",
    "שילמתי 1200 בלי ההנחה שהבטחתם, תחזירו לי 120",
    "שילמתי 1200 בלי ההנחה שסיכמנו",
    "שילמתי 1200 ולא קיבלתי את ההנחה שהבטחתם",
    "שילמתי 1200, לא קיבלתי את ההנחה",
    "שילמתי הכל ושכחתם להוריד לי את ההנחה, תחזירו לי את ההפרש",
    "שילמתי 1200 ולא נתתם לי את ההנחה",
    "I paid 1200 but you forgot my discount",
    "I paid 1200, didn't get the discount you promised, please refund 120",
    "I paid 1200 and you didn't apply the 10% discount",
    "I paid 1200 without the discount you promised",
]


@pytest.mark.parametrize("text", MISSING)
def test_full_payment_with_missing_discount_reaches_owner(text):
    d = _d(text)
    pre = _pre(d)
    assert d.intent.name == "PAID_CLAIM"
    assert DISCOUNT_MISSING_TAG in d.tags and DISCOUNT_CLAIM_TAG not in d.tags
    assert pre.startswith("⚠️") and "ששילם/ה 1,200 ₪" in pre and "לא נוכתה" in pre
    assert "ייתכן שהועבר פחות" not in pre
    assert "לא אישרתי ללקוח/ה הנחה או החזר" in pre and "התזכורות הושהו" in pre
    assert d.paid_agorot == 120000                       # שילם מלא — הסכום הנטען לא נמחק
    assert any("לבדוק אם סוכמה הנחה" in a for a in d.owner_actions)


@pytest.mark.parametrize("text", MISSING)
def test_reply_does_not_promise_discount_or_refund(text):
    reply = _d(text).reply or ""
    assert "הנחה" not in reply and "החזר" not in reply and "זיכוי" not in reply


@pytest.mark.parametrize("text, expect", [
    ("שילמתי 1200 בלי ההנחה שהבטחתם, תחזירו לי 120", "מבקש/ת החזר של 120 ₪."),
    ("I paid 1200, didn't get the discount you promised, please refund 120", "מבקש/ת החזר של 120 ₪."),
    ("שילמתי הכל ושכחתם להוריד לי את ההנחה, תחזירו לי את ההפרש", "מבקש/ת החזר."),
    ("שילמתי 1200 אבל שכחתם את ההנחה", "ייתכן שמצפה להחזר / זיכוי."),
])
def test_refund_request_wording(text, expect):
    pre = _pre(_d(text))
    assert expect in pre, pre
    if "של 120" not in expect:
        assert "החזר של" not in pre                      # לא ממציאים סכום החזר


def test_two_refund_amounts_are_not_guessed():
    pre = _pre(_d("שילמתי 1200 ושכחתם את ההנחה, תחזירו לי 120 או תזכו אותי 100"))
    assert "מבקש/ת החזר." in pre and "החזר של" not in pre


def test_partial_payment_with_missing_discount_keeps_partial_card():
    d = _d("שילמתי 1000 אבל שכחתם את ההנחה")
    pre = _pre(d)
    assert "partial" in d.tags and DISCOUNT_MISSING_TAG in d.tags and DISCOUNT_CLAIM_TAG not in d.tags
    assert "חלק (1,000 ₪) מתוך 1,200 ₪" in pre and "לא נוכתה" in pre and d.paid_agorot == 100000


@pytest.mark.parametrize("text", [
    "שילמתי 1200",
    "שילמתי 1200 בלי הנחה",                  # ניטרלי — הנחה לא מיודעת
    "שילמתי 1200, לא קיבלתי הנחה",
    "שילמתי 1200 without a discount",
    "I paid 1200, no discount",
])
def test_control_neutral_no_discount_stays_plain(text):
    d = _d(text)
    assert DISCOUNT_MISSING_TAG not in d.tags and DISCOUNT_CLAIM_TAG not in d.tags
    assert "ששילם/ה 1,200 ₪. התזכורות הושהו" in _pre(d) and d.paid_agorot == 120000


@pytest.mark.parametrize("text", ["שילמתי 1200 בניכוי ההנחה", "שילמתי 1200 פחות 10% הנחה שסיכמנו",
                                  "שילמתי עם ההנחה שהבטחתם", "I paid 1200 minus the 10% discount we agreed"])
def test_control_net_of_discount_still_888(text):
    d = _d(text)
    assert DISCOUNT_CLAIM_TAG in d.tags and DISCOUNT_MISSING_TAG not in d.tags
    assert "ייתכן שהועבר פחות" in _pre(d)


def test_control_partial_net_of_discount_still_888():
    d = _d("שילמתי 1080 אחרי ההנחה שסיכמנו")
    assert "partial" in d.tags and DISCOUNT_CLAIM_TAG in d.tags and DISCOUNT_MISSING_TAG not in d.tags


@pytest.mark.parametrize("text", ["אפשר הנחה?", "תנו לי הנחה ואשלם", "שכחתם את ההנחה"])
def test_control_not_a_payment_claim_is_not_tagged(text):
    assert DISCOUNT_MISSING_TAG not in _d(text).tags


def test_end_to_end_refund_demand_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 1200 בלי ההנחה שהבטחתם, תחזירו לי 120")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "לא נוכתה" in pre and "החזר של 120 ₪" in pre and "ייתכן שהועבר פחות" not in pre


def test_dispute_route_still_quotes_the_message_to_owner():
    # «ללא ההנחה שסיכמנו» מסווג כמחלוקת (מסלול ישן) — הדרישה לא נבלעת: ההודעה מצוטטת לבעל העסק.
    d = _d("שילמתי 1200 ללא ההנחה שסיכמנו")
    assert d.intent.name in ("DISPUTE", "PAID_CLAIM") and "הנחה" in (d.owner_summary or "")
