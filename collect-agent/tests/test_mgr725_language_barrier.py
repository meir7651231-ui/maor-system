"""מנהל 725 (מבקר 474 JJJJJJJJJ) — מחסום שפה מוצהר עוצר את התזכורות ומעביר לבעל העסק.

לפני התיקון: «אני לא מבינה עברית» / «אפשר ברוסית?» / «I don't speak Hebrew» ⇒ unknown + stop=NONE ⇒
התזכורות המשיכו בעברית. עכשיו: PAUSE + כרטיס «🌐 … העברית קשה לו/ה» בלי מענה אוטומטי.
המנוע כבר השהה / הסיר ⇒ ללא שינוי; הודעה בלי הצהרה כזאת ⇒ ללא שינוי.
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
        "אני לא מבינה עברית",
        "לא מדבר עברית",
        "אני לא קוראת עברית טוב",
        "אפשר ברוסית?",
        "אמא שלי לא יודעת לקרוא עברית, תכתבו לי בערבית",
        "אני לא מבינה עברית, כמה אני חייבת?",
        "I don't speak Hebrew",
        "I dont understand hebrew, what is this?",
        "sorry no hebrew",
    ],
)
def test_declared_barrier_pauses_and_goes_to_owner(text):
    d = respond(text, _ctx())
    assert d.stop is Stop.PAUSE and d.next_state is State.AWAITING_OWNER, d
    assert d.reply is None and not d.auto_send
    assert d.escalate is Escalation.NORMAL
    assert "language_barrier" in d.tags
    assert "🌐 דנה לוי" in (d.owner_summary or "") and "נדרש מענה אישי" in d.owner_summary
    assert "להשיב אישית בשפה שהלקוח/ה מבין/ה" in d.owner_actions


@pytest.mark.parametrize(
    ("text", "intent", "stop"),
    [
        ("אני לא מבינה עברית, תסירו אותי", Intent.OPT_OUT, Stop.PERMANENT),
        ("לא מבין עברית, שילמתי כבר", Intent.PAID_CLAIM, Stop.PAUSE),
    ],
)
def test_engine_already_stopped_is_unchanged(text, intent, stop):
    d = respond(text, _ctx())
    assert d.intent is intent and d.stop is stop
    assert "language_barrier" not in d.tags


@pytest.mark.parametrize(
    "text",
    [
        "אני לא מבינה למה קיבלתי את זה",
        "כמה אני חייבת?",
        "אני מבינה עברית מצוין, תודה",
        "למדתי ברוסית באוניברסיטה, אשלם מחר",
        "I speak Hebrew, call me",
        "אשלם מחר",
    ],
)
def test_no_declared_barrier_is_unchanged(text):
    assert "language_barrier" not in respond(text, _ctx()).tags
