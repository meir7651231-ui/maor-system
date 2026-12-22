"""מבקר 766 · GGGGGGGGGGGGGGGGGGGG 🟠: «I'll pay now» / «paying now» ⇒ הבטחה בלי תאריך + «עד איזה תאריך בערך?».

בעברית «אשלם עכשיו» / «אני משלמת עכשיו» / «מעבירה עכשיו» / «אשלם מיד» ⇒ promise_date=היום (8.11).
באנגלית «I'll pay now»,
«paying now», «sending it now», «I'll transfer it now», «I'll pay right away», «I'll pay in a minute»,
«I'll pay in an hour»
⇒ promise_date=None, השהיה 3 ימים, והתשובה האוטומטית: «כדי שלא נטריד סתם — עד איזה תאריך בערך יהיה נוח לכם?» — שואלים
לקוח/ה שמשלם/ת **ברגע זה** עד מתי ישלם/תשלם. «I'm paying it right now» ⇒ UNKNOWN. גם «אשלם עוד שעה» ⇒ בלי תאריך.
בקרות: «I'll pay tonight» / «אשלם עכשיו» ⇒ 8.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

NOW = ["I'll pay now", "paying now", "sending it now", "I'll transfer it now", "I'll pay right away",
       "I'll pay in a minute",
       "I'll pay in an hour", "I'm paying it right now", "אשלם עוד שעה"]
CONTROLS = ["I'll pay tonight", "אשלם עכשיו", "אני משלמת עכשיו", "אשלם מיד"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGGGGGG: «I'll pay now» ⇒ «עד איזה תאריך בערך?»")
@pytest.mark.parametrize("text", NOW)
def test_pay_now_dated_today(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-08", (d.intent, d.promise_date, d.reply)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_today(text):
    assert str(_d(text).promise_date) == "2026-11-08"
