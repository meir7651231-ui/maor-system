"""מנהל 929 (מבקר 701 · TTTTTTTTTTTTTTTTT 🟠, שארית 927): כסף שנשאר ללקוח בארנק דיגיטלי (Google Pay / Apple Pay /
Samsung Pay) אינו יתרת החוב. חוב 1,200 ₪. לפני התיקון: «שילמתי, נשאר לי 300 בגוגל פיי» / «I paid, 300 left in my
Apple Pay» ⇒ חלקי + «לדבריו/ה נשארו 300 ₪ לתשלום». אחרי: בלי שורת יתרה — כמו «בביט / בפפר / my PayPal» (927).
נשאר יתרה: «אצלכם», «with you», בלי «לי» (כלל 909), ומילים שרק מתחילות כמו שם הארנק.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _pre(text):
    d = respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, נשאר לי 300 בגוגל פיי", "שילמתי, נשארו לי 300 בגוגל פיי", "שילמתי, נשאר לנו 300 באפל פיי",
    "שילמתי, נשאר לי 300 באפל פיי", "שילמתי, נשאר לי 300 בסמסונג פיי", "שילמתי, נותר לי 300 בגוגלפיי",
    "שילמתי, נשאר לי רק 300 ₪ בגוגל פיי", "שילמתי, נשאר לי 300 ב-Google Pay", "שילמתי, נשאר לי 300 ב-Apple Pay",
    "שילמתי, נשאר לי 300 ב-GPay",
    "I paid, 300 left in my Apple Pay", "I paid, 300 left in Google Pay", "I paid, 300 left in my Google Pay",
    "I paid, 300 left in Apple Pay", "I paid, 300 left in my Samsung Pay", "I paid, 300 left in my GPay",
    "I paid, 300 left in my Google Pay wallet", "I paid, I have 300 left in my Apple Pay",
    "I paid, my Google Pay has 300 left",
])
def test_digital_wallet_is_not_debt_remainder(text):
    assert "נשארו 300 ₪" not in _pre(text)


@pytest.mark.parametrize("text", [
    "שילמתי, נשאר לי 300 בגוגל פיי אצלכם", "שילמתי, נשאר 300 בגוגל פיי", "שילמתי, נשאר לי 300 לשלם",
    "שילמתי, נשאר לי 300",
    "I paid, 300 left in my Apple Pay with you", "I paid, 300 left in Google Pay with you",
    "I paid, 300 left to pay", "I paid, 300 left in payments", "I paid, 300 left on the bill",
])
def test_still_debt_remainder(text):
    assert "נשארו 300 ₪" in _pre(text)
