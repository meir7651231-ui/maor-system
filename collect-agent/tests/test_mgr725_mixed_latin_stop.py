"""מנהל 725 (ℹ️ של 724) — ביטוי-עצירה בצרפתית / ספרדית / גרמנית / פורטוגזית / איטלקית בתוך הודעה שרובה עברית.

לפני התיקון: «arrêtez de m'écrire, אני לא מבין מה אתם רוצים» ⇒ unknown + stop=NONE ⇒ התזכורות המשיכו.
עכשיו: המנוע לא עצר ⇒ הסרה לצמיתות (+ «לוודא בתרגום»); המנוע כבר השהה ⇒ ההחלטה נשארת, בלי שליחה
אוטומטית, עם הערה לבעלים; הודעה בלי ביטוי-עצירה ⇒ ללא שינוי.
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
        ("arrêtez de m'écrire, אני לא מבין מה אתם רוצים", "צרפתית"),
        ("אני לא קוראת עברית, ne m'écrivez plus", "צרפתית"),
        ("désabonnez-moi בבקשה, אני לא יודעת עברית", "צרפתית"),
        ("מה זה ההודעות האלה? no me escriban más", "ספרדית"),
        ("אין לי מושג מה כתוב פה, dejen de escribir", "ספרדית"),
        ("hören Sie auf! אני לא מבין", "גרמנית"),
        ("מי אתם בכלל ומה אתם רוצים ממני? bitte abmelden", "גרמנית"),
        ("אני לא מבינה מה כתוב כאן בכלל, parem de me enviar", "פורטוגזית"),
        ("non scrivetemi più, אני לא מבינה", "איטלקית"),
        ("basta, אני לא מבינה עברית", "איטלקית"),
        ("désabonnez-moi", "צרפתית"),
    ],
)
def test_latin_stop_phrase_removes_permanently(text, label):
    d = respond(text, _ctx())
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT, d
    assert d.reply is None and not d.auto_send
    assert f"ב{label} להפסיק" in (d.owner_summary or ""), d.owner_summary
    assert "לוודא בתרגום שזו אכן בקשת הסרה" in d.owner_actions


@pytest.mark.parametrize(
    ("text", "intent", "label"),
    [
        ("arrêtez, לא חייבת כלום", Intent.DISPUTE, "צרפתית"),
        ("שילמתי אתמול, no me escriban más", Intent.PAID_CLAIM, "ספרדית"),
    ],
)
def test_engine_already_paused_keeps_decision_and_adds_note(text, intent, label):
    d = respond(text, _ctx())
    assert d.intent is intent and d.stop is Stop.PAUSE, d
    assert not d.auto_send
    assert f"בקשת עצירה ב{label}" in (d.owner_summary or "")
    assert "foreign_stop_word" in d.tags
    assert "לוודא בתרגום אם הלקוח/ה ביקש/ה הסרה" in d.owner_actions


@pytest.mark.parametrize(
    "text",
    [
        "תודה gracias, אשלם מחר",
        "אשלם מחר, merci",
        "שילמתי דרך bit",
        "העברתי ב-PayPal, תבדקו",
        "non basta מה ששילמתי?",
        "הזמנתי ב-Basta Pizza, לא אצלכם",
        "no me enviaron la factura, תשלחו שוב",
        "אפשר לשלם ב-3 תשלומים? plus de détails בבקשה",
        "Thanks, I will pay tomorrow",
        "no me llame Juan, me llamo Dana",
    ],
)
def test_no_stop_phrase_is_unchanged(text):
    d = respond(text, _ctx())
    assert d.stop is not Stop.PERMANENT, d
    assert "foreign_stop_word" not in d.tags and "foreign_language" not in d.tags, d


def test_hebrew_opt_out_with_latin_stop_stays_a_plain_removal():
    d = respond("תסירו אותי, arrêtez", _ctx())
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT
    assert "foreign_stop_word" not in d.tags


def test_mgr726_long_latin_stop_with_paid_claim_now_gets_the_owner_note():
    # מנהל 726: עד 725 ההודעה הזאת ננעלה כ«ללא שינוי» (הודעה לטינית ארוכה לא נבדקה). עכשיו: ההשהיה נשארת + הערה לבעלים.
    d = respond("no mas emails about this invoice please, I already paid it", _ctx())
    assert d.stop is Stop.PAUSE and not d.auto_send, d
    assert "foreign_stop_word" in d.tags, d
