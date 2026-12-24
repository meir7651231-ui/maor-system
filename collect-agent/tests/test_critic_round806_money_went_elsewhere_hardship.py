"""מבקר 806 · UUUUUUUUUUUUUUUUUUUUU 🟠: מצוקה בצורת «הכסף הלך על X» / «לא נשאר לי כלום» ⇒ UNKNOWN (לא CANT_PAY).

«אין לי כסף החודש» / «I'm broke until next month» / «אני במינוס» / «השכר שלי הלך על חובות» ⇒ CANT_PAY (השהיה + כרטיס
מצוקה), אבל: «הכסף הלך על שכר דירה», «כל הכסף הלך על תרופות», «the money went to rent», «all my money went to the
hospital», «I spent everything on medical bills», «אחרי שכר הדירה לא נשאר לי כלום», «after rent I have nothing left»,
«אני על אפס», «I'm in the red» ⇒ «❓ לא זיהיתי» + Stop.NONE — התזכורות ממשיכות לאדם במצוקה (מחלה/שכ"ד).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

HARDSHIP = ["כל הכסף הלך על תרופות", "all my money went to the hospital", "אחרי שכר הדירה לא נשאר לי כלום",
            "after rent I have nothing left", "I spent everything on medical bills"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUUUUUUU: «כל הכסף הלך על תרופות» ⇒ UNKNOWN")
@pytest.mark.parametrize("text", HARDSHIP)
def test_money_went_elsewhere_is_cant_pay(text):
    assert _d(text).intent is Intent.CANT_PAY


@pytest.mark.parametrize("text", ["אין לי כסף החודש", "I'm broke until next month", "השכר שלי הלך על חובות"])
def test_control_cant_pay(text):
    assert _d(text).intent is Intent.CANT_PAY


def test_control_paid_wrong_account():
    assert _d("הכסף הלך לחשבון של מישהו אחר").intent is Intent.PAID_CLAIM
