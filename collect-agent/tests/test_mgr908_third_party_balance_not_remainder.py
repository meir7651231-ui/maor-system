"""מנהל 908 (מבקר 684 · CCCCCCCCCCCCCCCCC 🔴, רגרסיה של 906): יתרה / חוב של מקום אחר אחרי טענת תשלום אינם יתרת
החוב לעסק. «שילמתי, יש עוד יתרה בחשבון הבנק» / «יש עוד חוב לביטוח לאומי» / «there's still a balance on the gift
card» ⇒ טענת תשלום רגילה (מלא), כמו לפני 906. כשלא ברור של מי היתרה — נשאר חלקי (הכלל של 907).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


THIRD_PARTY = [
    "שילמתי, יש לי עוד יתרה בכרטיס", "שילמתי, יש עוד יתרה בכרטיס האשראי", "שילמתי, יש עוד יתרה בחשבון הבנק",
    "שילמתי, יש לי עוד יתרה בבנק", "שילמתי, יש עוד יתרה בחשבון שלי", "שילמתי, יש לי עדיין יתרה בארנק",
    "שילמתי, יש לי עוד יתרה בביט", "שילמתי ויש לי עוד יתרה בעו\"ש", "שילמתי, יש עוד יתרה קטנה בכרטיס",
    "שילמתי, יש עוד חוב לביטוח לאומי", "שילמתי, יש לי עוד חוב למכולת", "שילמתי, יש לי עוד חוב לעירייה",
    "שילמתי, יש לי עוד חוב בבנק", "שילמתי, יש לי עוד חוב אצל רואה החשבון", "העברתי, יש לי עוד חוב למס הכנסה",
    "I paid, there's still a balance in my account", "I paid, there's still a balance on the gift card",
    "I paid, there's still a balance on my card", "I paid, still a balance in my bank account",
    "I paid, there's still a balance in the bank", "I paid, there's still a debt to the tax authority",
    "I paid, there is still some balance in my wallet",
]

STAYS_REMAINDER = [
    "שילמתי, יש עוד יתרה", "שילמתי, יש עוד חוב", "שילמתי, יש לי עוד חוב", "שילמתי, יש עוד יתרה בחשבון",
    "שילמתי, יש עוד יתרה בחשבון שלי אצלכם", "שילמתי, יש עוד יתרה בחשבונית", "שילמתי, יש עוד יתרה לתשלום",
    "שילמתי, יש עוד חוב לכם", "שילמתי, יש לי עוד חוב לעסק", "שילמתי, יש עוד חוב לשלם", "שילמתי, יש עוד חוב לצערי",
    "שילמתי, יש עוד חוב לחודש שעבר", "שילמתי, יש עוד חוב לא קטן", "שילמתי, יש עוד 300 לשלם",
    "I paid, there's still a balance", "I paid, there's still a balance on the account",
    "I paid, there's still a balance on my account", "I paid, there's still a balance on the invoice",
    "I paid, there's still a balance in my account with you", "I paid, there's still a debt to you",
    "I paid, still a balance of 300", "I paid, there's still a balance to pay",
]


@pytest.mark.parametrize("text", THIRD_PARTY)
def test_third_party_balance_is_plain_payment_claim(text):
    d = _d(text)
    assert "partial" not in d.tags and "חלק מתוך" not in _pre(d), (d.tags, _pre(d))
    assert "ששילם/ה 1,200 ₪" in _pre(d), (d.tags, _pre(d))


@pytest.mark.parametrize("text", STAYS_REMAINDER)
def test_own_debt_balance_stays_partial(text):
    assert "partial" in _d(text).tags, text


@pytest.mark.parametrize("text", ["שילמתי, אין עוד יתרה בכרטיס", "שילמתי, למה יש עוד יתרה בחשבון הבנק?",
                                  "I paid, why is there still a balance on my card?"])
def test_negation_and_question_unchanged(text):
    assert "partial" not in _d(text).tags


def test_end_to_end_third_party_then_own(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, יש לי עוד חוב למכולת")
    assert "חלק מתוך" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
