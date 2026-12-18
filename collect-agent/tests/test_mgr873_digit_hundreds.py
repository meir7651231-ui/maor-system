"""מנהל 873 (מבקר 657 🟠 BBBBBBBBBBBBBBBB): «<ספרה> מאות» נקרא כיחידות.

באג (חוב 1,200 ₪): «העברתי 6 מאות» ⇒ partial 6 ₪ — הלקוח קיבל «רשמנו שהעברתם חלק מהסכום (6 ₪)»; «שילמתי 12 מאות» ⇒
«חלק (12 ₪)» ללקוח ששילם הכול. אותו דבר באנגלית («paid 6 hundred» ⇒ 6 ₪). עכשיו «N מאות» / «N hundred» (N = 1–99)
מומר לספרות ב-normalize ⇒ ההחלטה זהה לצורה «600».
"""
from __future__ import annotations

import pytest

from app.conversation import _DIGIT_HUNDREDS_EN_RX, _DIGIT_HUNDREDS_RX, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,agorot", [
    ("העברתי 6 מאות", 60000), ("שילמתי 3 מאות", 30000), ("שילמתי 12 מאות", 120000), ("שילמתי 6 מאות שקל", 60000),
    ("שילמתי 6 מאות ו-50", 65000), ("שילמתי 6 מאות וחמישים", 65000), ("שילמתי 6 מאות ועשרים וחמש", 62500),
    ("שילמתי אלף ו-2 מאות", 120000), ("שילמתי 2 אלף ו-3 מאות", 230000),
    ("paid 6 hundred", 60000), ("paid 12 hundred", 120000), ("I paid 6 hundred and fifty", 65000),
    ("paid 6 hundred and 50", 65000), ("paid 3 hundred shekels", 30000),
])
def test_digit_hundreds_amount(text, agorot):
    d = _d(text)
    assert d.intent.value == "paid_claim"
    assert d.paid_agorot == agorot


def test_full_amount_is_not_partial():
    """«שילמתי 12 מאות» על חוב 1,200 ₪ = מלוא החוב, לא «חלק (12 ₪)»."""
    assert "partial" not in _d("שילמתי 12 מאות").tags
    assert "partial" in _d("שילמתי 6 מאות").tags


@pytest.mark.parametrize("a,b", [
    ("שילמתי 6 מאות", "שילמתי 600"), ("אשלם 6 מאות מחר", "אשלם 600 מחר"), ("אפשר 3 מאות לחודש?", "אפשר 300 לחודש?"),
    ("שילמתי 6 מאות ב-3 תשלומים", "שילמתי 600 ב-3 תשלומים"),
    ("שילמתי 6 מאות ו-50 אגורות", "שילמתי 600 ו-50 אגורות"),
    ("שילמתי 6 מאות ו-3 תשלומים נשארו", "שילמתי 600 ו-3 תשלומים נשארו"),
    ("שילמתי 6 מאות ואשלם את השאר מחר", "שילמתי 600 ואשלם את השאר מחר"),
    ("שילמתי 6 מאות וחצי", "שילמתי 600 וחצי"),
    ("can I pay 3 hundred a month?", "can I pay 300 a month?"),
    ("paid 6 hundred and I will pay the rest tomorrow", "paid 600 and I will pay the rest tomorrow"),
    ("paid 6 hundred and a half", "paid 600 and a half"),
    ("paid 6 hundred and 3 payments left", "paid 600 and 3 payments left"),
])
def test_same_decision_as_digit_form(a, b):
    """הצורה «N מאות» = הצורה בספרות: אותה כוונה, אותו סכום, אותם תגים, אותה כוונה משנית."""
    da, db = _d(a), _d(b)
    assert (da.intent, da.paid_agorot, da.secondary, da.tags) == (db.intent, db.paid_agorot, db.secondary, db.tags)


@pytest.mark.parametrize("text", ["שילמתי 1.5 מאות", "שילמתי ב-12.6 מאות", "שילמתי 06 מאות", "שילמתי 600 מאות",
                                  "שילמתי מאות שקלים", "שילמתי 6 מאותיים", "paid 6 hundredth", "paid 1.5 hundred"])
def test_not_touched(text):
    """בקרה: חלק ממספר עשרוני / תאריך, אפס מוביל, 3 ספרות, «מאות» בלי ספרה, מילה ארוכה יותר ⇒ הכלל לא חל."""
    t = text.lower()
    assert not _DIGIT_HUNDREDS_RX.search(t) and not _DIGIT_HUNDREDS_EN_RX.search(t)


def test_tail_with_agorot_stays_agorot():
    assert _d("שילמתי 6 מאות ו-50 אגורות").paid_agorot == 60050


def test_end_to_end_customer_sees_600(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "העברתי 6 מאות")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "(600 ₪)" in body and "(6 ₪)" not in body
