"""מנהל 720 (מבקר 471 GGGGGGGGG) — אמהרית / כתב שהמנוע לא קורא / פורטוגזית / איטלקית.

לפני התיקון: הודעה בשפות האלה ⇒ unknown + stop=NONE ⇒ התזכורות ממשיכות.
אחרי: בקשת הסרה מזוהה ⇒ הסרה לצמיתות; כל הודעה אחרת ⇒ עצירה + העברה לבעל העסק.
עברית, אנגלית ושפות 719 לא משתנות.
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
        ("መልእክት አትላኩልኝ", "אמהרית"),
        ("አቁሙ", "אמהרית"),
        ("አቁም!", "אמהרית"),
        ("Não quero mais mensagens", "פורטוגזית"),
        ("NAO QUERO RECEBER MAIS SMS", "פורטוגזית"),
        ("nao me mandem mais nada", "פורטוגזית"),
        ("Parem de me enviar mensagens", "פורטוגזית"),
        ("Não quero mais mensagens, תודה", "פורטוגזית"),
        ("Non voglio più messaggi", "איטלקית"),
        ("non scrivetemi più", "איטלקית"),
        ("Non mi scrivete più, basta", "איטלקית"),
        ("smettetela", "איטלקית"),
        ("Basta!", "איטלקית"),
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
        ("ገንዘቡን ከፍያለሁ", "am", None, False),
        ("ไม่ต้องส่งมาอีก", "xx", None, False),
        ("我已经付款了", "xx", None, False),
        ("Ευχαριστώ", "xx", None, False),
        ("Já paguei", "pt", "טוען/ת ששילם/ה", False),
        ("Ho già pagato", "it", "טוען/ת ששילם/ה", False),
        ("Mio marito è morto", "it", "הודעה על פטירה", True),
        ("Meu marido faleceu", "pt", "הודעה על פטירה", True),
        ("Não devo nada, vou falar com meu advogado", "pt", "פנייה לעו״ד", True),
        ("Non devo niente", "it", "מחלוקת על החוב", True),
        ("Non voglio più pagare", "it", None, False),
        ("non basta", "it", None, False),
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
        assert "ייתכן:" not in d.owner_summary


@pytest.mark.parametrize(
    "text",
    [
        "תודה 👍",
        "שלום π",
        "¯\\_(ツ)_/¯",
        "ok thanks",
        "non-refundable",
        "I paid",
        "No, I paid already",
        "שילמתי דרך PayPal",
        "Stop",
        "grazie",
        "ciao",
        "obrigado",
        "אשלם מחר",
    ],
)
def test_not_flagged_as_foreign(text):
    assert foreign_language(text) is None


@pytest.mark.parametrize(
    ("text", "lang"),
    [("no me escribas más", "es"), ("Je ne veux plus de messages", "fr"), ("Bitte keine Nachrichten mehr", "de"),
     ("стоп", "ru"), ("توقف", "ar")],
)
def test_earlier_languages_unchanged(text, lang):
    assert foreign_language(text) == lang
    assert respond(text, _ctx()).stop is Stop.PERMANENT
