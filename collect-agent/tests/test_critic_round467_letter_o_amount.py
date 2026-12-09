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


@pytest.mark.xfail(strict=True, reason="מבקר 467 CCCCCCCCC — 12OO ⇒ 12 ₪")
@pytest.mark.parametrize("text", ["שילמתי 12OO", "שילמתי 12OO שקל"])
def test_letter_o_not_partial_12(text):
    d = respond(text, _ctx())
    assert d.paid_agorot in (None, 120000)
    assert "(12 ₪)" not in (d.reply or "")
