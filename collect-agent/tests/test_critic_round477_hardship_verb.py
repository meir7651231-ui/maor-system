"""מבקר 477 · MMMMMMMMM — «אני מתקשה לשלם» לא מזוהה כקושי כלכלי.

«קשה לי לשלם» / «אין לי כסף כרגע» / «יש לנו קשיים כלכליים» ⇒ cant_pay + PAUSE + הצעת פריסה.
אבל הפועל «מתקשה / מתקשים» וניסוחים קרובים — «אני מתקשה לשלם», «אנחנו מתקשים לשלם»,
«מתקשה לשלם את כל הסכום», «נקלעתי לקשיים», «אני בקושי גומרת את החודש» —
⇒ intent=unknown, stop=NONE ⇒ בלי מענה, בלי הצעת פריסה, והתזכורות ממשיכות ללקוחה במצוקה.
הצפוי: כמו «קשה לי לשלם» — cant_pay (או לפחות PAUSE).
"""

from datetime import date

import pytest

from app.conversation import Context, Intent, OpenInvoice, OwnerPolicy, Stop, respond


def _ctx() -> Context:
    return Context(
        today=date(2026, 12, 9),
        business="סטודיו נוגה",
        customer_name="דנה לוי",
        payment_link="https://pay.example/x",
        policy=OwnerPolicy(approval_mode="safe_auto"),
        invoices=(OpenInvoice("1001", 120000, "ILS", date(2026, 11, 20)),),
    )


@pytest.mark.xfail(strict=True, reason="מבקר 477 MMMMMMMMM — «מתקשה לשלם»")
@pytest.mark.parametrize(
    "text",
    [
        "אני מתקשה לשלם",
        "אנחנו מתקשים לשלם",
        "מתקשה לשלם את כל הסכום",
        "נקלעתי לקשיים",
        "אני בקושי גומרת את החודש",
    ],
)
def test_hardship_verb_recognized(text):
    d = respond(text, _ctx())
    assert d.intent is Intent.CANT_PAY or d.stop is not Stop.NONE
