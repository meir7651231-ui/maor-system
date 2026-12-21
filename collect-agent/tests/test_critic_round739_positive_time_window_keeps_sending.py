"""מבקר 739 · FFFFFFFFFFFFFFFFFFF 🔴: בקשת חלון-זמן בצורה **חיובית** ⇒ stop=NONE (התזכורות ממשיכות).

הכרעת 798 (test_legal_time_window_798): בקשת חלון-זמן לעולם לא ממשיכה לשלוח — PAUSE (בלי פקיעה, בלי מענה, עם כרטיס)
או PERMANENT. הצורה השלילית מכוסה («אל תשלחו לי בשבת», «please don't text me before 9am», «don't text me on weekends»
⇒ PAUSE), וגם «only text me in the evening» / «please only text me after 6pm» ⇒ PAUSE. אבל «תשלחו רק אחרי 18:00»,
«תשלחו לי רק בערב», «לא בבוקר בבקשה», «only on weekends please» ⇒ UNKNOWN עם stop=NONE: התזכורת הבאה יוצאת
בדיוק בשעה שהלקוח/ה ביקש/ה שלא.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

POSITIVE_WINDOW = [
    "תשלחו רק אחרי 18:00",
    "תשלחו לי רק בערב",
    "לא בבוקר בבקשה",
    "only on weekends please",
]
CONTROLS = ["אל תשלחו לי בשבת", "please don't text me before 9am", "don't text me on weekends",
            "only text me in the evening", "please only text me after 6pm", "אל תשלחו לפני 9 בבוקר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFFFFF: חלון-זמן חיובי ⇒ stop=NONE")
@pytest.mark.parametrize("text", POSITIVE_WINDOW)
def test_positive_time_window_never_keeps_sending(text):
    d = _d(text)
    assert d.stop in (Stop.PAUSE, Stop.PERMANENT), (text, d.intent.name, d.stop)


@pytest.mark.parametrize("text", CONTROLS)
def test_controls_window_pauses(text):
    d = _d(text)
    assert d.stop in (Stop.PAUSE, Stop.PERMANENT) and not d.auto_send


@pytest.mark.parametrize("text", ["אשלם רק אחרי 18:00", "I can only pay on weekends", "שילמתי בערב"])
def test_controls_not_contact_window(text):
    assert "time_window" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFFFFF: end-to-end — אין השהיה")
def test_e2e_positive_window_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "תשלחו רק אחרי 18:00")
    r = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1")
    assert r["opted_out"] or r["paused_reason"]


def test_e2e_control(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אל תשלחו לי בשבת")
    r = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE id=1")
    assert r["opted_out"] or r["paused_reason"]
