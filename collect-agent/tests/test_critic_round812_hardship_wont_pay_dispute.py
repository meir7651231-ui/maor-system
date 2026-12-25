"""מבקר 812 · AAAAAAAAAAAAAAAAAAAAAA 🟠: קושי + «לא אשלם» עם תקופה ⇒ 🔴 DISPUTE «חולק/ת על החוב».

«אין לי כסף, לא אשלם מחר» / «אין לי כסף אז לא אשלם החודש» / «אין לי כסף, לא אשלם השבוע» / «I'm broke, I won't pay
Friday» / «I lost my job so I won't pay this month» ⇒ DISPUTE — לבעלים «🔴 דנה כהן חולק/ת על החוב», אבל הלקוח/ה לא
חלק/ה על החוב, רק הסביר/ה שאין כסף כרגע (צריך CANT_PAY + הצעת פריסה). קיים לפני d175a49a (מנהל 992), משפחת 795.
בקרות: «אין לי כסף, לא אוכל לשלם מחר» / «I have no money, I won't be paying this week» ⇒ CANT_PAY; «לא אשלם בכלל» /
«I won't pay» ⇒ DISPUTE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

HARD_WONT = ["אין לי כסף, לא אשלם מחר", "אין לי כסף אז לא אשלם החודש", "I'm broke, I won't pay Friday",
             "I lost my job so I won't pay this month"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="AAAAAAAAAAAAAAAAAAAAAA: «אין לי כסף, לא אשלם מחר» ⇒ DISPUTE")
@pytest.mark.parametrize("text", HARD_WONT)
def test_hardship_wont_pay_not_dispute(text):
    d = _d(text)
    assert d.intent is not Intent.DISPUTE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אין לי כסף, לא אוכל לשלם מחר", "I have no money, I won't be paying this week"])
def test_control_cant_pay(text):
    assert _d(text).intent is Intent.CANT_PAY


@pytest.mark.parametrize("text", ["לא אשלם בכלל", "I won't pay"])
def test_control_dispute(text):
    assert _d(text).intent is Intent.DISPUTE
