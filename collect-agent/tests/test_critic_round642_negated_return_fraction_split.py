"""מבקר 642 (MMMMMMMMMMMMMMM 🟡, תקיפת מנהל 855/640): «חזר» בחלוקת שברים — שלילה ותיקון לא מזוהים.
חוב 1,200 ₪. «שילמתי חצי וחצי ממנו חזר» ⇒ partial + paid_part_failed (תקין, 855).
(א) שלילה: «שילמתי חצי וחצי ממנו לא חזר», «שילמתי חצי וחצי, לא חזר כלום» ⇒ partial (מנגד «חצי בביט וחצי במזומן»
⇒ fraction_split מלא) — הלקוח שמדגיש ששום דבר לא חזר מקבל «חלק מהסכום».
(ב) תשלום חוזר: «שילמתי חצי וחצי חזר אבל העברתי שוב», «שילמתי חצי וחצי שחזר אחר כך שילמתי שוב» ⇒ partial
(+paid_part_failed) על תשלום מלא.
בקרות: «חצי בביט וחצי במזומן» ⇒ fraction_split; «חצי וחצי ממנו חזר» ⇒ paid_part_failed; «הכרטיס נדחה אז שילמתי
בביט 1200» ⇒ מלא (848).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMM: שלילה / תשלום חוזר ⇒ partial")
@pytest.mark.parametrize("text", [
    "שילמתי חצי וחצי ממנו לא חזר",
    "שילמתי חצי וחצי, לא חזר כלום",
    "שילמתי חצי וחצי חזר אבל העברתי שוב",
    "שילמתי חצי וחצי שחזר אחר כך שילמתי שוב",
])
def test_not_partial(text):
    assert "partial" not in _d(text).tags, _d(text).tags


def test_control_split():
    assert "fraction_split" in _d("שילמתי חצי בביט וחצי במזומן").tags


def test_control_failed_half():
    assert "paid_part_failed" in _d("שילמתי חצי וחצי ממנו חזר").tags


def test_control_declined_then_paid():
    assert "partial" not in _d("הכרטיס נדחה אז שילמתי בביט 1200").tags


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMM: מקצה לקצה — «חלק מהסכום» על «לא חזר»")
def test_end_to_end_negated(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי חצי וחצי ממנו לא חזר")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_split(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי חצי בביט וחצי במזומן")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
