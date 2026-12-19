"""מבקר 697 (PPPPPPPPPPPPPPPPP 🟠, שארית 923): «I paid, 300 left in my bank» / «בעובר ושב» ⇒ נרשמת יתרת חוב 300.
חוב 1,200 ₪. 923 קבע ש-«I paid, I have 300 left in my account» / «my account has 300 left» / «300 left in my bank
account» / «300 left in my wallet» / «שילמתי, נשאר לי 300 בבנק» / «בעו"ש» ⇒ מלא, בלי שורת סכום (כסף אישי, לא יתרת
החוב). אבל אותו דבר במילים אחרות — «I paid, 300 left in my bank», «I paid, 300 left in my checking», «I paid, 300
left in my savings», «שילמתי, נשאר לי 300 בעובר ושב» ⇒ partial, ובעל העסק מקבל «לדבריו/ה נשארו 300 ₪ לתשלום —
כלומר שולמו כ-900 ₪».
בקרות: «I paid, 300 left in my bank account» / «שילמתי, נשאר לי 300 בבנק» / «שילמתי, נשאר לי 300 בעו"ש» ⇒ מלא;
«I paid, 300 left to pay» / «I paid, I still owe you 300» ⇒ partial + «נשארו 300 ₪».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPPP: כסף בבנק / בעובר ושב נקרא כיתרת חוב")
@pytest.mark.parametrize("text", ["I paid, 300 left in my bank", "I paid, 300 left in my checking",
                                  "I paid, 300 left in my savings", "שילמתי, נשאר לי 300 בעובר ושב"])
def test_own_bank_not_remainder(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["I paid, 300 left in my bank account", "שילמתי, נשאר לי 300 בבנק",
                                  'שילמתי, נשאר לי 300 בעו"ש'])
def test_control_own_money_full(text):
    assert "נשארו 300 ₪" not in _pre(_d(text))


@pytest.mark.parametrize("text", ["I paid, 300 left to pay", "I paid, I still owe you 300"])
def test_control_remainder(text):
    assert "נשארו 300 ₪" in _pre(_d(text))


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPPPPPPP: מקצה לקצה")
def test_end_to_end_own_checking(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשאר לי 300 בעובר ושב")
    assert "נשארו 300 ₪" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_own_bank(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, נשאר לי 300 בבנק")
    assert "נשארו 300 ₪" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
