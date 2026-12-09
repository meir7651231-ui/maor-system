"""מנהל 721 — זמן עבר בספרדית / «לא קיבלתי» בגרמנית / חיווי בצרפתית אינם בקשת הסרה.

לפני התיקון: «No me enviaron la factura, no debo nada» («לא שלחו לי חשבונית, אני לא חייב/ת כלום») ⇒
הסרה לצמיתות בשקט, במקום מחלוקת דחופה לבעל העסק. אותו דבר «Ya no me escribe nadie»,
«Ich habe keine Nachrichten mehr bekommen», «vous ne m'envoyez plus les factures».
ובכיוון ההפוך: «no me llame» / «No manden nada» / «no me escriben más» לא זוהו כספרדית ⇒ התזכורות המשיכו.
"""

from datetime import date

import pytest

from app.conversation import (
    Context,
    Escalation,
    Intent,
    OpenInvoice,
    OwnerPolicy,
    Stop,
    respond,
)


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
    ("text", "hint", "urgent"),
    [
        ("No me enviaron la factura, no debo nada", "מחלוקת על החוב", True),
        ("Ya no me escribe nadie, estoy pagado", "טוען/ת ששילם/ה", False),
        ("ya no me escriben mas", None, False),
        ("Ich habe keine Nachrichten mehr bekommen", None, False),
        ("Seit Oktober habe ich keine Mahnungen mehr erhalten", None, False),
        ("vous ne m'envoyez plus les factures", None, False),
    ],
)
def test_statement_is_paused_not_removed(text, hint, urgent):
    d = respond(text, _ctx())
    assert d.intent == Intent.UNKNOWN
    assert d.stop == Stop.PAUSE
    assert d.reply is None and d.auto_send is False
    assert "הוסר/ה לצמיתות" not in d.owner_summary
    assert d.escalate == (Escalation.URGENT if urgent else Escalation.NORMAL)
    if hint:
        assert hint in d.owner_summary


@pytest.mark.parametrize(
    "text",
    [
        "no me enviaron la factura",
        "Usted no me envió la factura",
        "no me llamaron",
        "No me llamo Dana, número equivocado",
        "no me mandaron nada",
        "No me contactaron antes, ya pagué",
        "no me molesta, pago mañana",
        "no me escribieron",
        "Todavía no me enviaste el recibo",
    ],
)
def test_past_tense_never_removes(text):
    assert respond(text, _ctx()).stop != Stop.PERMANENT


@pytest.mark.parametrize(
    "text",
    [
        "no me llame",
        "No me llamen más",
        "no me escriban",
        "no me escribas más",
        "No me envíen más mensajes",
        "no me molesten",
        "no me contactes",
        "No me manden nada",
        "No me mandes nada más",
        "no me escriben mas por favor",
        "no me mande mas mensajes",
        # שפות אחרות — ללא שינוי
        "Bitte keine Nachrichten mehr",
        "Ich möchte keine SMS von Ihnen mehr",
        "Ne m'envoyez plus de messages",
        "ne m'écrivez plus",
    ],
)
def test_request_still_removes(text):
    d = respond(text, _ctx())
    assert d.intent == Intent.OPT_OUT
    assert d.stop == Stop.PERMANENT
    assert "לוודא בתרגום" in " ".join(d.owner_actions)


@pytest.mark.parametrize(
    "text",
    ["I called you, no answer", "please envie me the invoice", "no me llame Juan, me llamo Dana"],
)
def test_not_detected_as_spanish_request(text):
    d = respond(text, _ctx())
    assert d.stop == Stop.NONE
    assert "foreign_language" not in d.tags
