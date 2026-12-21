"""מבקר 724 (QQQQQQQQQQQQQQQQQQ 🟠): הבטחה לתאריך שעבר לפני ימים ספורים ⇒ מגולגלת לשנה הבאה, והלקוח מקבל אישור לכך.
היום בהקשר הבדיקה: 8.11.2026. «אשלם ב-5.11» / «אשלם ב-7.11» / «אשלם ב-1.11» / «אשלם ב-20.10» ⇒ promise_over_limit
על 5.11.**2027** (362 ימים): הלקוח מקבל «רשמנו שהתשלום צפוי עד יום שישי 5.11.2027», ובעל העסק נשאל «לאשר את יום שישי
5.11.2027?». תאריך שעבר לפני פחות מחודש הוא כמעט תמיד טעות-הקלדה או בלבול — לא בקשה לדחייה של שנה. (199 בדק תאריך-הפניה
*לפני* ההבטחה; כאן התאריך הוא ההבטחה עצמה.)
צפוי: לא לאשר ללקוח תאריך בשנה הבאה כשהיום-והחודש עברו לפני פחות מ-30 יום (לברר / לסמן vague, בלי «רשמנו… 2027»).
בקרות: «אשלם ב-8.11» ⇒ היום; «אשלם ב-5.1» (ינואר הבא) ⇒ over_limit לגיטימי; «אשלם ב-15.11» ⇒ 2026-11-15.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQQQ: תאריך שעבר לאחרונה ⇒ שנה הבאה")
@pytest.mark.parametrize("text", ["אשלם ב-5.11", "אשלם ב-7.11", "אשלם ב-1.11", "אשלם ב-20.10"])
def test_recent_past_not_next_year(text):
    d = _d(text)
    assert "2027" not in (d.reply or "") and "2027" not in (d.owner_summary or "").split("ההודעה:")[0], \
        (d.reply, d.owner_summary)


def test_control_today():
    assert str(_d("אשלם ב-8.11").promise_date) == "2026-11-08"


def test_control_future_this_month():
    assert str(_d("אשלם ב-15.11").promise_date) == "2026-11-15"


def test_control_january_next_year_over_limit():
    assert "promise_over_limit" in _d("אשלם ב-5.1").tags


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQQQ")
def test_end_to_end_recent_past(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם ב-5.11")
    assert "2027" not in (out.get("owner_summary") or "").split("ההודעה:")[0]


def test_control_end_to_end_future(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם ב-15.11")
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "15.11" in pre and "2027" not in pre
