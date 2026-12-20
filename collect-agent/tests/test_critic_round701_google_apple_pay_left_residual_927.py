"""מבקר 701 (TTTTTTTTTTTTTTTTT 🟠, שארית 927): כסף שנשאר ב-Google Pay / Apple Pay ⇒ נרשמת יתרת חוב 300.
חוב 1,200 ₪. 927 קבע שכסף באפליקציית-תשלום אישית אינו יתרת החוב: «שילמתי, נשאר לי 300 בביט / בפייבוקס / בפפר»,
«I paid, 300 left in my PayPal / Revolut» ⇒ מלא, בלי שורת סכום. אבל «שילמתי, נשאר לי 300 בגוגל פיי», «שילמתי, נשאר
לי 300 באפל פיי», «I paid, 300 left in my Apple Pay», «I paid, 300 left in Google Pay» ⇒ partial, ובעל העסק מקבל
«לדבריו/ה נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪».
בקרות: «שילמתי, נשאר לי 300 בביט» / «I paid, 300 left in my Revolut» ⇒ מלא; «I paid, 300 left to pay» ⇒ partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTTT: Google/Apple Pay אישי נקרא כיתרת חוב")
@pytest.mark.parametrize("text", ["שילמתי, נשאר לי 300 בגוגל פיי", "שילמתי, נשאר לי 300 באפל פיי",
                                  "I paid, 300 left in my Apple Pay", "I paid, 300 left in Google Pay"])
def test_google_apple_pay_not_remainder(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["שילמתי, נשאר לי 300 בביט", "שילמתי, נשאר לי 300 בפפר",
                                  "I paid, 300 left in my Revolut"])
def test_control_own_wallet_full(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["I paid, 300 left to pay", "שילמתי, היתרה היא 300"])
def test_control_remainder(text):
    assert "נשארו 300 ₪" in _pre(_d(text))


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTTT: מקצה לקצה")
def test_end_to_end_google_pay(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשאר לי 300 בגוגל פיי")
    assert "נשארו 300 ₪" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
