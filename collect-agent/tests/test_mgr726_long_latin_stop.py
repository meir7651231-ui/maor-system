"""מנהל 726 (ℹ️ של 725) — ביטוי-עצירה לטיני בהודעה לטינית ארוכה שלא זוהתה כשפה, ותיקון-שם שאינו בקשת הסרה.

לפני התיקון: «no mas emails please» (4+ מילים, בלי עברית, לא מזוהה כספרדית) ⇒ unknown + stop=NONE ⇒ התזכורות
המשיכו; «no me llame Juan, אני דנה» ⇒ הסרה לצמיתות בטעות; «הזמנתי ב-Arrêtez Café» ⇒ הסרה לצמיתות בטעות.
עכשיו: ביטוי-עצירה ⇒ הסרה (או הערה לבעלים כשהמנוע כבר השהה); «no me llame <שם>» ושם עסק ⇒ ללא עצירה.
"""

from datetime import date

import pytest

from app.conversation import Context, Intent, OpenInvoice, OwnerPolicy, Stop, respond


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
        ("no mas emails please", "ספרדית"),
        ("no mas emails about this invoice please", "ספרדית"),
        ("please no mas sms to this number", "ספרדית"),
        ("hey guys, plus de messages please, thank you", "צרפתית"),
        ("please abmelden me from this list right now", "גרמנית"),
        ("désabonnez-moi from this list please", "צרפתית"),
        ("no me llame más, אני לא מבינה", "ספרדית"),
        ("no me llamen, אני לא מבינה עברית", "ספרדית"),
        ("no me llamen por favor, אני לא מבינה", "ספרדית"),
        ("Arrêtez! אני לא מבין מה אתם רוצים", "צרפתית"),
        ("Bitte Abmelden, אני לא מבין", "גרמנית"),
        ("Désabonnez-moi", "צרפתית"),
    ],
)
def test_long_latin_stop_phrase_removes(text, label):
    d = respond(text, _ctx())
    assert d.intent is Intent.OPT_OUT
    assert d.stop is Stop.PERMANENT
    assert d.auto_send is False and d.reply is None
    assert label in d.owner_summary
    assert "לוודא בתרגום שזו אכן בקשת הסרה" in d.owner_actions


@pytest.mark.parametrize(
    "text",
    [
        "no mas emails please, I already paid",
        "I ordered at the cafe and paid already, plus de messages please",
    ],
)
def test_engine_already_paused_keeps_decision_with_note(text):
    d = respond(text, _ctx())
    assert d.stop is Stop.PAUSE
    assert d.auto_send is False
    assert "foreign_stop_word" in d.tags
    assert "בקשת עצירה" in d.owner_summary


@pytest.mark.parametrize(
    "text",
    [
        "no me llame Juan, me llamo Dana",
        "no me llame Juan, אני דנה",
        "No me llame Juan por favor, soy Dana",
        "no me llamen Dana, אני נועה",
        "I ordered at Arrêtez Café last week",
        "הזמנתי ב-Arrêtez Café בשבוע שעבר",
        "מה עם ההזמנה מ-Basta Pasta? עוד לא קיבלתי",
    ],
)
def test_name_correction_and_business_name_do_not_remove(text):
    d = respond(text, _ctx())
    assert d.stop is not Stop.PERMANENT
    assert "foreign_stop_word" not in d.tags
    assert "foreign_language" not in d.tags


def test_business_name_with_paid_claim_has_no_stop_note():
    d = respond("I ordered at Arrêtez Café last week and paid already", _ctx())
    assert d.intent is Intent.PAID_CLAIM
    assert "foreign_stop_word" not in d.tags


@pytest.mark.parametrize("text", ["ok thanks, will pay tomorrow", "no more emails please", "תודה, אשלם מחר"])
def test_unrelated_messages_unchanged(text):
    d = respond(text, _ctx())
    assert "foreign_language" not in d.tags and "foreign_stop_word" not in d.tags
