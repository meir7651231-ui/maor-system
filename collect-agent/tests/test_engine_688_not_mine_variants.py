"""מנהל 688 (חלק מגן) · גבי מנוע 8.12: «…לא שלי» עם מילת הדגשה / כינוי רומז / שם עצם נוסף לא נתפס כמחלוקת.

לפני: «זה לא שלי» / «החשבונית לא שלי» ⇒ dispute, אבל «זה גם לא שלי», «זה בכלל לא שלי», «החשבונית הזו לא שלי»,
«החשבון לא שלי», «החיוב לא שלי» ⇒ unknown — התזכורות ממשיכות ללקוח שחולק על החוב. וכך גם בהודעה מעורבת עם תיקון
פרט («הכתובת שלי אצלכם לא נכונה, והחשבונית בכלל לא שלי» ⇒ unknown; «השם שלי שגוי, וזה גם לא שלי» ⇒ רק ✏️).
בקרות: טלפון/מספר שאינו שלי נשאר מספר שגוי; תיקון פרט לבד נשאר ✏️ בלי מחלוקת."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Context, Intent, detect, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי")

DISPUTE = ["זה גם לא שלי", "זה בכלל לא שלי", "וזה גם לא שלי", "החשבונית הזו לא שלי", "החשבונית בכלל לא שלי",
           "החשבון לא שלי", "החשבון הזה לא שלי", "החיוב לא שלי", "החיוב הזה בכלל לא שלנו", "הסכום הזה לא שלי",
           "זה ממש לא שלי"]
MIXED = ["הכתובת שלי אצלכם לא נכונה, והחשבונית בכלל לא שלי", "השם שלי שגוי אצלכם, וזה גם לא שלי"]


@pytest.mark.parametrize("text", DISPUTE)
def test_caught_as_dispute(text):
    assert Intent.DISPUTE in detect(text, CTX)


@pytest.mark.parametrize("text", MIXED)
def test_mixed_detail_keeps_dispute(text):
    d = respond(text, CTX)
    assert Intent.DISPUTE in d.all_intents, d
    assert d.stop.value != "none"


@pytest.mark.parametrize("text", ["המספר לא שלי", "הטלפון לא שלי", "הטלפון הזה בכלל לא שלי"])
def test_phone_stays_wrong_person(text):
    assert detect(text, CTX)[0] == Intent.WRONG_PERSON


@pytest.mark.parametrize("text", ["הכתובת שלי אצלכם לא נכונה", "השם שלי שגוי אצלכם"])
def test_detail_only_unchanged(text):
    d = respond(text, CTX)
    assert Intent.DISPUTE not in d.all_intents and "detail_correction" in d.tags


# ─── חלק הכרטיס של 688 ───
FIX = "לעדכן את הפרט ברשומות (בקשת תיקון — חוק הגנת הפרטיות §14, עד 30 יום) ולאשר ללקוח"


@pytest.mark.parametrize("text,intent", [("הכתובת שלי אצלכם לא נכונה, תתקנו בבקשה תודה", Intent.THANKS),
                                         ("הכתובת שלי לא נכונה. תודה", Intent.THANKS),
                                         ("הכתובת שלי אצלכם לא נכונה, אשלם מחר", Intent.PROMISE)])
def test_correction_not_swallowed(text, intent):
    d = respond(text, CTX)
    assert d.intent == intent  # התודה/ההבטחה נשמרות
    assert "detail_correction" in d.tags and FIX in d.owner_actions
    assert d.escalate.value != "none" and d.auto_send is False
    assert Intent.DISPUTE not in d.all_intents and d.owner_summary.startswith("✏️")


def test_promise_still_recorded():
    d = respond("הכתובת שלי אצלכם לא נכונה, אשלם מחר", CTX)
    assert d.promise_date is not None and d.stop.value == "pause"


@pytest.mark.parametrize("text", ["תודה", "אשלם מחר", "תודה רבה, קיבלתי"])
def test_plain_thanks_promise_unchanged(text):
    assert "detail_correction" not in respond(text, CTX).tags


def test_floor_card_no_contradiction():
    for text in ["הכתובת שלי אצלכם לא נכונה", "השם שלי שגוי אצלכם", "הכתובת שלי אצלכם לא נכונה, תתקנו בבקשה תודה"]:
        d = respond(text, CTX)
        assert not any("סימן ל-dispute" in a for a in d.owner_actions), (text, d.owner_actions)
