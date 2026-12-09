"""מנהל 719 (מבקר 470 FFFFFFFFF) — צרפתית / ספרדית / גרמנית בכתב לטיני.

לפני התיקון: בקשת הסרה בשפות האלה ⇒ unknown + stop=NONE ⇒ התזכורות ממשיכות.
אחרי: בקשת הסרה ⇒ הסרה לצמיתות (כמו «стоп» / «توقف»); הודעה אחרת בשפה ⇒ עצירה + העברה לבעל העסק.
אנגלית ועברית לא משתנות.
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
    foreign_language,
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
    ("text", "label"),
    [
        ("Je ne veux plus de messages", "צרפתית"),
        ("Je ne veux plus recevoir vos SMS", "צרפתית"),
        ("Arrêtez de m'écrire", "צרפתית"),
        ("Désabonnez-moi svp, je ne veux plus rien recevoir", "צרפתית"),
        ("no me escribas más", "ספרדית"),
        ("NO ME ESCRIBAS MAS", "ספרדית"),
        ("no quiero más mensajes", "ספרדית"),
        ("quiero darme de baja, no envien nada", "ספרדית"),
        ("Bitte keine Nachrichten mehr", "גרמנית"),
        ("Hören Sie auf mir zu schreiben", "גרמנית"),
        ("Bitte nicht mehr schreiben", "גרמנית"),
        ("no me escribas más, תודה", "ספרדית"),
    ],
)
def test_optout_is_permanent(text, label):
    d = respond(text, _ctx())
    assert d.intent is Intent.OPT_OUT
    assert d.stop is Stop.PERMANENT
    assert d.reply is None and d.auto_send is False
    assert label in d.owner_summary
    assert "foreign_language" in d.tags


@pytest.mark.parametrize(
    ("text", "lang", "hint", "urgent"),
    [
        ("J'ai payé", "fr", "טוען/ת ששילם/ה", False),
        ("J’ai déjà payé", "fr", "טוען/ת ששילם/ה", False),
        ("He pagado", "es", "טוען/ת ששילם/ה", False),
        ("ich habe bezahlt", "de", "טוען/ת ששילם/ה", False),
        ("Mi marido murió", "es", "הודעה על פטירה", True),
        ("mon avocat vous contactera, je ne dois rien", "fr", "פנייה לעו״ד", True),
        ("Ich habe nicht bestellt", "de", "מחלוקת על החוב", True),
        ("Je ne veux plus payer", "fr", None, False),
        ("ich habe keine Nachrichten bekommen", "de", None, False),
    ],
)
def test_other_message_pauses_and_hands_over(text, lang, hint, urgent):
    d = respond(text, _ctx())
    assert d.intent is Intent.UNKNOWN
    assert d.stop is Stop.PAUSE
    assert d.reply is None and d.auto_send is False
    assert f"lang:{lang}" in d.tags
    assert d.escalate is (Escalation.URGENT if urgent else Escalation.NORMAL)
    if hint:
        assert hint in d.owner_summary
    else:
        assert "ייתכן" not in d.owner_summary


@pytest.mark.parametrize(
    "text",
    [
        "merci", "gracias", "danke", "ok", "stop", "paid", "no problem", "no contact please",
        "I'll pay mehr tomorrow", "I paid mas o menos", "no me llames, I will pay",
        "no worries, I paid", "I can pay tomorrow", "please send me the invoice again",
        "אשלם מחר", "שילמתי, תודה", "להסיר", "merci אשלם מחר בבוקר בלי נדר",
    ],
)
def test_english_and_hebrew_are_not_latin_foreign(text):
    assert foreign_language(text) is None


def test_arabic_and_russian_unchanged():
    assert foreign_language("не пишите мне") == "ru"
    assert foreign_language("توقف") == "ar"
    assert respond("стоп", _ctx()).stop is Stop.PERMANENT
