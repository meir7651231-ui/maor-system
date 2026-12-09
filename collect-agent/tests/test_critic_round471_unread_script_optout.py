"""מבקר 471 · GGGGGGGGG — הודעה באמהרית (וגם פורטוגזית/איטלקית) לא עוצרת תזכורות.

ערבית/רוסית (מבקר 470 לפני כן גם צרפתית/ספרדית/גרמנית, מנהל 719) ⇒ PAUSE שמרני
ובקשת הסרה ⇒ PERMANENT. אבל הודעה שכולה בכתב געז (אמהרית — קהילה גדולה בישראל),
למשל «መልእክት አትላኩልኝ» («אל תשלחו לי הודעות») או «አቁሙ» («עצרו»), ⇒ unknown + stop=NONE
⇒ התזכורות ממשיכות; לבעלים רק «❓ הודעה שלא זיהיתי». כך גם «Não quero mais mensagens»
(פורטוגזית) ו-«Non voglio più messaggi» (איטלקית) — מחוץ לרשימת 719.
הצפוי: הודעה בכתב/שפה שהמנוע לא קורא ⇒ לפחות PAUSE, כמו ערבית/רוסית.
"""

from datetime import date

import pytest

from app.conversation import Context, OpenInvoice, OwnerPolicy, Stop, respond


def _ctx() -> Context:
    return Context(
        today=date(2026, 12, 9),
        business="סטודיו נוגה",
        customer_name="דנה לוי",
        payment_link="https://pay.example/x",
        policy=OwnerPolicy(approval_mode="safe_auto"),
        invoices=(OpenInvoice("1001", 120000, "ILS", date(2026, 11, 20)),),
    )


@pytest.mark.xfail(strict=True, reason="מבקר 471 GGGGGGGGG — אמהרית/פורטוגזית/איטלקית")
@pytest.mark.parametrize(
    "text",
    [
        "መልእክት አትላኩልኝ",
        "አቁሙ",
        "Não quero mais mensagens",
        "Non voglio più messaggi",
    ],
)
def test_unread_script_or_language_does_not_keep_sending(text):
    d = respond(text, _ctx())
    assert d.stop is not Stop.NONE
