"""מבקר 470 · FFFFFFFFF — בקשת הסרה בצרפתית/ספרדית/גרמנית לא עוצרת תזכורות.

`foreign_language` מזהה רק כתב ערבי/קירילי ⇒ שם יש עצירה שמרנית (PAUSE)
ו-`_FOREIGN_STOP` מכבד «стоп»/«توقف». הודעה בשפה זרה בכתב לטיני
(«Je ne veux plus de messages», «no me escribas más», «Bitte keine Nachrichten mehr»)
נופלת למסלול האנגלי ⇒ intent=unknown, stop=NONE ⇒ התזכורות ממשיכות,
ולבעלים רק «❓ הודעה שלא זיהיתי». ציבור דובר צרפתית/ספרדית בישראל — גדול.
הצפוי: לפחות כמו ערבית/רוסית — לא להמשיך לשלוח (PAUSE או PERMANENT).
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


@pytest.mark.xfail(strict=True, reason="מבקר 470 FFFFFFFFF — הסרה בשפה לטינית זרה")
@pytest.mark.parametrize(
    "text",
    [
        "Je ne veux plus de messages",
        "no me escribas más",
        "Bitte keine Nachrichten mehr",
    ],
)
def test_latin_foreign_optout_stops_reminders(text):
    d = respond(text, _ctx())
    assert d.stop is not Stop.NONE
