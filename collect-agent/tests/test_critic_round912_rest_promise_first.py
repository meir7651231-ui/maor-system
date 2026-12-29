"""מבקר 912 · yyyyyyyyyyyyyyyyyyyyyyyy 🟠: «את השאר אשלם מחר, כבר שילמתי 500» ⇒ partial בלי rest_promised ובלי תאריך.

«שילמתי 500, את השאר אשלם מחר» / «I paid 500, will pay the rest tomorrow» / «paid 500 already, rest on friday» ⇒
PAID_CLAIM + partial + rest_promised + promise_date «התחייב/ה לשלם את היתרה עד…; התזכורות מושהות» (תקין). אבל כשההבטחה
באה לפני טענת-התשלום: «את השאר אשלם מחר, כבר שילמתי 500» / «I'll pay the rest tomorrow, I already paid 500» / «את
היתרה אעביר ביום חמישי, שילמתי כבר 500» / «the rest next week, I paid 500 already» ⇒ partial בלבד, promise_date=None —
ההתחייבות ליתרה אובדת והתזכורות לא מושהות עד המועד.
בקרות: «שילמתי 500, את השאר אשלם מחר» / «I paid 500, will pay the rest tomorrow» ⇒ rest_promised.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["את השאר אשלם מחר, כבר שילמתי 500", "I'll pay the rest tomorrow, I already paid 500",
         "את היתרה אעביר ביום חמישי, שילמתי כבר 500", "the rest next week, I paid 500 already"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="yyyyyyyyyyyyyyyyyyyyyyyy: promise-first ⇒ no rest_promised")
@pytest.mark.parametrize("text", CASES)
def test_rest_promise_first(text):
    d = _d(text)
    assert "rest_promised" in d.tags and d.promise_date, (d.intent, d.tags, d.promise_date)


@pytest.mark.parametrize("text", ["שילמתי 500, את השאר אשלם מחר", "I paid 500, will pay the rest tomorrow"])
def test_control(text):
    d = _d(text)
    assert "rest_promised" in d.tags and d.promise_date
