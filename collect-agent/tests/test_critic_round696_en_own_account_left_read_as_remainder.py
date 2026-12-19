"""מבקר 696 (OOOOOOOOOOOOOOOOO 🟠): «I paid, I have 300 left in my account» (כסף בחשבון האישי) ⇒ נרשמת יתרת חוב 300.
חוב 1,200 ₪. 909 / 921 / 922 קבעו שכסף שנשאר ללקוח עצמו אינו יתרת החוב: «שילמתי, נשארו לי 300 בחשבון», «נשאר לי
רק 300 בחשבון», «נשארו לי 300 שקל בארנק», «I paid, my bank balance is 300» ⇒ מלא, בלי שורת סכום. אבל באנגלית —
«I paid, I have 300 left in my account», «I paid, only 300 left in my account», «I paid, my account has 300 left»
⇒ partial, ובעל העסק מקבל «לדבריו/ה נשארו 300 ₪ לתשלום — כלומר שולמו כ-900 ₪» — יתרה שהלקוח לא אמר.
בקרות: «שילמתי, נשארו לי 300 בחשבון» / «I paid, my bank balance is 300» ⇒ מלא; «I paid, 300 left to pay» / «I paid,
I still owe you 300» ⇒ partial + «נשארו 300 ₪».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOO: כסף בחשבון האישי באנגלית נקרא כיתרת חוב")
@pytest.mark.parametrize("text", ["I paid, I have 300 left in my account", "I paid, only 300 left in my account",
                                  "I paid, my account has 300 left"])
def test_own_account_not_remainder(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["שילמתי, נשארו לי 300 בחשבון", "I paid, my bank balance is 300"])
def test_control_own_money_full(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["I paid, 300 left to pay", "I paid, I still owe you 300"])
def test_control_remainder(text):
    assert "נשארו 300 ₪" in _pre(_d(text))


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOOO: מקצה לקצה")
def test_end_to_end_own_account(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, I have 300 left in my account")
    assert "נשארו 300 ₪" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_left_to_pay(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "I paid, 300 left to pay")
    assert "נשארו 300 ₪" in (out.get("owner_summary") or "").split("ההודעה:")[0]
