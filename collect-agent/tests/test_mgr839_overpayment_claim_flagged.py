"""מנהל 839 (מבקר 625 VVVVVVVVVVVVVV): טענת תשלום **מעל** החוב — הסיכום לבעל העסק מציג את הסכום שנאמר,
עם תג `overpaid_claim` ופעולה «לבדוק כמה התקבל בפועל לפני שמסמנים». התשובה ללקוח זהה לתשלום מדויק.
ננעל גם מה שלא משתנה: תשלום מדויק, חלקי, «שילמתי הכל», מילת-חלקיות עם סכום גבוה, חוב במטבע מעורב.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CHECK_FIRST = "לבדוק בבנק/בסליקה כמה התקבל בפועל לפני שמסמנים בחשבונית ירוקה"
MARK = "לבדוק בבנק/בסליקה ולסמן בחשבונית ירוקה"


def _d(text, **kw):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **kw}))


@pytest.mark.parametrize("text,claimed", [
    ("שילמתי 2400", "2,400"), ("שילמתי 1300", "1,300"), ("I paid 12000", "12,000"), ("העברתי 1,500 ש\"ח", "1,500")])
def test_overpayment_flagged(text, claimed):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM
    assert "overpaid_claim" in d.tags and "partial" not in d.tags
    assert claimed in d.owner_summary and "1,200" in d.owner_summary and "יותר מהחוב" in d.owner_summary
    assert CHECK_FIRST in d.owner_actions and MARK not in d.owner_actions


def test_reply_to_customer_same_as_exact_payment():
    assert _d("שילמתי 2400").reply == _d("שילמתי 1200").reply
    assert "2,400" not in _d("שילמתי 2400").reply


@pytest.mark.parametrize("text", ["שילמתי 1200", "שילמתי הכל", "שילמתי", "שילמתי 600", "שילמתי חלק"])
def test_not_overpayment_unchanged(text):
    d = _d(text)
    assert "overpaid_claim" not in d.tags
    assert MARK in d.owner_actions and CHECK_FIRST not in d.owner_actions
    assert "⚠️" not in d.owner_summary


def test_exact_summary_bit_identical():
    assert _d("שילמתי 1200").owner_summary.startswith("דנה כהן טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו עד שתבדקו.")


def test_partial_word_with_high_amount_stays_partial():
    d = _d("שילמתי חלק, 2400")
    assert "partial" in d.tags and "overpaid_claim" not in d.tags
