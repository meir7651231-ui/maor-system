"""מבקר 469 · EEEEEEEEE — «אשלם בראשון לחודש» נקרא כ«יום ראשון».

«בראשון לחודש» / «בשני לחודש» / «בראשון לחודש הבא» = היום ה-1/ה-2 של החודש,
אבל המנוע קורא «ראשון»/«שני» כיום-בשבוע ⇒ promise_date = ראשון 13.12 / שני 14.12
והלקוח מקבל «רשמנו שהתשלום צפוי עד יום ראשון 13.12» — תזכורות שבועיים וחצי לפני
המועד שהובטח. «אשלם ב-1 לחודש» (ספרה) כבר נקרא נכון ⇒ 1.1.2027 + promise_over_limit.
הצפוי: כמו הספרה — לא יום-בשבוע.
"""

from datetime import date

import pytest

from app.conversation import Context, OpenInvoice, OwnerPolicy, respond


def _ctx() -> Context:
    return Context(
        today=date(2026, 12, 9),
        business="סטודיו נוגה",
        customer_name="דנה לוי",
        payment_link="https://pay.example/x",
        policy=OwnerPolicy(approval_mode="safe_auto"),
        invoices=(OpenInvoice("1001", 120000, "ILS", date(2026, 11, 20)),),
    )


@pytest.mark.xfail(strict=True, reason="מבקר 469 EEEEEEEEE — בראשון לחודש ⇒ יום ראשון")
@pytest.mark.parametrize(
    "text, weekday_date",
    [
        ("אשלם בראשון לחודש", date(2026, 12, 13)),
        ("אשלם בשני לחודש", date(2026, 12, 14)),
        ("אשלם בראשון לחודש הבא", date(2026, 12, 13)),
    ],
)
def test_ordinal_day_of_month_not_weekday(text, weekday_date):
    d = respond(text, _ctx())
    assert d.promise_date != weekday_date
    assert "יום ראשון 13.12" not in (d.reply or "")
    assert "יום שני 14.12" not in (d.reply or "")
