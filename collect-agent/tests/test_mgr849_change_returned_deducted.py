"""מנהל 849 (מבקר 635 FFFFFFFFFFFFFFF): עודף שכבר הוחזר מנוכה מהסכום שנאמר.
הבאג: חוב 1,200 ₪, «שילמתי 1300 וקיבלתי עודף 100» ⇒ paid 1,300 + overpaid_claim וכרטיס «ייתכן תשלום-יתר»,
אף שנטו שולם בדיוק החוב. עכשיו: הנטו מושווה לחוב, תג change_deducted, והכרטיס מציג את הסכום שנאמר, העודף והנטו.
עודף שעוד לא הוחזר / בקשה להחזר / «קיבלתי 100» בלי «עודף» — לא מנוכים (אות תשלום-היתר נשאר).
"""
import pytest

from app.conversation import CHANGE_DEDUCTED_TAG, _change_returned_849, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


EXACT = [
    ("שילמתי 1300 וקיבלתי עודף 100", 10000),
    ("שילמתי 1500 במזומן וקיבלתי 300 עודף", 30000),
    ("שילמתי 1300 והחזירו לי 100", 10000),
    ("שילמתי 1300, קיבלתי 100 בחזרה", 10000),
    ("שילמתי 1300 והחזרתם לי 100 ש\"ח", 10000),
    ("שילמתי 1,300 ₪ וקיבלתי עודף של 100 ₪", 10000),
    ("I paid 1300 and got 100 back in change", 10000),
    ("I paid 1300 and got 100 back", 10000),
    ("I paid 1300 and received change of 100", 10000),
]


@pytest.mark.parametrize("text,change", EXACT)
def test_change_deducted_exact(text, change):
    assert _change_returned_849(text) == change
    d = _d(text)
    assert d.paid_agorot == 120000
    assert "overpaid_claim" not in d.tags and "partial" not in d.tags
    assert CHANGE_DEDUCTED_TAG in d.tags


def test_card_shows_said_change_and_net():
    d = _d("שילמתי 1300 וקיבלתי עודף 100")
    assert "1,300 ₪" in d.owner_summary and "עודף 100 ₪" in d.owner_summary and "נטו 1,200 ₪" in d.owner_summary
    assert "תשלום-יתר" not in d.owner_summary


NOT_DEDUCTED = [
    "שילמתי 1300",
    "שילמתי 1300 ועוד לא קיבלתי עודף של 100",
    "שילמתי 1300 ולא החזירו לי 100",
    "שילמתי 1300 וקיבלתי 100",            # בלי «עודף / בחזרה»
    "שילמתי 1300, תחזירו לי 100",          # בקשה, לא עובדה
    "שילמתי 1300 ומגיע לי עודף 100",
    "שילמתי 1300 וקיבלתי קבלה 100",
    "I paid 1300 but didn't get 100 back",
    "שילמתי 1300 וקיבלתי עודף 100 וגם החזירו לי 50",   # שני אזכורים — לא מנחשים
]


@pytest.mark.parametrize("text", NOT_DEDUCTED)
def test_not_deducted_keeps_overpaid_signal(text):
    d = _d(text)
    assert d.paid_agorot == 130000
    assert "overpaid_claim" in d.tags and CHANGE_DEDUCTED_TAG not in d.tags


def test_net_still_over_debt_keeps_overpaid_with_net():
    d = _d("שילמתי 1400 וקיבלתי עודף 100")
    assert d.paid_agorot == 130000
    assert "overpaid_claim" in d.tags and CHANGE_DEDUCTED_TAG in d.tags


def test_net_below_debt_is_partial():
    d = _d("שילמתי 1300 וקיבלתי עודף 300")
    assert d.paid_agorot == 100000 and "partial" in d.tags


def test_change_not_smaller_than_paid_is_ignored():
    d = _d("שילמתי 1300 וקיבלתי עודף 1300")
    assert CHANGE_DEDUCTED_TAG not in d.tags


@pytest.mark.parametrize("text", ["שילמתי 1200", "שילמתי 1200 והצ'ק הוחזר", "שילמתי 600 בביט ו-600 בהעברה"])
def test_unrelated_unchanged(text):
    assert CHANGE_DEDUCTED_TAG not in _d(text).tags
    assert _change_returned_849(text) == 0
