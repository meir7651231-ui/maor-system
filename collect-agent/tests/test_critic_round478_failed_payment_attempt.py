"""מבקר 478 · NNNNNNNNN — ניסיון תשלום שנכשל לא מזוהה (או מסווג כ«מחלוקת»).

לקוחה שמנסה לשלם ונתקלת בתקלה — «הכרטיס נדחה», «ניסיתי לשלם וזה נכשל»,
«מופיעה שגיאה בתשלום» ⇒ intent=unknown, stop=NONE ⇒ בלי מענה, והתזכורות ממשיכות
עם אותו קישור לא-עובד; לבעלים רק «❓ הודעה שלא זיהיתי». «אתר התשלום לא עובד» ⇒
intent=dispute ⇒ לבעלים «🔴 חולק/ת על החוב» — סיווג שגוי של לקוחה שרוצה לשלם.
(«הקישור לא עובד» / «הלינק לא נפתח» ⇒ how_to_pay — נשלח אותו קישור שוב.)
הצפוי: תקלת-תשלום מזוהה — לא unknown ולא dispute.
"""

from datetime import date

import pytest

from app.conversation import Context, Intent, OpenInvoice, OwnerPolicy, respond


def _ctx() -> Context:
    return Context(
        today=date(2026, 12, 9),
        business="סטודיו נוגה",
        customer_name="דנה לוי",
        payment_link="https://pay.example/x",
        policy=OwnerPolicy(approval_mode="safe_auto"),
        invoices=(OpenInvoice("1001", 120000, "ILS", date(2026, 11, 20)),),
    )


@pytest.mark.xfail(strict=True, reason="מבקר 478 NNNNNNNNN — תקלת תשלום")
@pytest.mark.parametrize(
    "text",
    [
        "הכרטיס נדחה",
        "ניסיתי לשלם וזה נכשל",
        "מופיעה שגיאה בתשלום",
        "אתר התשלום לא עובד",
    ],
)
def test_failed_payment_attempt_recognized(text):
    d = respond(text, _ctx())
    assert d.intent not in (Intent.UNKNOWN, Intent.DISPUTE)
