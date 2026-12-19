"""מנהל 907 (מבקר 683 · BBBBBBBBBBBBBBBBB 🔴, רגרסיה של 905): מחסור כספי אישי אחרי טענת תשלום אינו יתרת חוב.
«שילמתי, חסר לי 300 לשכר דירה» / «I paid, I'm 300 short for rent» ⇒ לפני התיקון partial + «שולמו כ-900 ₪» לבעל העסק.
מחסור אישי = «חסר» + «לי / לנו» + סכום + מטרה או זמן שאינם התשלום; «I'm / we're N short» + «for / on <לא החוב>» / זמן.
כל מה שלא עומד בזה נשאר יתרה מוצהרת (905 / 899) — ננעל כאן כדי שהתיקון לא יבלע יתרות אמיתיות.
"""
import pytest

from app.conversation import respond, stated_remainder_905
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


PERSONAL = [
    "שילמתי, חסרים לי 300 לסוף החודש", "שילמתי, חסר לי 300 לשכר דירה", "שילמתי, ועכשיו חסר לי 300 לקניות",
    "שילמתי, חסר לי 300 ₪ לשכר דירה", "שילמתי, חסרים לנו 300 שקל לאוכל", "שילמתי, חסר לי 300 החודש",
    "שילמתי, חסר לי 300 בחשבון", "שילמתי, חסר לי 300 עד המשכורת", "שילמתי. חסר לי 300 לחשמל",
    "I paid, now I'm 300 short for rent", "I paid, I'm 300 short this month", "I paid, we're 300 short on rent",
    "I paid and now I am 300 NIS short for my groceries", "I paid, I'm 300 short until payday",
]
REMAINDER = [
    "שילמתי, חסר עוד 300", "שילמתי, נשאר עוד 300", "שילמתי, חסרים 300", "שילמתי, חסר לי 300",
    "שילמתי, חסר לי 300 לשלם", "שילמתי, חסר לי 300 לסגירת החוב", "שילמתי, חסר לי 300 להשלמת התשלום",
    "שילמתי, חסר לי עוד 300 לכם", "שילמתי, חסר לי 300 לחשבונית", "שילמתי, חסר לי 300 לתשלום המלא",
    "שילמתי, חסר לי 300 לצערי", "שילמתי, חסר 300 לשכר דירה", "שילמתי, נשאר לי 300 לשלם",
    "I paid, I'm 300 short", "I paid, 300 short", "I paid, 300 still missing", "I paid, I'm 300 short on the payment",
    "I paid, I'm 300 short for the invoice", "I paid, I'm 300 short on it", "I paid, I'm 300 short for now",
]


@pytest.mark.parametrize("text", PERSONAL)
def test_personal_shortfall_is_full_claim(text):
    d = _d(text)
    assert "partial" not in d.tags and "שולמו כ-" not in _pre(d) and "נשארו" not in _pre(d), (d.tags, _pre(d))
    assert "1,200" in _pre(d), _pre(d)


@pytest.mark.parametrize("text", REMAINDER)
def test_real_remainder_still_partial_with_amount(text):
    d = _d(text)
    assert "partial" in d.tags and "שולמו כ-900" in _pre(d), (d.tags, _pre(d))
    assert d.paid_agorot is None


@pytest.mark.parametrize("text", PERSONAL)
def test_unit_personal_none(text):
    from app.conversation import normalize
    assert stated_remainder_905(normalize(text)) is None


def test_end_to_end_personal_vs_remainder(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, חסר לי 300 לקניות")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חלק מתוך" not in pre and "1,200" in pre
