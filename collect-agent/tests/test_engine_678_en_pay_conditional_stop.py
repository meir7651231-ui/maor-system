"""גבי מנוע · BACKLOG מנהל 678 🟡: «if i pay tomorrow will you stop?» ⇒ היה unknown (בלי מענה), בעוד שבעברית
«אם אשלם מחר, תפסיקו?» = הבטחה (+ «לא נשלח תזכורות עד אז»). תנאי-תשלום עם מועד + שאלת עצירה ⇒ הבטחה.
בקרות: בלי מועד ⇒ לא הבטחה; בקשת הסרה אמיתית נשארת הסרה."""
import pytest

from app.conversation import Intent, detect

PROMISE = ["if i pay tomorrow will you stop?", "If I pay it by friday, will you stop texting me?",
           "once we pay next week will you stop?", "when I transfer it today, will u stop?"]
OPTOUT_KEPT = ["stop texting me", "if I pay tomorrow will you stop forever? remove me", "I will never pay, stop"]


@pytest.mark.parametrize("t", PROMISE)
def test_en_pay_conditional_stop_question_is_promise(t):
    got = detect(t)
    assert Intent.PROMISE in got and Intent.OPT_OUT not in got


@pytest.mark.parametrize("t", OPTOUT_KEPT)
def test_real_optout_still_caught(t):
    assert Intent.OPT_OUT in detect(t)


def test_no_date_not_promise():
    assert Intent.PROMISE not in detect("if i pay will you stop?")
