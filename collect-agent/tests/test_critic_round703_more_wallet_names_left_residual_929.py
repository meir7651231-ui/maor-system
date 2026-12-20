"""מבקר 703 (VVVVVVVVVVVVVVVVV 🟠, שארית 929): כסף שנשאר ב-Google Wallet / Apple Cash / Wise ⇒ נרשמת יתרה 300.
חוב 1,200 ₪. 927/929 קבעו שכסף בארנק-דיגיטלי אישי אינו יתרת החוב: «I paid, 300 left in my Apple Pay / Samsung Pay /
Cash App / Zelle», «שילמתי, נשאר לי 300 בגוגל פיי / בסמסונג פיי» ⇒ מלא, בלי שורת סכום. אבל «I paid, 300 left in my
Google Wallet», «I paid, 300 left in Apple Cash», «I paid, 300 left in my Wise», «שילמתי, נשאר לי 300 בגוגל וולט» ⇒
partial, ובעל העסק מקבל «לדבריו/ה נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪».
בקרות: «I paid, 300 left in my Samsung Pay» / «שילמתי, נשאר לי 300 בסמסונג פיי» ⇒ מלא; «I paid, 300 left to pay via
Apple Pay» / «שילמתי בגוגל פיי, נשאר 300» ⇒ partial + «נשארו 300 ₪».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVVV: ארנקים נוספים נקראים כיתרת חוב")
@pytest.mark.parametrize("text", ["I paid, 300 left in my Google Wallet", "I paid, 300 left in Apple Cash",
                                  "I paid, 300 left in my Wise", "שילמתי, נשאר לי 300 בגוגל וולט"])
def test_more_wallets_not_remainder(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["I paid, 300 left in my Samsung Pay", "שילמתי, נשאר לי 300 בסמסונג פיי",
                                  "I paid, 300 left in my Zelle"])
def test_control_known_wallet_full(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["I paid, 300 left to pay via Apple Pay", "שילמתי בגוגל פיי, נשאר 300"])
def test_control_remainder(text):
    assert "נשארו 300 ₪" in _pre(_d(text))


@pytest.mark.xfail(strict=True, reason="VVVVVVVVVVVVVVVVV: מקצה לקצה")
def test_end_to_end_google_wallet(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, 300 left in my Google Wallet")
    assert "נשארו 300 ₪" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
