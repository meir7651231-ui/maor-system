"""מנהל 1049 · הקשחה מעל תיקון המנוע למבקר 859 (`_MONTHLY_AFTER_859_RX`): מה שאחרי הקצב אינו תמיד סכום.

«אשלם כל חודש 12.11» ⇒ היה ₪12.11 לחודש («ביקש/ה 100 תשלומים») — זה תאריך. «אשלם כל חודש 100 אחוז» ⇒ היה ₪100 לחודש
(«ביקש/ה 12 תשלומים»). עכשיו שניהם בלי סכום חודשי (טיוטת ברירת המחדל). בקרות: הסכומים האמיתיים של 859 לא נפגעו.
"""
import pytest

from app.conversation import Intent, extract_monthly_amount, normalize, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אשלם כל חודש 12.11",
    "אשלם כל חודש 5.12",
    "אשלם כל חודש 100 אחוז",
    "אשלם כל חודש 100%",
    "I'll pay every month 100 percent",
    "אני משלמת כל חודש ב-10",
    "אשלם כל חודש 3 תשלומים",
    "אשלם כל חודשיים 300",
])
def test_not_an_amount(text):
    assert extract_monthly_amount(normalize(text)) is None


@pytest.mark.parametrize("text", ["אשלם כל חודש 12.11", "אשלם כל חודש 100 אחוז"])
def test_no_inflated_request(text):
    s = _d(text).owner_summary
    assert "ביקש/ה פריסה ל-" not in s and "מעל התקרה" not in s, s[:140]


def test_date_still_used_as_start():
    assert "החל מ-12.11" in _d("אשלם כל חודש 12.11").owner_summary


@pytest.mark.parametrize(("text", "want"), [
    ("אשלם כל חודש 300", 30000),
    ("אשלם כל חודש 300,50", 30050),
    ("אשלם כל חודש 300.50", 30050),
    ('אשלם כל חודש 12.50 ש"ח', 1250),
    ("אשלם כל חודש 45.50", 4550),
    ("אשלם בתשלומים של 1,200", 120000),
    ("אשלם כל חודש 50 שקל", 5000),
])
def test_real_amounts_kept(text, want):
    assert extract_monthly_amount(normalize(text)) == want


@pytest.mark.parametrize(("text", "n", "amt"), [
    ("אשלם כל חודש 300", 4, "300"),
    ("אשלם בכל חודש 300", 4, "300"),
    ("אשלם בתשלומים חודשיים של 300", 4, "300"),
    ("אפשר בתשלומים של 200?", 6, "200"),
    ('אשלם כל חודש 300 ש"ח', 4, "300"),
])
def test_stated_amount(text, n, amt):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST
    assert f"{n} תשלומים חודשיים של {amt} ₪" in d.owner_summary, d.owner_summary[:120]


def test_start_date_kept():
    assert "4 תשלומים חודשיים של 300 ₪, החל מ-13.11" in _d("אשלם כל חודש 300 החל מיום שישי").owner_summary
