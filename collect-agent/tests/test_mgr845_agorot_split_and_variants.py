"""מנהל 845 (מבקר 631 BBBBBBBBBBBBBBB 🟠): זנב אגורות לא סוגר את הסיכום; «ו-150 אגורות» ו«ו-0.50» נספרים.
חוב 1,200 ₪. לפני התיקון: «600 ו-50 אגורות ו-600» ⇒ partial 600.50 (הלקוח קיבל «חלק מהסכום» על 1,200.50);
«1200 ו-150 אגורות» / «1200 ו-0.50» ⇒ 1,200 בלי תג.
"""
import pytest

from app.conversation import extract_paid_amount, respond
from evals.harness import build_ctx


def _d(text, **inv):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן", **inv}))


@pytest.mark.parametrize("text,agorot", [
    ("שילמתי 600 ו-50 אגורות ו-600", 120050),
    ("שילמתי 600 ו-50 אגורות ועוד 600", 120050),
    ("שילמתי 600 ו-0.50 ו-600", 120050),
    ("שילמתי 1200 ו-150 אגורות", 120150),
    ("שילמתי 1200 ו-999 אגורות", 120999),
    ("שילמתי 1200 ו-0.50", 120050),
    ("שילמתי 1200 + 0.50", 120050),
    ("שילמתי 1200 ו-0.5", 120050),
    ("I paid 1200 and 0.50", 120050),
])
def test_overpaid_with_agorot(text, agorot):
    d = _d(text)
    assert d.paid_agorot == agorot and "overpaid_claim" in d.tags and "partial" not in d.tags, (d.paid_agorot, d.tags)


@pytest.mark.parametrize("text,agorot", [
    ("שילמתי 600 ו-50 אגורות ו-600 נשאר", 60050),          # יתרה — לא שולם
    ("שילמתי 600 ו-50 אגורות ו-600 אשלם מחר", 60050),      # עתיד
    ("שילמתי 600 ו-50 אגורות ו-2 צ'קים", 60050),           # לא סכום
    ("שילמתי 600 ו-50 אגורות ו-50 אגורות", 60050),         # זנב אגורות אחד בלבד
])
def test_stays_partial(text, agorot):
    d = _d(text)
    assert d.paid_agorot == agorot and "partial" in d.tags, (d.paid_agorot, d.tags)


@pytest.mark.parametrize("text,agorot", [
    ("שילמתי 1200 ו-0.50 ו-0.50", 120050),      # מחובר-אגורות אחד בלבד
    ("שילמתי 1200.50 ו-0.50", 120050),          # כבר יש אגורות — לא מוסיפים פעמיים
    ("שילמתי 1200 ו-0", 120000),
    ("שילמתי 1200 ו-05", 120000),               # אפס מוביל — לא סכום
    ("שילמתי 1200 ו-0521234567", 120000),       # טלפון
    ("שילמתי 1200 ו-0.50 נשאר", 120000),        # יתרה
    ("שילמתי 1200 ו-1000 אגורות", 120000),      # מעל 999 — לא מנחשים
    ("שילמתי 1200 ו-0.50 אגורות", 120000),      # חצי אגורה — לא מנחשים
    ("שילמתי 600 ו-600", 120000),
])
def test_unchanged(text, agorot):
    assert _d(text).paid_agorot == agorot


def test_foreign_debt_ignores_agorot_words():
    assert extract_paid_amount("שילמתי 1200 ו-150 אגורות", "USD") == 120000


def test_end_to_end_no_partial_reply(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 ו-50 אגורות ו-600")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
