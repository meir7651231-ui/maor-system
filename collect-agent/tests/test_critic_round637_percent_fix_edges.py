"""מבקר 637 (HHHHHHHHHHHHHHH 🟠, תקיפת מנהל 850/636): תיקון האחוזים — שלושה קצוות.
חוב 1,200 ₪. «שילמתי 50%» ⇒ partial+percent_claim, «שילמתי 100%» ⇒ טענה מלאה (תקין, 850).
(א) «שילמתי 50% הנחה» ⇒ partial 50 ₪ והלקוח מקבל «רשמנו שהעברתם חלק מהסכום (50 ₪)» — הבאג של 636 חוזר כשמופיעה
מילה אחרי האחוז.
(ב) «שילמתי 0%» / «שילמתי 0 אחוז» / «שילמתי אפס אחוז» ⇒ PAID_CLAIM מלא: «תודה… עצרנו את התזכורות», השהיה עד 15.11
וכרטיס «טוען/ת ששילם/ה 1,200 ₪» — על הודעה שאומרת שלא שולם כלום.
(ג) «שילמתי 110%» / «שילמתי 200%» ⇒ מלא בלי overpaid_claim.
בקרות: «שילמתי 50%» ⇒ percent_claim; «שילמתי 100%» בלי partial; «שילמתי 1300» ⇒ overpaid_claim.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHH: «50% הנחה» ⇒ partial 50 ₪")
def test_percent_with_word_not_shekels():
    assert _d("שילמתי 50% הנחה").paid_agorot != 5000


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHH: «0%» ⇒ טענת תשלום מלאה + השהיה")
@pytest.mark.parametrize("text", ["שילמתי 0%", "שילמתי 0 אחוז", "שילמתי אפס אחוז"])
def test_zero_percent_not_full_claim(text):
    d = _d(text)
    assert d.intent != Intent.PAID_CLAIM or d.tags, (d.intent, d.tags, d.owner_summary)


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHH: מעל 100% ⇒ בלי overpaid_claim")
@pytest.mark.parametrize("text", ["שילמתי 110%", "שילמתי 200%"])
def test_over_hundred_percent_flagged(text):
    assert "overpaid_claim" in _d(text).tags


def test_control_percent_claim():
    assert "percent_claim" in _d("שילמתי 50%").tags


def test_control_hundred_full():
    assert "partial" not in _d("שילמתי 100%").tags


def test_control_overpaid():
    assert "overpaid_claim" in _d("שילמתי 1300").tags


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHH: מקצה לקצה — «0%» ⇒ תודה + עצירת תזכורות")
def test_end_to_end_zero_percent(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 0%")
    assert "עצרנו את התזכורות" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_partial_percent(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 50%")
    assert "עצרנו את התזכורות" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
