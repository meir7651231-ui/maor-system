"""מבקר 467 · CCCCCCCCC — «שילמתי 12OO» (האות O במקום אפס) נרשם כ-12 ₪.

לקוח שמקליד «12OO» או «5OO» (אות O לטינית במקום 0, טעות-מקלדת נפוצה)
מקבל תשובה «רשמנו שהעברתם חלק מהסכום (12 ₪)», ולבעלים נשלח
«שילם/ה חלק (12 ₪) מתוך 1,200 ₪» — סכום שגוי פי 100 שנכנס לרישום.
הצפוי: לא לרשום סכום חלקי שגוי — לפענח O כאפס (1,200 ₪) או לא לחלץ סכום.
"""

from datetime import date

import pytest

from app.conversation import Context, OpenInvoice, OwnerPolicy, respond


def _ctx() -> Context:
    return Context(
        today=date(2026, 12, 7),
        business="סטודיו נוגה",
        customer_name="דנה לוי",
        payment_link="https://pay.example/x",
        policy=OwnerPolicy(approval_mode="safe_auto"),
        invoices=(OpenInvoice("1001", 120000, "ILS", date(2026, 11, 20)),),
    )


@pytest.mark.parametrize("text", ["שילמתי 12OO", "שילמתי 12OO שקל"])
def test_letter_o_not_partial_12(text):
    d = respond(text, _ctx())
    assert d.paid_agorot in (None, 120000)
    assert "(12 ₪)" not in (d.reply or "")


# ── מנהל 716: התיקון — O בתוך מספר נקרא 0 (בנרמול), בלי לגעת במילים ──

from app.conversation import normalize  # noqa: E402


@pytest.mark.parametrize("text", ["שילמתי 12OO", "שילמתי 12oo שקל", "שילמתי ₪1,2OO", "I paid 12OO nis", "שילמתי 12O0"])
def test_letter_o_full_amount_is_1200(text):
    d = respond(text, _ctx())
    assert d.paid_agorot in (None, 120000)
    assert "(12 ₪)" not in (d.reply or "") and "(1 ₪)" not in (d.reply or "")
    assert "חלק (" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", ["שילמתי 5OO", "שילמתי 5oo שקל", "העברתי 5O0 ₪"])
def test_letter_o_partial_is_500_not_5(text):
    d = respond(text, _ctx())
    assert d.paid_agorot == 50000
    assert "(5 ₪)" not in (d.reply or "")


@pytest.mark.parametrize("raw,want", [
    ("שילמתי 12OO", "שילמתי 1200"),
    ("5oo שקל", "500 שקל"),
    ("₪1,2oo", "₪1,200"),
    # לא נוגעים: אות לטינית צמודה, גרש, שבר / תאריך, מילים רגילות
    ("a12o", "a12o"),
    ("3of 4", "3of 4"),
    ("2oz", "2oz"),
    ("5o'clock", "5o'clock"),
    ("10.1o", "10.1o"),
    ("12 or 13", "12 or 13"),
    ("12, ok", "12, ok"),
    ("שילמתי 1200", "שילמתי 1200"),
    ("שילמתי 1,200 שקל", "שילמתי 1,200 שקל"),
])
def test_letter_o_normalize_scope(raw, want):
    assert normalize(raw) == want
