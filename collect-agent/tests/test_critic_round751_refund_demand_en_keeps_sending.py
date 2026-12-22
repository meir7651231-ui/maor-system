"""מבקר 751 · RRRRRRRRRRRRRRRRRRR 🟠: דרישת החזר כספי באנגלית / «תחזירו לי את הכסף» ⇒ UNKNOWN בלי השהיה.

בעברית «אני רוצה החזר», «אני דורשת החזר כספי», «מגיע לי החזר» ⇒ DISPUTE + השהיה + הסלמה דחופה. אבל כל דרישת-החזר
באנגלית — «I want a refund», «I demand a refund», «I want my money back», «give me my money back», «refund me please»,
«can I get a refund?», «I'd like a refund please» — וגם העברית «תחזירו לי את הכסף» ⇒ UNKNOWN + Stop.NONE + NORMAL:
התזכורת הבאה דורשת תשלום ממי שדורש/ת את הכסף בחזרה — מחלוקת שלא נעצרה.
מקצה לקצה: «I demand a refund» ⇒ paused_reason=None.
בקרות: «אני רוצה החזר», «אני דורשת החזר כספי», «מגיע לי החזר», «I was double charged» ⇒ DISPUTE + השהיה.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

REFUND = ["I want a refund", "I demand a refund", "I want my money back", "give me my money back", "refund me please",
          "can I get a refund?", "I'd like a refund please", "תחזירו לי את הכסף"]
CONTROLS = ["אני רוצה החזר", "אני דורשת החזר כספי", "מגיע לי החזר", "I was double charged"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRRRRR: «I demand a refund» ⇒ UNKNOWN + Stop.NONE")
@pytest.mark.parametrize("text", REFUND)
def test_refund_demand_pauses(text):
    d = _d(text)
    assert d.stop is not Stop.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_hebrew_refund_is_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE and d.stop is Stop.PAUSE and d.escalate is Escalation.URGENT


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRRRRRRRR: מקצה לקצה «I demand a refund» ⇒ paused_reason=None")
def test_e2e_demand_refund_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I demand a refund")
    assert dict(svc.db.one("SELECT paused_reason FROM customers WHERE id=1"))["paused_reason"]


def test_e2e_control_hebrew_refund_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אני דורשת החזר כספי")
    assert dict(svc.db.one("SELECT paused_reason FROM customers WHERE id=1"))["paused_reason"]
