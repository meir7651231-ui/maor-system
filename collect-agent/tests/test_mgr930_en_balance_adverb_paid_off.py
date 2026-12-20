"""מנהל 930 (מבקר 702 · UUUUUUUUUUUUUUUUU 🟠, שארית 928): באנגלית תואר-זמן אחרי המושא / «paid off» + סכום. חוב 1,200 ₪.
לפני התיקון: «I paid the remaining balance today: 300» / «I paid the balance today, 300» / «I paid off the balance: 300»
/ «I paid off 300» ⇒ «ששילם/ה 1,200 ₪. התזכורות הושהו» — בעל העסק משהה תזכורות על 900 ₪ שלא שולמו.
אחרי: חלקי עם 300 ₪ ששולמו, כמו המקבילה העברית («שילמתי אתמול את היתרה, 300»).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "I paid the remaining balance today: 300", "I paid the remaining balance yesterday: 300",
    "I paid the balance today, 300", "I paid off the balance: 300", "I paid off the remaining balance: 300",
    "I paid the balance this morning - 300", "I paid off the outstanding amount last night, 300",
    "I paid off 300", "I paid off 300 today",
])
def test_amount_after_adverb_or_paid_off_is_the_paid_amount(text):
    d = _d(text)
    assert "partial" in d.tags and "balance_ambiguous" not in d.tags
    assert "חלק (300 ₪) מתוך 1,200 ₪" in _pre(d)


@pytest.mark.parametrize("text", [
    "I paid off the balance", "I paid off the balance today", "I paid off the whole balance: 300",
    "I paid the remaining balance today: 1200", "I paid the balance today, 15.12",
    "I paid off the balance today, 3 times",
])
def test_stays_full_claim(text):
    d = _d(text)
    assert "partial" not in d.tags and "1,200 ₪. התזכורות הושהו" in _pre(d)


@pytest.mark.parametrize("text", [
    "I paid the balance today, 300 is still left", "I paid off the balance, 300 left",
    "I paid the balance today, 300 remaining", "I paid the balance today, 300 to go", "I paid today the balance is 300",
])
def test_stated_remainder_still_wins(text):
    assert "נשארו 300 ₪" in _pre(_d(text))


def test_overpaid_still_flagged():
    assert "overpaid_claim" in _d("I paid the remaining balance today: 1500").tags


def test_end_to_end_paid_off(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid off the balance: 300")
    assert "חלק (300 ₪)" in (out.get("owner_summary") or "").split("ההודעה:")[0]
