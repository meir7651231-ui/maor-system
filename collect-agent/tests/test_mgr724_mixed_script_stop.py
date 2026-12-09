"""מנהל 724 (מבקר 473 IIIIIIIII) — מילת-עצירה ברוסית / ערבית / אמהרית בתוך הודעה שרובה עברית.

לפני התיקון: «стоп, אני לא מבינה עברית» ⇒ unknown + stop=NONE ⇒ התזכורות המשיכו.
עכשיו: המנוע לא עצר ⇒ הסרה לצמיתות (+ «לוודא בתרגום»); המנוע כבר השהה ⇒ ההחלטה נשארת, בלי שליחה
אוטומטית, עם הערה לבעלים; הודעה בלי מילת-עצירה זרה ⇒ ללא שינוי.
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
        ("стоп, אני לא מבינה עברית", "רוסית"),
        ("СТОП!!! מה אתם רוצים ממני", "רוסית"),
        ("מה זה ההודעות האלה, не пишите мне", "רוסית"),
        ("توقف، אני לא מבין", "ערבית"),
        ("לא מבין מה כתוב כאן لا ترسل", "ערבית"),
        ("አቁሙ בבקשה, אני לא קוראת עברית", "אמהרית"),
        ("hello стоп please, I do not understand", "רוסית"),
    ],
)
def test_foreign_stop_word_removes_permanently(text, label):
    d = respond(text, _ctx())
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT, d
    assert d.reply is None and not d.auto_send
    assert f"ב{label} להפסיק" in (d.owner_summary or ""), d.owner_summary
    assert "לוודא בתרגום שזו אכן בקשת הסרה" in d.owner_actions


@pytest.mark.parametrize(
    ("text", "intent"),
    [
        ("стоп, אני לא חייבת כלום", Intent.DISPUTE),
        ("שילמתי אתמול стоп", Intent.PAID_CLAIM),
    ],
)
def test_engine_already_paused_keeps_decision_and_adds_note(text, intent):
    d = respond(text, _ctx())
    assert d.intent is intent and d.stop is Stop.PAUSE, d
    assert not d.auto_send
    assert "בקשת עצירה ברוסית" in (d.owner_summary or "")
    assert "foreign_stop_word" in d.tags
    assert "לוודא בתרגום אם הלקוח/ה ביקש/ה הסרה" in d.owner_actions


@pytest.mark.parametrize(
    "text",
    [
        "תודה спасибо, אשלם מחר",          # רוסית בלי מילת-עצירה
        "שלום مرحبا, מה הסכום לתשלום?",    # ערבית בלי מילת-עצירה
        "מה זה החוב הזה בכלל",
        "אשלם מחר",
        "stop תודה",                        # «stop» לטיני — המסלול הרגיל, כמו קודם
    ],
)
def test_no_foreign_stop_word_unchanged(text):
    d = respond(text, _ctx())
    assert "foreign_stop_word" not in d.tags
    assert "foreign_language" not in d.tags
    assert "בקשת עצירה ב" not in (d.owner_summary or "")


def test_hebrew_optout_with_foreign_stop_stays_regular_optout():
    d = respond("תסירו אותי מהרשימה стоп", _ctx())
    assert d.stop is Stop.PERMANENT
    assert "foreign_stop_word" not in d.tags
