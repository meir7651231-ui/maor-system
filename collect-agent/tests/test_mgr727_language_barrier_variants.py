"""מנהל 727 (מבקר 475 KKKKKKKKK) — וריאציות של מחסום-שפה מוצהר עוצרות תזכורות ומעבירות לבעל העסק.

לפני התיקון: «עברית לא טוב» / «מבינה עברית רק קצת» / «Can you write in English?» / «¿Hablan español?» ⇒
unknown + stop=NONE ⇒ התזכורות המשיכו בעברית. עכשיו: PAUSE + כרטיס «🌐 … העברית קשה לו/ה», כמו ב-725.
«עברית קשה לי» נקרא קודם כקושי לשלם (טיוטת הצעת פריסה) — עכשיו מחסום שפה, אלא אם יש בהודעה גם קושי כספי.
בקשה לאנגלית כשלמנוע כבר יש טיוטת מענה («How much do I owe? English please») ⇒ המסלול האנגלי, ללא שינוי.
"""

from datetime import date

import pytest

from app.conversation import Context, Escalation, Intent, OpenInvoice, OwnerPolicy, State, Stop, respond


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
        "העברית שלי לא טובה",
        "העברית שלי חלשה",
        "העברית שלי לא כל כך טובה, מה זה?",
        "קשה לי בעברית",
        "עברית קשה לי",
        "קשה לי לקרוא עברית",
        "אני עולה חדשה, עברית קצת קשה לי",
        "מבינה עברית רק קצת",
        "אני מדבר רק קצת עברית",
        "בקושי מבינה עברית",
        "קצת עברית",
        "Can you write in English?",
        "English please",
        "in English, please",
        "Do you speak English?",
        "do you speak russian?",
        "please write in Russian",
        "my hebrew is not good",
        "my Hebrew is really bad, sorry",
        "Hebrew is hard for me",
        "I only speak a little hebrew",
        "¿Hablan español?",
        "en español por favor",
        "no hablo hebreo",
    ],
)
def test_barrier_variants_pause_and_go_to_owner(text):
    d = respond(text, _ctx())
    assert d.stop is Stop.PAUSE and d.next_state is State.AWAITING_OWNER, d
    assert d.reply is None and not d.auto_send
    assert d.escalate is Escalation.NORMAL
    assert "language_barrier" in d.tags
    assert "🌐 דנה לוי" in (d.owner_summary or "") and "נדרש מענה אישי" in d.owner_summary


@pytest.mark.parametrize(
    ("text", "intent", "stop"),
    [
        ("How much do I owe? English please", Intent.HOW_TO_PAY, Stop.NONE),
        ("Can you send me the invoice in English?", Intent.COPY_REQUEST, Stop.NONE),
        ("I paid already, English please", Intent.PAID_CLAIM, Stop.PAUSE),
        ("העברית שלי טובה, אשלם מחר", Intent.PROMISE, Stop.PAUSE),
        ("עברית לא טוב, תסירו אותי", Intent.OPT_OUT, Stop.PERMANENT),
        ("עברית קשה לי וגם קשה לי לשלם החודש", Intent.CANT_PAY, Stop.PAUSE),
        ("עברית קשה לי, אין לי כסף החודש", Intent.CANT_PAY, Stop.PAUSE),
        ("קשה לי לשלם החודש", Intent.CANT_PAY, Stop.PAUSE),
    ],
)
def test_engine_already_handled_is_unchanged(text, intent, stop):
    d = respond(text, _ctx())
    assert d.intent is intent and d.stop is stop, d
    assert "language_barrier" not in d.tags


@pytest.mark.parametrize(
    "text",
    [
        "לא מבינה את החשבונית",
        "אני מדברת עברית מצוין",
        "העברית שלי טובה",
        "שלחתם לי חשבונית בעברית ולא טוב לי הסכום",
        "הבן שלי כותב עברית טוב, הוא יטפל בזה",
        "לא טוב לי המחיר",
        "קשה לי להבין את הסכום",
        "Can you write the invoice number?",
        "English invoice please",
        "my English is not good",
        "I speak Hebrew and English",
        "hablamos mañana",
    ],
)
def test_no_barrier_is_unchanged(text):
    assert "language_barrier" not in respond(text, _ctx()).tags
