"""מבקר 638 (IIIIIIIIIIIIIII 🟠, תקיפת מנהל 850/851): אחוז עשרוני וחלוקת אחוזים.
חוב 1,200 ₪. «שילמתי 50%» ⇒ percent_claim, «שילמתי 110%» ⇒ overpaid_claim (תקין, 850/851).
(א) אחוז עשרוני נקרא כשקלים: «שילמתי 99.9%» ⇒ partial 99.90 ₪, «שילמתי 100.5%» ⇒ partial 100.50 ₪ — הלקוח מקבל
«חלק מהסכום (99.90 ₪)».
(ב) חלוקת אחוזים שמסתכמת ל-100: «שילמתי 50% בביט ו-50% במזומן», «שילמתי 60% ו-40%» ⇒ partial + percent_claim
(הלקוח שילם הכול).
בקרות: «שילמתי 10%» ⇒ percent_claim; «שילמתי 110%» ⇒ overpaid_claim; «שילמתי 100%» בלי partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIII: אחוז עשרוני ⇒ שקלים")
@pytest.mark.parametrize("text,bad", [("שילמתי 99.9%", 9990), ("שילמתי 100.5%", 10050)])
def test_decimal_percent_not_shekels(text, bad):
    assert _d(text).paid_agorot != bad


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIII: 50%+50% ⇒ partial")
@pytest.mark.parametrize("text", ["שילמתי 50% בביט ו-50% במזומן", "שילמתי 60% ו-40%"])
def test_percent_split_full(text):
    assert "partial" not in _d(text).tags


def test_control_ten_percent():
    assert "percent_claim" in _d("שילמתי 10%").tags


def test_control_over_hundred():
    assert "overpaid_claim" in _d("שילמתי 110%").tags


def test_control_hundred():
    assert "partial" not in _d("שילמתי 100%").tags


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIIIIII: מקצה לקצה — «חלק מהסכום (99.90 ₪)»")
def test_end_to_end_decimal_percent(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 99.9%")
    assert "99.9" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_percent(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 50%")
    assert "(50 ₪)" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
