"""מנהל 931 (מבקר 703 · VVVVVVVVVVVVVVVVV 🟠, שארית 929): כסף שנשאר ללקוח במקום משלו אינו יתרת החוב — כלל במקום רשימה.
חוב 1,200 ₪. עד 929 כל ארנק / אפליקציה נוספו בשמם (PayPal, Venmo, Apple Pay…), והמבקר מצא בכל סבב שם חדש
(Google Wallet, Apple Cash, Wise). מ-931: «in / on my <כל דבר>» ו-«ב<משהו> שלי / שלנו» הם מקום של הלקוח, אלא אם
שם-העצם הוא החוב עצמו (invoice / bill / balance / debt / plan · חשבונית / חוב / יתרה / תשלומים)
או שנאמר «אצלכם / with you».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _pre(text):
    d = respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "I paid, 300 left in my Google Wallet", "I paid, 300 left in Apple Cash", "I paid, 300 left in my Wise",
    "I paid, 300 left in Google Wallet", "I paid, 300 left in my Monzo", "I paid, 300 left in my crypto wallet app",
    "I paid, 300 left on my Chase card", "I paid, 300 left in our business account",
    "שילמתי, נשאר לי 300 בגוגל וולט", "שילמתי, נשאר לי 300 באפל קאש", "שילמתי, נשאר לי 300 בוייז",
    "שילמתי, נשאר לי 300 בקופה שלי", "שילמתי, נשאר לי 300 בחשבון פייפאל שלי", "שילמתי, נשאר לנו 300 בחשבון העסקי שלנו",
])
def test_own_place_is_not_debt_remainder(text):
    pre = _pre(text)
    assert "נשארו 300 ₪" not in pre
    assert "1,200 ₪" in pre


@pytest.mark.parametrize("text", [
    "I paid, 300 left on my invoice", "I paid, 300 left on my bill", "I paid, 300 left on my balance",
    "I paid, 300 left in my last invoice", "I paid, 300 left on my payment plan", "I paid, 300 left on my end",
    "I paid, 300 left in my account with you", "I paid, 300 left in my Wise account with you",
    "I paid, 300 left to pay via Apple Pay",
    "שילמתי, נשאר לי 300 בחשבונית שלי", "שילמתי, נשאר לי 300 בחוב שלי", "שילמתי, נשאר לי 300 ביתרה שלי",
    "שילמתי, נשאר לי 300 בתשלומים", "שילמתי, נשאר לי 300 בחודש הבא", "שילמתי, נשאר לי 300 בחשבון שלי אצלכם",
    "שילמתי בגוגל פיי, נשאר 300",
])
def test_debt_noun_or_with_you_stays_remainder(text):
    assert "נשארו 300 ₪" in _pre(text)
