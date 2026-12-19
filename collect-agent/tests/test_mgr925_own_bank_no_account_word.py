"""מנהל 925 (מבקר 697 · PPPPPPPPPPPPPPPPP 🟠, שארית 923): כסף אישי בבנק בלי המילה «account» / «עובר ושב» במילים.
חוב 1,200 ₪. «I paid, 300 left in my bank / checking / savings» ו-«שילמתי, נשאר לי 300 בעובר ושב / בחיסכון» נרשמו
כיתרת חוב 300 («נשארו 300 ₪ לתשלום»). זה הכסף שנשאר ללקוח ⇒ בלי שורת יתרה, כמו «in my bank account» / «בבנק».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _pre(text):
    d = respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("text", [
    "I paid, 300 left in my bank", "I paid, 300 left in my checking", "I paid, 300 left in my savings",
    "I paid, I have only 300 left in our bank", "I paid, my bank has 300 left", "I paid, my savings have 300 left",
    "שילמתי, נשאר לי 300 בעובר ושב", "שילמתי, נשאר לי 300 בעוש", "שילמתי, נשאר לי 300 בעו״ש",
    "שילמתי, נשאר לנו 300 בחיסכון", "שילמתי, נשאר לי רק 300 ₪ בחסכונות",
])
def test_own_money_is_not_debt_remainder(text):
    assert "נשארו 300 ₪" not in _pre(text)


@pytest.mark.parametrize("text", [
    "I paid, 300 left to pay", "I paid, I still owe you 300", "I paid, 300 left in my bank with you",
    "I paid, my bank has 300 left to pay", "I paid, 300 left in your bank",
    "שילמתי, נשאר לי 300 לשלם", "שילמתי, נשאר לי 300", "שילמתי, נשאר לי 300 בעובר ושב אצלכם",
    "שילמתי, נשאר 300 בעובר ושב",
])
def test_debt_remainder_unchanged(text):
    assert "נשארו 300 ₪" in _pre(text)
