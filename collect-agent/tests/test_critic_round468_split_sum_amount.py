"""מבקר 468 · DDDDDDDDD — «העברתי 600+600» נרשם כ-600 ₪ (חלקי).

לקוח שמדווח על תשלום בשני חלקים («600+600», «600 ועוד 600», «I paid 600+600»)
על חוב של 1,200 ₪ מקבל «רשמנו שהעברתם חלק מהסכום (600 ₪)… נחזור לגבי היתרה»,
ולבעלים נשלח «שילם/ה חלק (600 ₪) מתוך 1,200 ₪» — החצי השני נבלע.
הצפוי: לסכם (1,200 ₪) או לא לחלץ סכום — לא לרשום חלקי של המחובר הראשון.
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


@pytest.mark.parametrize("text", ["העברתי 600+600", "שילמתי 600 ועוד 600", "I paid 600+600"])
def test_split_sum_not_first_addend(text):
    d = respond(text, _ctx())
    assert d.paid_agorot in (None, 120000)
    assert "(600 ₪)" not in (d.reply or "")


# ── מנהל 717: התיקון — מחוברים אחרי הסכום ששולם מסוכמים; כל מה שאינו מחובר ברור נשאר כמו קודם ──

from app.conversation import extract_paid_amount, normalize  # noqa: E402


def _ctx_cur(cur: str) -> Context:
    return Context(
        today=date(2026, 12, 7),
        business="סטודיו נוגה",
        customer_name="דנה לוי",
        payment_link="https://pay.example/x",
        policy=OwnerPolicy(approval_mode="safe_auto"),
        invoices=(OpenInvoice("1001", 120000, cur, date(2026, 11, 20)),),
    )


@pytest.mark.parametrize("text,want", [
    ("העברתי 600+600", 120000),
    ("שילמתי 600 ועוד 600", 120000),
    ("שילמתי 600 ועוד פעם 600", 120000),
    ("העברתי 600 פלוס 600 בביט", 120000),
    ("שילמתי 600 ₪ + 600 ₪", 120000),
    ("שילמתי 600 שקל ועוד 600 שקל", 120000),
    ("שילמתי 400+400+400", 120000),
    ("שילמתי 600.50+600.50", 120100),
    ("I paid 600+600", 120000),
    ("I paid 600 plus 600 nis", 120000),
    ("I paid 600 and another 600", 120000),
    ("שילמתי 300 ועוד 200", 50000),          # סכום המחוברים עדיין חלקי — 500, לא 300
])
def test_addends_are_summed(text, want):
    d = respond(text, _ctx())
    assert d.paid_agorot == want
    if want == 120000:
        assert "חלק (" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", [
    "שילמתי 600 ועוד 600 אשלם מחר",          # המחובר השני = יתרה עתידית
    "שילמתי 600, ועוד 600 בשבוע הבא",
    "שילמתי 600 ועוד 600 נשאר",
    "שילמתי 600 + 2 תשלומים",
    "שילמתי 600 +972501234567",              # טלפון, לא סכום
    "שילמתי 600 + 054-1234567",
    "שילמתי 600 + 15/12 אשלם",               # תאריך
    "שילמתי 600 ועוד לא קיבלתי קבלה",
    "שילמתי חצי, 600 + 600",                 # אחרי מילת חלקיות — כמו קודם
])
def test_non_addends_keep_first_amount(text):
    assert respond(text, _ctx()).paid_agorot == 60000


def test_addend_in_other_currency_not_summed():
    # «600 + 100 דולר» על חוב שקלי: לא נרשם סכום שקלי, ולבעלים לא מוצג «$700»
    d = respond("שילמתי 600 + 100 דולר", _ctx())
    assert d.paid_agorot is None
    assert "$700" not in (d.owner_summary or "")
    assert extract_paid_amount(normalize("שילמתי 600 ₪ + 100 דולר"), "ILS") == 60000


def test_thousand_multiplier_not_combined_with_addend():
    assert extract_paid_amount(normalize("שילמתי 2 אלף + 500"), "ILS") == 200000


def test_usd_debt_explicit_currency_on_both():
    d = respond("I paid $600 + $600", _ctx_cur("USD"))
    assert d.paid_agorot == 120000
