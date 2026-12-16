"""מבקר 629 (ZZZZZZZZZZZZZZ 🟡, תקיפת 839/625): אגורות במילים («ו-50 אגורות») נבלעות.
חוב 1,200 ₪. «שילמתי 1200.50» ⇒ 1,200.50 + overpaid_claim (תקין, 839). אבל אותו סכום במילים —
«שילמתי 1200 ו-50 אגורות» / «שילמתי 1,200 שקל ו-50 אגורות» ⇒ 1,200 בלי תג (תשלום-יתר נעלם),
ו-«שילמתי 1199 ו-50 אגורות» ⇒ 1,199 (סיכום שגוי ב-50 אגורות, מול «1199.50» ⇒ 1,199.50).
בקרות: «שילמתי 1200.50» ⇒ overpaid_claim; «שילמתי 1199.50» ⇒ 119950; «שילמתי 1200» בלי תג.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZ: «ו-50 אגורות» נבלע ⇒ 1,200 בלי תג")
@pytest.mark.parametrize("text", ["שילמתי 1200 ו-50 אגורות", "שילמתי 1,200 שקל ו-50 אגורות"])
def test_agorot_overpayment(text):
    d = _d(text)
    assert d.paid_agorot == 120050 and "overpaid_claim" in d.tags, (d.paid_agorot, d.tags)


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZ: «1199 ו-50 אגורות» ⇒ 119900")
def test_agorot_partial_amount():
    assert _d("שילמתי 1199 ו-50 אגורות").paid_agorot == 119950


def test_control_decimal_overpayment():
    d = _d("שילמתי 1200.50")
    assert d.paid_agorot == 120050 and "overpaid_claim" in d.tags


def test_control_decimal_partial():
    assert _d("שילמתי 1199.50").paid_agorot == 119950


def test_control_exact():
    assert _d("שילמתי 1200").tags == ()


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZ: מקצה לקצה — הכרטיס מציג 1,200 במקום 1,200.50")
def test_end_to_end_agorot(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 1200 ו-50 אגורות")
    assert "1,200.5" in svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]


def test_control_end_to_end_decimal(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 1200.50")
    assert "1,200.5" in svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
