"""מבקר 821 · JJJJJJJJJJJJJJJJJJJJJJ 🟠: שארית 2d8bd2f5 (מנהל 1002) — הכחשת-סירוב בגוף שלישי + הבטחה ⇒ מועד אבד.

1002 תיקן «I didn't refuse to pay, I'll pay Friday» ⇒ PROMISE 13.11. אבל קרוב/ה שעונה בשם החייב/ת:
«She didn't refuse to pay, she'll pay Friday» / «My wife didn't refuse to pay, she'll pay Friday» /
«he never said he won't
pay, he'll pay Friday» ⇒ 🔴 DISPUTE; ובעברית «היא לא סירבה לשלם, היא תשלם ביום שישי» / «אשתי לא אמרה שלא תשלם, היא
תשלם ביום שישי» ⇒ UNKNOWN — המועד אבד. קיים לפני 1002. בקרות: «she never refused to pay, she'll pay Friday» /
«she'll pay Friday» ⇒ PROMISE 13.11.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

# מנהל 1050 (⚖️ משפט 27.12 §26): כשכל ההודעה בגוף שלישי («She… she'll pay Friday») זו לא הבטחה של החייב/ת —
# השהיה + כרטיס «צד שלישי כתב/ה ש… ישלם/תשלם עד 13.11», בלי promise_date. המועד לא אובד: הוא בכרטיס.
# קרוב/ה בגוף ראשון («אשתי…») ⇒ הבטחה עם מועד, כמו קודם.
THIRD = ["She didn't refuse to pay, she'll pay Friday", "he never said he won't pay, he'll pay Friday",
         "היא לא סירבה לשלם, היא תשלם ביום שישי", "she never refused to pay, she'll pay Friday", "she'll pay Friday"]
KIN = ["אשתי לא אמרה שלא תשלם, היא תשלם ביום שישי", "My wife didn't refuse to pay, she'll pay Friday"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", THIRD)
def test_third_person_date_is_on_card_not_a_promise(text):
    d = _d(text)
    assert d.stop is Stop.PAUSE and d.promise_date is None and d.reply is None, (d.intent, d.promise_date)
    assert "13.11" in d.owner_summary and "צד שלישי כתב/ה" in d.owner_summary and "התחייב" not in d.owner_summary


@pytest.mark.parametrize("text", KIN)
def test_kin_first_person_keeps_date(text):
    assert str(_d(text).promise_date) == "2026-11-13"
