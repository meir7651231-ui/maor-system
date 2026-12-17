"""מבקר 643 (NNNNNNNNNNNNNNN 🟠, תקיפת מנהל 856/641): ספירת תשלומים — התיקון לא עקבי.
חוב 1,200 ₪. «שילמתי 2 מתוך 3 תשלומים» ⇒ partial + installment_count_claim, «3 מתוך 3 תשלומים» ⇒ מלא (תקין, 856).
(א) «שילמתי את 3 התשלומים» ⇒ partial 3 ₪ — הלקוח מקבל «חלק מהסכום (3 ₪)» (שורש 641 שרד).
(ב) «שילמתי 3 תשלומים מתוך 3» (סדר הפוך) ⇒ partial; «שילמתי את התשלום השלישי והאחרון» ⇒ partial
(מנגד «את התשלום האחרון» ⇒ מלא).
(ג) «סיימתי לשלם את כל התשלומים» ⇒ PLAN_REQUEST — הלקוח שסיים מקבל הצעת פריסה ל-1,200 ₪.
בקרות: «3 מתוך 3 תשלומים» בלי partial; «2 מתוך 3 תשלומים» ⇒ partial; «את התשלום האחרון» בלי partial.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNN: «את 3 התשלומים» ⇒ 3 ₪")
def test_count_not_amount():
    assert _d("שילמתי את 3 התשלומים").paid_agorot != 300


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNN: כל התשלומים / האחרון ⇒ partial")
@pytest.mark.parametrize("text", ["שילמתי 3 תשלומים מתוך 3", "שילמתי את התשלום השלישי והאחרון"])
def test_all_installments_full(text):
    assert "partial" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNN: «סיימתי לשלם את כל התשלומים» ⇒ הצעת פריסה")
def test_finished_not_plan_offer():
    assert _d("סיימתי לשלם את כל התשלומים").intent != Intent.PLAN_REQUEST


def test_control_three_of_three():
    assert "partial" not in _d("שילמתי 3 מתוך 3 תשלומים").tags


def test_control_two_of_three():
    assert "partial" in _d("שילמתי 2 מתוך 3 תשלומים").tags


def test_control_last():
    assert "partial" not in _d("שילמתי את התשלום האחרון").tags


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNN: מקצה לקצה — «חלק מהסכום (3 ₪)»")
def test_end_to_end_three_installments(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי את 3 התשלומים")
    assert "(3 ₪)" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_partial_amount(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600")
    assert "(600 ₪)" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
