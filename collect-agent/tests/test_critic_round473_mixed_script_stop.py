"""מבקר 473 · IIIIIIIII — «стоп» בתוך הודעה שרובה עברית לא עוצר תזכורות.

`_FOREIGN_STOP` («стоп» / «توقف» …) נבדק רק כש-`foreign_language` מחזיר ar/ru — כלומר כשיש
יותר אותיות ערביות/קיריליות מעבריות. לקוחה דוברת רוסית שכותבת
«стоп, אני לא מבינה עברית» (4 אותיות קיריליות מול 15 עבריות) ⇒ intent=unknown, stop=NONE ⇒
התזכורות ממשיכות; לבעלים רק «❓ הודעה שלא זיהיתי». כך גם «стоп תפסיקו» (ו-«תפסיקו» לבד ⇒ PERMANENT!).
«STOP תודה» / «stop לא רוצה הודעות» (לטינית) ⇒ PERMANENT — רק הכתב הזר נבלע.
הצפוי: מילת-עצירה זרה מוכרת ⇒ עצירה גם כשרוב ההודעה עברית.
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


@pytest.mark.xfail(strict=True, reason="מבקר 473 IIIIIIIII — стоп + עברית")
@pytest.mark.parametrize(
    "text",
    ["стоп, אני לא מבינה עברית", "стоп תפסיקו", "توقف، אני לא מבין"],
)
def test_foreign_stop_word_in_mostly_hebrew_message(text):
    d = respond(text, _ctx())
    assert d.stop is not Stop.NONE
