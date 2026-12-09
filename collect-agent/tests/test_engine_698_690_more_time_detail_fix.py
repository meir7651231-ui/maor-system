"""ℹ️ מנהל 698 + 690 (→ מנוע):
698-א «I need more time» ⇒ היה UNKNOWN (בעברית «אני צריך עוד זמן» ⇒ הבטחה + שאלת מועד) ⇒ עכשיו הבטחה.
698-ב כרטיס אנגלי בלי טיוטה («hello», «English please») לא נשא 🌐 — בעל העסק לא ידע שהשפה אנגלית ⇒ עכשיו en_free_text.
690   «תתקנו את המייל שלי במערכת» ⇒ ❓ «לא זיהיתי» בלי ✏️ ⇒ עכשיו detail_correction.
הצד המגן: מחלוקת אמיתית לצד תיקון פרט נשארת מחלוקת; «תתקנו את החשבונית / הסכום» אינו תיקון פרט אישי."""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import EN_FREE_TEXT_TAG, Context, Intent, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x")


@pytest.mark.parametrize("text", ["I need more time", "I need a bit more time to pay", "can I have more time?"])
def test_need_more_time_is_promise(text):
    assert respond(text, CTX).intent is Intent.PROMISE


def test_dont_need_more_time_not_promise():
    assert respond("I don't need more time, I paid", CTX).intent is not Intent.PROMISE


@pytest.mark.parametrize("text", ["hello", "English please"])
def test_english_card_without_draft_is_tagged(text):
    d = respond(text, CTX)
    assert not d.reply and EN_FREE_TEXT_TAG in d.tags


def test_hebrew_card_without_draft_not_tagged():
    assert EN_FREE_TEXT_TAG not in respond("שלום", CTX).tags


@pytest.mark.parametrize("text", ["תתקנו את המייל שלי במערכת", "תעדכנו את הטלפון שלי", "המייל שלי השתנה",
                                  "please update my email"])
def test_detail_fix_imperative(text):
    d = respond(text, CTX)
    assert "detail_correction" in d.tags and "disputed" not in d.tags


@pytest.mark.parametrize("text", ["תתקנו את החשבונית שלי", "תעדכנו את הסכום"])
def test_debt_fix_is_not_detail_fix(text):
    assert "detail_correction" not in respond(text, CTX).tags


def test_real_dispute_still_wins():
    assert respond("הטלפון שלי השתנה, זה לא החוב שלי", CTX).intent is Intent.DISPUTE


@pytest.mark.parametrize("text", ["אין צורך לתקן את הכתובת שלי", "לא צריך לעדכן את המייל שלי", "אל תשנו את השם שלי"])
def test_negated_fix_not_detail(text):
    assert "detail_correction" not in respond(text, CTX).tags


def test_english_no_card_no_tag():
    assert EN_FREE_TEXT_TAG not in respond("ok", CTX).tags


@pytest.mark.parametrize("text", ["Can you give me some more time please?", "could you give me a few more days",
                                  "can you give us more time", "please give me some more time to pay"])
def test_give_me_more_time_is_promise(text):
    """#29 q29-e2: «Can you give me some more time please?» ⇒ היה unknown."""
    assert respond(text, CTX).intent is Intent.PROMISE


def test_give_more_time_to_someone_else_not_promise():
    assert respond("give the kids more time on the tablet lol", CTX).intent is not Intent.PROMISE
