"""מנהל 923 (מבקר 696 · OOOOOOOOOOOOOOOOO 🟠): «I paid, I have 300 left in my account» — כסף שנשאר ללקוח, לא יתרת החוב.
חוב 1,200 ₪. קודם: partial + «לדבריו/ה נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪» (יתרה שהלקוח לא אמר). עכשיו: כמו
המקבילה העברית של 909 («נשארו לי 300 בחשבון») — טענת תשלום מלאה, בלי שורת סכום. כשלא ברור של מי החשבון — יתרה (907).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

REM = "נשארו 300 ₪"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "I paid, I have 300 left in my account", "I paid, only 300 left in my account", "I paid, my account has 300 left",
    "I paid, I only have 300 left in my bank account", "I paid, there is 300 nis left in my wallet",
    "I paid, 300 left in the bank", "I paid, our account has only 300 left",
])
def test_own_money_is_not_the_remainder(text):
    d = _d(text)
    assert "partial" not in d.tags and REM not in _pre(d), (d.tags, _pre(d))
    assert "1,200 ₪. התזכורות הושהו" in _pre(d)


@pytest.mark.parametrize("text", [
    "I paid, 300 left to pay", "I paid, I still owe you 300", "I paid, 300 left",
    "I paid, 300 left in my account with you",          # החשבון אצל העסק
    "I paid, 300 is still left on my account with you",
    "I paid, 300 left on the account",                  # לא ברור של מי ⇒ יתרה (907)
    "I paid, my account has 300 left to pay",           # «to pay» ⇒ יתרה
    "I paid, 300 left, it's in my account tomorrow",    # פסוקית אחרת
])
def test_remainder_still_reported(text):
    d = _d(text)
    assert "partial" in d.tags and REM in _pre(d), (d.tags, _pre(d))


def test_paid_amount_with_own_money_keeps_paid_amount():
    """«I paid 900, 300 left in my account» — הסכום ששולם נשאר 900 (חלקי), בלי שורת «נשארו 300 ₪»."""
    d = _d("I paid 900, 300 left in my account")
    assert "partial" in d.tags and "חלק (900 ₪)" in _pre(d) and REM not in _pre(d)
