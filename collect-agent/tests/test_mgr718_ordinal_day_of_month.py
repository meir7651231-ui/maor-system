"""מנהל 718 (מבקר 469 EEEEEEEEE) — מספר סודר + «לחודש» = יום בחודש, לא יום-בשבוע.

היה: «אשלם בראשון לחודש» ⇒ promise_date = יום ראשון הקרוב ⇒ תזכורות שבועות לפני המועד שהובטח.
"""

from datetime import date

import pytest

from app.conversation import Context, Intent, OpenInvoice, OwnerPolicy, respond


def _ctx(today: date = date(2026, 12, 9)) -> Context:
    return Context(
        today=today,
        business="סטודיו נוגה",
        customer_name="דנה לוי",
        payment_link="https://pay.example/x",
        policy=OwnerPolicy(approval_mode="safe_auto"),
        invoices=(OpenInvoice("1001", 120000, "ILS", date(2026, 11, 20)),),
    )


@pytest.mark.parametrize(
    "text, digit_text",
    [
        ("אשלם בראשון לחודש", "אשלם ב-1 לחודש"),
        ("אשלם בשני לחודש", "אשלם ב-2 לחודש"),
        ("אשלם בראשון לחודש הבא", "אשלם ב-1 לחודש הבא"),
        ("אשלם עד השלישי בחודש", "אשלם עד ה-3 בחודש"),
        ("אשלם ביום הראשון לחודש", "אשלם ב-1 לחודש"),
        ("אעביר ברביעי לחודש", "אעביר ב-4 לחודש"),
        ("אשלם בחמישי לחודש הבא", "אשלם ב-5 לחודש הבא"),
        ("אשלם בשישי לחודש", "אשלם ב-6 לחודש"),
    ],
)
def test_ordinal_matches_digit(text, digit_text):
    """אותה תוצאה בדיוק כמו הספרה — תאריך, כוונה ונוסח."""
    a, b = respond(text, _ctx()), respond(digit_text, _ctx())
    assert a.intent == b.intent == Intent.PROMISE
    assert a.promise_date == b.promise_date
    assert a.reply == b.reply
    assert "13.12" not in a.reply and "14.12" not in a.reply


@pytest.mark.parametrize(
    "text, today, expected",
    [
        ("אשלם בראשון לחודש", date(2026, 12, 28), date(2027, 1, 1)),
        ("אשלם בשני לחודש", date(2026, 12, 28), date(2027, 1, 2)),
        ("אשלם בראשון לחודש הבא", date(2026, 12, 28), date(2027, 1, 1)),
        ("אשלם בעשירי לחודש", date(2026, 12, 9), date(2026, 12, 10)),
        ("אשלם בשביעי לחודש", date(2026, 11, 3), date(2026, 11, 7)),
        ("אשלם בשישי לחודש", date(2026, 11, 3), date(2026, 11, 6)),
    ],
)
def test_ordinal_exact_date(text, today, expected):
    assert respond(text, _ctx(today)).promise_date == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("אשלם ביום ראשון", date(2026, 12, 13)),
        ("אשלם בראשון", date(2026, 12, 13)),
        ("אשלם בשני הבא", date(2026, 12, 14)),
        ("אשלם ביום שני הקרוב", date(2026, 12, 14)),
        ("אשלם ביום ראשון בחודש הבא", date(2026, 12, 13)),   # בלי ה״א — נשאר יום-בשבוע, כמו קודם
    ],
)
def test_weekday_unchanged(text, expected):
    assert respond(text, _ctx()).promise_date == expected


def test_installment_ordinal_untouched():
    """«התשלום הראשון לחודש» — אין מילת יחס צמודה ⇒ לא מועד."""
    d = respond("שילמתי את התשלום הראשון לחודש", _ctx())
    assert d.intent == Intent.PAID_CLAIM and d.promise_date is None


def test_refusal_untouched():
    d = respond("לא אשלם בראשון לחודש", _ctx())
    assert d.intent != Intent.PROMISE and d.promise_date is None
