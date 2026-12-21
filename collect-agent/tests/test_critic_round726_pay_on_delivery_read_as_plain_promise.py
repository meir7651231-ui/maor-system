"""מבקר 726 (SSSSSSSSSSSSSSSSSS 🟠): «אשלם כשתסיימו / when you deliver» ⇒ הבטחה רגילה בלי סימון.
108 קבע ש«אם הביטוח ישלם» הוא תנאי ולא הבטחה. אבל תשלום מותנה-באספקה: «I'll pay once the job is done»,
«I'll pay when you deliver», «I'll pay after delivery», «I'll pay when the work is complete», «אשלם כשהעבודה תסתיים»,
«אשלם אחרי שתסיימו» ⇒ PROMISE «אמר/ה שישלם/תשלם (בלי תאריך). שאלתי עד מתי» — הבוט שואל «עד איזה תאריך?» לקוח
שאומר שהעבודה עוד לא הסתיימה, ובעל העסק לא רואה את טענת אי-ההשלמה (קרוב ל-725).
בקרות: «אשלם מחר» / «I'll pay tomorrow» ⇒ PROMISE עם תאריך; «you never delivered» ⇒ DISPUTE.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSSSSS: תשלום מותנה-באספקה ⇒ הבטחה רגילה")
@pytest.mark.parametrize("text", ["I'll pay once the job is done", "I'll pay when you deliver",
                                  "I'll pay after delivery", "I'll pay when the work is complete",
                                  "אשלם כשהעבודה תסתיים", "אשלם אחרי שתסיימו"])
def test_pay_on_delivery_not_plain_promise(text):
    assert _d(text).intent.name != "PROMISE"


@pytest.mark.parametrize("text,iso", [("אשלם מחר", "2026-11-09"), ("I'll pay tomorrow", "2026-11-09")])
def test_control_plain_promise(text, iso):
    d = _d(text)
    assert d.intent.name == "PROMISE" and str(d.promise_date) == iso


def test_control_never_delivered_dispute():
    assert _d("you never delivered").intent.name == "DISPUTE"


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSSSSS")
def test_end_to_end_pay_on_delivery(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם כשהעבודה תסתיים")
    assert "אמר/ה שישלם/תשלם (בלי תאריך)" not in (out.get("owner_summary") or "")


def test_control_end_to_end_plain_promise(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם מחר")
    assert "9.11" in (out.get("owner_summary") or "")
