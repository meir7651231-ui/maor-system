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


@pytest.mark.xfail(strict=True, reason="מבקר 468 DDDDDDDDD — 600+600 ⇒ 600 ₪")
@pytest.mark.parametrize("text", ["העברתי 600+600", "שילמתי 600 ועוד 600", "I paid 600+600"])
def test_split_sum_not_first_addend(text):
    d = respond(text, _ctx())
    assert d.paid_agorot in (None, 120000)
    assert "(600 ₪)" not in (d.reply or "")
