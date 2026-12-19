"""מבקר 699 (RRRRRRRRRRRRRRRRR 🟠, שארית 925): כסף שנשאר באפליקציית-תשלום אישית ⇒ נרשמת יתרת חוב 300.
חוב 1,200 ₪. 923/925 קבעו שכסף אישי אינו יתרת החוב: «I paid, 300 left in my bank / checking / savings / wallet / on
my card», «שילמתי, נשאר לי 300 בבנק / בעובר ושב / בכרטיס / בארנק» ⇒ מלא, בלי שורת סכום. אבל באפליקציות-תשלום —
«שילמתי, נשאר לי 300 בביט», «נשאר לי 300 בפייבוקס», «נשארו לי 300 בפייפאל», «I paid, 300 left in my PayPal», «I
paid, 300 left in my Venmo» ⇒ partial, ובעל העסק מקבל «לדבריו/ה נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪».
בקרות: «שילמתי, נשאר לי 300 בכרטיס» / «בארנק» / «I paid, 300 left in my wallet» ⇒ מלא; «I paid, 300 left to pay» /
«שילמתי, נשאר לי 300 בעובר ושב אצלכם» ⇒ partial + «נשארו 300 ₪».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRRR: כסף באפליקציית-תשלום אישית נקרא כיתרת חוב")
@pytest.mark.parametrize("text", ["שילמתי, נשאר לי 300 בביט", "שילמתי, נשאר לי 300 בפייבוקס",
                                  "שילמתי, נשארו לי 300 בפייפאל", "I paid, 300 left in my PayPal",
                                  "I paid, 300 left in my Venmo"])
def test_own_wallet_app_not_remainder(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["שילמתי, נשאר לי 300 בכרטיס", "שילמתי, נשאר לי 300 בארנק",
                                  "I paid, 300 left in my wallet"])
def test_control_own_money_full(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["I paid, 300 left to pay", "שילמתי, נשאר לי 300 בעובר ושב אצלכם"])
def test_control_remainder(text):
    assert "נשארו 300 ₪" in _pre(_d(text))


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRRR: מקצה לקצה")
def test_end_to_end_own_bit(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשאר לי 300 בביט")
    assert "נשארו 300 ₪" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_own_card(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשאר לי 300 בכרטיס")
    assert "נשארו 300 ₪" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
