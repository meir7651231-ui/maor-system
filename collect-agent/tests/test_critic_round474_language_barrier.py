"""מבקר 474 · JJJJJJJJJ — «אני לא מבינה עברית» לא עוצר את התזכורות בעברית.

הודעה בכתב זר (רוסית/ערבית/געז, ועכשיו גם מילת-עצירה זרה בתוך עברית — מנהל 724) ⇒ PAUSE
ומענה אישי. אבל לקוח שכותב בעברית/באנגלית שהוא לא מבין עברית —
«אני לא מבינה עברית», «לא מדבר עברית», «אפשר ברוסית?», «I don't speak Hebrew» —
⇒ intent=unknown, stop=NONE ⇒ התזכורות ממשיכות להישלח **בעברית** למי שאמר שאינו קורא אותן,
ולבעלים רק «❓ הודעה שלא זיהיתי» (בלי סימון מחסום-שפה).
הצפוי: מחסום שפה מוצהר ⇒ לפחות PAUSE + העברה לבעלים, כמו הודעה בשפה זרה.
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


@pytest.mark.xfail(strict=True, reason="מבקר 474 JJJJJJJJJ — מחסום שפה מוצהר")
@pytest.mark.parametrize(
    "text",
    [
        "אני לא מבינה עברית",
        "לא מדבר עברית",
        "אפשר ברוסית?",
        "I don't speak Hebrew",
    ],
)
def test_declared_language_barrier_pauses(text):
    d = respond(text, _ctx())
    assert d.stop is not Stop.NONE
