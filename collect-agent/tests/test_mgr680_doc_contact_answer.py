"""מנהל 680 («הבא» 1 של 679 · BACKLOG 673) — **איחוד עם גבי מנוע 1b27035b** (אותה משימה נדחפה במקביל; כלל אחד:
`_asked_doc_contact` — רק החלק שהלקוח כתב [מנוע] + הגבולות והאישור הידני [מנהל]; ראו גם test_engine_673).

מנהל 680 («הבא» 1 של 679 · BACKLOG 673): «מי זה דני?» כשדני הוא איש הקשר שעל החשבונית (`Context.doc_contacts`,
גבי חיבורים 7df4ff2e). לפני: who_is_this ⇒ «ההודעה נשלחה בנוגע לחשבונית שהופקה עבורכם» (ב-safe_auto נשלח לבד) — לא
עונה על השאלה; ועם עיגון למסמך / באנגלית ⇒ «לא זיהיתי» בלי טיוטה. עכשיו: טיוטה שמזהה את השם כאיש הקשר במסמך,
תמיד באישור בעל העסק. צר בכוונה — כל מה שלא שם-במסמך, או שיש לצידו כוונה רגישה, נשאר ביט-זהה."""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import (
    Context,
    Escalation,
    Intent,
    OwnerPolicy,
    State,
    Stop,
    asked_doc_contact,
    normalize,
    respond,
)

BASE = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי")
CTX = replace(BASE, doc_contacts=("דני כהן",))
AUTO = replace(CTX, policy=OwnerPolicy(approval_mode="safe_auto"))
ANSWER = "השם דני מופיע כאיש הקשר בחשבונית שהופקה עבורכם."
FULL = "השם דני כהן מופיע כאיש הקשר בחשבונית שהופקה עבורכם."


def _asked(text, ctx=CTX):
    return asked_doc_contact(normalize(text), ctx)


# ── הגלאי ──
@pytest.mark.parametrize("text", [
    "מי זה דני?", "מי זה דני", "מי זה דני כהן?", "מי זאת דני", "מי הוא דני כהן", "שלום, מי זה דני? תודה",
    "מי זה דני בחשבונית?", "מי זה דני שמופיע בחשבונית?", "מי זה דני כהן שרשום במסמך", "מי זה דני בכלל",
    "מי זה דני שחתום על החשבונית?", "מי זה דני שחתם",
])
def test_detector_finds_the_contact(text):
    assert _asked(text) == ("דני כהן" if "כהן" in text else "דני")     # רק מה שהלקוח כתב


@pytest.mark.parametrize("text", [
    "מי זה?", "מי זה יוסי?", "מי זה דניאל?", "מי זה דנית", "מי זה כהן?", "מי זה יוסי כהן", "מי אתם?", "דני",
    "מי זה דני שכותב לי", "מי זה דני ששולח לי",
    "מי זה דני שמתקשר אליי", "אשלם מחר", "", "מי זה דני לוי?", "מי זה דני שחר", "מי זה דני? אין פה דני",
    "מי זה דני? לא מכיר", "מי זה דני, טעות במספר",
])
def test_detector_ignores(text):
    assert _asked(text) is None


def test_detector_needs_contacts_in_context():
    assert _asked("מי זה דני?", BASE) is None


def test_two_contacts_same_first_name_answer_first_name_only():
    """שני «דני» — עונים רק «דני» (לא בוחרים שם משפחה); שם מלא ⇒ השם המלא שנשאל."""
    two = replace(BASE, doc_contacts=("דני כהן", "דני לוי"))
    assert _asked("מי זה דני?", two) == "דני"
    assert _asked("מי זה דני שחר?", two) is None
    assert _asked("מי זה דני לוי?", two) == "דני לוי"
    assert _asked("מי זה דני כהן?", two) == "דני כהן"


def test_two_different_contacts_picks_the_asked_one():
    two = replace(BASE, doc_contacts=("דני כהן", "רונית שחר"))
    assert _asked("מי זאת רונית?", two) == "רונית"
    assert _asked("מי זאת רונית שחר?", two) == "רונית שחר"
    assert _asked("מי זה דני?", two) == "דני"


def test_final_letters_and_stored_form():
    """השם בתשובה כפי שנשמר במסמך (אותיות סופיות), ההשוואה על הצורה המנורמלת."""
    ctx = replace(BASE, doc_contacts=("רון שחם",))
    assert _asked("מי זה רון?", ctx) == "רון"
    assert _asked("מי זה רון שחם?", ctx) == "רון שחם"
    assert "השם רון שחם מופיע" in respond("מי זה רון שחם?", ctx).reply


@pytest.mark.parametrize("text", ["who is dani?", "Who's Dani Cohen", "who is this dani", "whos dani?"])
def test_latin_contact_name(text):
    ctx = replace(BASE, doc_contacts=("Dani Cohen",))
    who = "Dani Cohen" if "cohen" in text.lower() else "Dani"
    assert _asked(text, ctx) == who
    d = respond(text, ctx)
    assert f"השם {who} מופיע כאיש הקשר" in d.reply and "doc_contact" in d.tags and not d.auto_send


@pytest.mark.parametrize("text", [
    "who is dani texting me", "who is daniel?", "who is dani levi?",
    "who is dani? wrong number",
])
def test_latin_ignores(text):
    assert _asked(text, replace(BASE, doc_contacts=("Dani Cohen",))) is None


def test_name_inside_business_name_keeps_generic_answer():
    ctx = replace(CTX, business="דני כהן אינסטלציה")
    assert _asked("מי זה דני?", ctx) is None
    assert "doc_contact" not in respond("מי זה דני?", ctx).tags


def test_contact_equal_to_customer_stays_wrong_person():
    """איש הקשר = הלקוח עצמו ⇒ «מי זה דנה?» נשאר «טעות במספר» (הכלל הקיים), בלי טיוטת איש-קשר."""
    ctx = replace(BASE, doc_contacts=("דנה לוי",))
    assert _asked("מי זה דנה?", ctx) is None
    d = respond("מי זה דנה?", ctx)
    assert d.intent == Intent.WRONG_PERSON and "doc_contact" not in d.tags


# ── הטיוטה ──
@pytest.mark.parametrize("channel", ["sms", "email"])
@pytest.mark.parametrize("text", ["מי זה דני?", "מי זה דני כהן", "שלום, מי זה דני? תודה"])
def test_plain_question_gets_contact_answer(text, channel):
    d = respond(text, replace(CTX, channel=channel))
    assert d.intent == Intent.WHO_IS_THIS
    assert (FULL if "כהן" in text else ANSWER) in d.reply and "ההודעה נשלחה בנוגע" not in d.reply
    assert ("כהן" in d.reply) == ("כהן" in text)          # שם משפחה שלא נאמר לא נחשף
    assert "doc_contact" in d.tags
    assert d.owner_actions == ("בדוק ואשר את התשובה",)
    assert "דני" in d.owner_summary and "איש הקשר" in d.owner_summary
    assert d.stop == Stop.NONE and d.escalate == Escalation.NORMAL


def test_exact_wording():
    d = respond("מי זה דני?", CTX)
    assert d.reply == f"סטודיו נוגה: שלום! {ANSWER} אם יש שאלה — אפשר להשיב כאן."


@pytest.mark.parametrize("text", ["מי זה דני בחשבונית?", "מי זה דני שמופיע בחשבונית?", "מי זה דני שחתום על החשבונית?",
                                  "שלום, מי זה דני בחשבונית? תודה רבה"])
def test_document_anchored_question_gets_draft_instead_of_blank_card(text):
    d = respond(text, CTX)
    assert d.intent in (Intent.WHO_IS_THIS, Intent.UNKNOWN) and ANSWER in d.reply
    assert "doc_contact" in d.tags and not d.auto_send
    assert respond(text, BASE).reply is None            # בלי השם בהקשר — כמו ב-673


@pytest.mark.parametrize("text", ["מי זה דני?", "מי זה דני כהן", "מי זה דני בחשבונית?"])
def test_never_auto_sent_even_in_safe_auto(text):
    assert respond("מי זה?", AUTO).auto_send              # הבקרה: who_is_this רגיל כן נשלח לבד
    assert not respond(text, AUTO).auto_send


def test_no_debt_details_in_answer():
    from app.conversation import OpenInvoice
    ctx = replace(CTX, invoices=(OpenInvoice(number="1042", amount_agorot=123400, due=date(2026, 11, 1)),),
                  payment_link="https://pay.example/x")
    r = respond("מי זה דני?", ctx).reply
    assert "1042" not in r and "1,234" not in r and "1234" not in r and "pay.example" not in r


def test_long_names_fall_back_then_keep_old_wording():
    sur = "א" * 55
    huge = replace(BASE, doc_contacts=(f"דני {sur}",), business="ב" * 190)
    d = respond(f"מי זה דני {sur}?", huge)
    assert d == respond(f"מי זה דני {sur}?", replace(huge, doc_contacts=()))     # לא נכנס ל-SMS ⇒ הנוסח הקודם
    mid = replace(huge, business="ב" * 150)
    d = respond(f"מי זה דני {sur}?", mid)
    assert "doc_contact" in d.tags and "אם יש שאלה" not in d.reply          # בלי המשפט השני


# ── ללא שינוי ──
@pytest.mark.parametrize("text", [
    "מי זה?", "מי זה יוסי?", "מי זה דניאל?", "מי זה דני שכותב לי", "מי אתם?", "מי זה סטודיו נוגה?",
    "מי זה יוסי שחתום על החשבונית?", "מי זה דני לוי?", "אשלם מחר", "כבר שילמתי", "תודה",
])
@pytest.mark.parametrize("policy", ["manual", "safe_auto"])
def test_everything_else_bit_identical(text, policy):
    pol = OwnerPolicy(approval_mode=policy) if policy == "safe_auto" else OwnerPolicy()
    assert respond(text, replace(CTX, policy=pol)) == respond(text, replace(BASE, policy=pol))


@pytest.mark.parametrize("text", [
    "מי זה דני? זה הונאה?", "מי זה דני? למי עוד נתתם את הפרטים שלי", "מי זה דני? תסירו אותי",
    "מי זה דני? אני במצוקה", "מי זה דני? אני בן 14", "מי זה דני? אפנה לעורך דין", "מי זה דני, טעות במספר",
    "מי זה דני? לא מכיר", "מי זה דני? אשלם מחר", "מי זה דני? לא חייב לכם כלום",
    # «מי זה דני? אין פה דני» — הוכרע (גבי מנוע, BACKLOG מנהל 680): ⇒ מספר שגוי כמו עם שם הלקוח; עבר ל-
    # test_engine_680_doc_contact_not_here.py (כבר לא «זהה ל-BASE»). עדיין בלי טיוטת איש הקשר — נבדק שם ולמטה.
])
def test_sensitive_or_other_intent_alongside_unchanged(text):
    assert respond(text, CTX) == respond(text, BASE)
    assert "doc_contact" not in respond(text, CTX).tags


def test_not_here_gets_no_contact_draft():
    assert "doc_contact" not in respond("מי זה דני? אין פה דני", CTX).tags


def test_opted_out_customer_gets_no_draft():
    ctx = replace(CTX, state=State.OPTED_OUT)
    d = respond("מי זה דני?", ctx)
    assert d.reply is None and "doc_contact" not in d.tags
    assert d == respond("מי זה דני?", replace(BASE, state=State.OPTED_OUT))
