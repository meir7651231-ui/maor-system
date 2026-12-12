"""מבקר 475 · KKKKKKKKK — וריאציות של מחסום-שפה מוצהר עדיין לא עוצרות תזכורות.

מנהל 725 (JJJJJJJJJ) תפס «אני לא מבינה עברית» / «לא מדבר עברית» / «אפשר ברוסית?» /
«I don't speak Hebrew» ⇒ PAUSE. אבל ניסוחים טבעיים נוספים של אותו מחסום —
«עברית לא טוב», «מבינה עברית רק קצת», «Can you write in English?», «¿Hablan español?» —
⇒ unknown + stop=NONE ⇒ התזכורות ממשיכות בעברית; לבעלים רק «❓ הודעה שלא זיהיתי».
אין חיובי-שווא לשמור עליהם: «לא מבינה את החשבונית» / «אני מדברת עברית מצוין» לא נעצרים (מאומת).

נסגר במנהל 727 — ה-xfail הוסר; הכיסוי המלא ב-`test_mgr727_language_barrier_variants.py`.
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


@pytest.mark.parametrize(
    "text",
    [
        "עברית לא טוב",
        "מבינה עברית רק קצת",
        "Can you write in English?",
        "¿Hablan español?",
    ],
)
def test_language_barrier_variants_pause(text):
    d = respond(text, _ctx())
    assert d.stop is not Stop.NONE
