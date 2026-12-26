"""מבקר 847 · KKKKKKKKKKKKKKKKKKKKKKK 🟠: «אשלם … בתשלום כפול» (הבטחה) ⇒ 🔴 DISPUTE.

«חייבו אותי כפול» / «יש לי תשלום כפול» / «קיבלתי חיוב כפול» ⇒ DISPUTE (תקין). אבל «אשלם מחר בתשלום כפול» /
«אשלם בתשלום כפול» / «אשלם בתשלומים כפולים» / «אשלם בשני תשלומים כפולים» ⇒ 🔴 «חולק/ת על החוב. התזכורות הושהו» — לקוח
שמבטיח לשלם (אולי יותר) מסומן כמי שחולק על החוב, והמועד (מחר) אובד. מנגד «אשלם כפול מחר» ⇒ ⚠️ promise_over_balance
(1030, תקין); «I'll pay in a double payment» ⇒ PROMISE.
בקרות: «קיבלתי חיוב כפול» ⇒ DISPUTE; «אשלם כפול מחר» ⇒ PROMISE.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["אשלם מחר בתשלום כפול", "אשלם בתשלום כפול", "אשלם בתשלומים כפולים", "אשלם בשני תשלומים כפולים"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKKKKKKKKK: «אשלם מחר בתשלום כפול» ⇒ DISPUTE")
@pytest.mark.parametrize("text", CASES)
def test_double_payment_promise_not_dispute(text):
    d = _d(text)
    assert d.intent != Intent.DISPUTE, (d.intent, d.owner_summary[:80])


def test_control_double_charge():
    assert _d("קיבלתי חיוב כפול").intent == Intent.DISPUTE


def test_control_double_promise():
    assert _d("אשלם כפול מחר").intent == Intent.PROMISE
