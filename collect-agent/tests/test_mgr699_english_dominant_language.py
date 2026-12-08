"""מנהל 699 — מבקר 452 LLLLLLLL: שער האנגלית של §3ב (משפט 8.12) להודעה הנכנסת מכריע לפי השפה השולטת.

הבאג: «הודעה מעורבת ⇒ עברית» (אות עברית אחת) ⇒ לקוח שכותב באנגלית וחותם בשמו / מצטט «חשבונית 1002» / נושא חתימת
מכשיר עברית נחשב «עברית», וב-safe_auto הטיוטה העברית יצאה לבד ללקוח שלא קורא עברית. התיקון:
`customer_writes_english` — מורידים חתימה / ציטוט / שמות, ואז אנגלית = לא נשארה עברית, או שהלטיניות ≥ פי 3
מהעבריות שנשארו.
הטעות האפשרית רק לכיוון הבטוח (כרטיס במקום שליחה לבד). הכלל המחמיר `writes_english` נשאר לגוף היוצא (698).
"""
from datetime import date

import pytest

from app.conversation import (
    CRISIS_TAG,
    EN_FREE_TEXT_TAG,
    Context,
    OwnerPolicy,
    customer_writes_english,
    respond,
    writes_english,
)

AUTO = Context(today=date(2026, 12, 8), business="סטודיו נוגה", customer_name="דנה לוי",
               payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"),
               doc_contacts=("יוסי כהן",))

ENGLISH = [
    "how can I pay? - דנה",                                   # חתימה בשם הלקוח
    "How can I pay?\nדנה לוי",                                # חתימה בשורה נפרדת
    "Hi, how can I pay invoice חשבונית 1002?",                # ציטוט מספר המסמך
    "how do I pay חשבונית מס' 1002/3 please",
    "who is this? sent from my iPhone / נשלח מה-iPhone שלי",  # חתימת מכשיר
    "who is this?\nנשלח מהאייפון שלי",
    "who is this?\nנשלח מה-Galaxy שלי",
    "how can I pay? thanks, יוסי",                            # איש הקשר שבמסמך
    "Hi סטודיו נוגה, how can I pay?",                         # שם העסק
    "how can I pay this? - רונית",                            # שם שאינו ברשומה: 4 לטיניות מול עברית אחת
    "how can I pay?\n> סטודיו נוגה: תזכורת לתשלום חשבונית 1002 על סך 500 ש״ח",   # ציטוט ההודעה שלנו
    "how can I pay?\u200b - דנה",                              # תו בלתי נראה (ZWSP)
]

HEBREW = [
    "איך משלמים?",
    "ok תודה",
    "ok יוסף",                     # מילה לטינית אחת מול שם שאינו ברשומה ⇒ לא מספיק עדות
    "מי זה?",
    "איך משלמים? invoice 1",
    "שילמתי ב-PayPal אתמול",
    "אפשר לשלם ב bit או paybox?",
    "I paid already תודה רבה",      # 2 מול 2 ⇒ עברית
    "שלחתי לכם את ה-invoice במייל, איך משלמים על זה online?",
    "דנה",
    "",
]


@pytest.mark.parametrize("text", ENGLISH)
def test_english_dominant_is_held_with_tag(text):
    assert customer_writes_english(text, AUTO)
    d = respond(text, AUTO)
    assert d.reply and d.auto_send is False and EN_FREE_TEXT_TAG in d.tags


@pytest.mark.parametrize("text", HEBREW)
def test_hebrew_dominant_unchanged(text):
    assert not customer_writes_english(text, AUTO)
    assert EN_FREE_TEXT_TAG not in respond(text, AUTO).tags


def test_hebrew_auto_send_not_lost():
    """בקרה: שאלה עברית ב-safe_auto עדיין יוצאת לבד — התיקון לא עוצר עברית."""
    d = respond("איך משלמים?", AUTO)
    assert d.reply and d.auto_send is True


def test_unknown_signature_alone_does_not_flip_short_message():
    """«ok יוסף» / «thanks רונית»: מילה לטינית אחת מול שם שאינו ברשומה ⇒ עברית (לא מספיק עדות)."""
    for text in ("ok יוסף", "thanks רונית"):
        assert not customer_writes_english(text, AUTO)


def test_name_words_only_as_whole_words():
    """שם הלקוח יורד רק כמילה שלמה: «דנהלה» / «לוינסון» נספרות כעברית."""
    assert not customer_writes_english("pay now דנהלה לוינסון", AUTO)       # 2 לטיניות מול 2 עבריות
    assert customer_writes_english("pay now דנה לוי", AUTO)


def test_crisis_in_english_with_hebrew_signature_still_immediate():
    """מצוקה באנגלית + חתימה עברית ⇒ ער״ן כמו קודם, בלי תג האנגלית (CRISIS_TAG קודם לשער)."""
    d = respond("I want to kill myself - דנה", AUTO)
    assert CRISIS_TAG in d.tags and EN_FREE_TEXT_TAG not in d.tags


def test_stop_with_hebrew_signature_like_bare_stop():
    """«STOP - דנה» ≡ «STOP»: ההסרה מזוהה, ואישור ההסרה העברי לא יוצא לבד (כרטיס 🌐, כמו ב-697/698)."""
    from app.conversation import Intent
    for text in ("STOP", "STOP - דנה"):
        d = respond(text, AUTO)
        assert d.auto_send is False and EN_FREE_TEXT_TAG in d.tags, text
    assert customer_writes_english("ok - דנה", AUTO)      # רק החתימה עברית ⇒ כמו «ok»
    assert respond("STOP - דנה", AUTO).intent == Intent.OPT_OUT


def test_quoted_word_from_our_sms_counts_as_english():
    """מצטט מילה מה-SMS שלנו: 4 לטיניות מול עברית אחת ⇒ אנגלית (אין טיוטה ל-UNKNOWN ⇒ אין תג — ℹ️ של 698)."""
    assert customer_writes_english('what does "להפסקה" mean in your message?', AUTO)


def test_strict_rule_for_outgoing_body_unchanged():
    """`writes_english` (גוף יוצא, 698): אות עברית אחת ⇒ עברית — לא שונה."""
    assert not writes_english("how can I pay? - דנה")
    assert writes_english("how can I pay?")


def test_service_card_carries_tag_for_english_with_hebrew_signature(svc, fake_gi):
    """מקצה לקצה דרך השירות: הכרטיס של «how can I pay? - <שם הלקוח>» נושא 🌐 (`en_free_text`) + הנחיית «לתרגם»."""
    from tests.conftest import gi_doc
    fake_gi.docs[:] = [gi_doc(1, amount="1200.00", client_id="A")]
    svc.sync()
    r = svc.inbound("sms", "050-1234567", "How can I pay this invoice? - דנה")      # gi_doc: «דנה כהן»
    d = next(x for x in svc.inbox.drafts() if x["id"] == r["draft_id"])
    assert "en_free_text" in r["tags"] and "en_free_text" in d["tags"]
    assert any("אנגלית" in a for a in d["owner_actions"])
