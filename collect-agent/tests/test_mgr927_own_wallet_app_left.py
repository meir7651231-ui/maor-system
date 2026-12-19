"""מנהל 927 (מבקר 699 · RRRRRRRRRRRRRRRRR 🟠, שארית 925): כסף שנשאר ללקוח באפליקציית-תשלום אישית או במזומן אינו
יתרת החוב. חוב 1,200 ₪. לפני התיקון: «שילמתי, נשאר לי 300 בביט» / «I paid, 300 left in my PayPal» ⇒ חלקי +
«לדבריו/ה נשארו 300 ₪ לתשלום». אחרי: בלי שורת יתרה — כמו «בבנק / בכרטיס / בארנק» (909 / 923 / 925).
נשאר יתרה: «אצלכם», «to pay», «with you», ובלי «לי» (כלל 909).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _pre(text):
    d = respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "שילמתי, נשאר לי 300 בביט", "שילמתי, נשארו לי 300 בביט", "שילמתי, נשאר לנו 300 בביט",
    "שילמתי, נשאר לי 300 בפייבוקס", "שילמתי, נשאר לי 300 בפיי בוקס", "שילמתי, נשארו לי 300 בפייפאל",
    "שילמתי, נשאר לי 300 בפייפל", "שילמתי, נשאר לי 300 בפפר", "שילמתי, נשאר לי 300 במזומן",
    "שילמתי, נשאר לי רק 300 ₪ בביט", "שילמתי, נותר לי 300 בביט",
    "I paid, 300 left in my PayPal", "I paid, 300 left in my Venmo", "I paid, 300 left in my paypal account",
    "I paid, I have 300 left in my Bit", "I paid, 300 left in my Paybox", "I paid, 300 left in my Cash App",
    "I paid, 300 left in our Revolut", "I paid, my PayPal has 300 left",
])
def test_own_wallet_app_is_not_debt_remainder(text):
    assert "נשארו 300 ₪" not in _pre(text)


@pytest.mark.parametrize("text", [
    "שילמתי, נשאר לי 300 לשלם", "שילמתי, נשאר לי 300", "שילמתי, נשאר לי 300 בביט אצלכם",
    "שילמתי, נשאר 300 בביט", "שילמתי, נשאר לי 300 בביטוח",
    "I paid, 300 left to pay", "I paid, 300 left in my PayPal with you", "I paid, 300 left on the bill",
    "I paid, 300 left in bits",
])
def test_still_debt_remainder(text):
    assert "נשארו 300 ₪" in _pre(text)
