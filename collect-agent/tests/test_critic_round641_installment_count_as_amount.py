"""מבקר 641 (LLLLLLLLLLLLLLL 🟠): ספירת תשלומים נקראת כסכום / תשלום ראשון נקרא כמלא.
חוב 1,200 ₪.
(א) «שילמתי 2 מתוך 3 תשלומים» ⇒ partial 2 ₪ (paid_agorot=200) — הלקוח מקבל «חלק מהסכום (2 ₪)».
(ב) «שילמתי את התשלום הראשון», «שילמתי את התשלום הראשון מתוך שלושה», «שילמתי תשלום אחד» ⇒ PAID_CLAIM בלי partial
⇒ «עצרנו את התזכורות» וכרטיס «טוען/ת ששילם/ה 1,200 ₪», למרות שהלקוח אומר שזה רק חלק.
(«שילמתי את המקדמה» / «רק את המקדמה» ⇒ partial — תקין.)
בקרות: «שילמתי את המקדמה» ⇒ partial; «שילמתי 600» ⇒ 60000 partial; «שילמתי את כל התשלומים» בלי partial.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLL: «2 מתוך 3 תשלומים» ⇒ 2 ₪")
def test_count_not_amount():
    assert _d("שילמתי 2 מתוך 3 תשלומים").paid_agorot != 200


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLL: תשלום ראשון ⇒ טענה מלאה")
@pytest.mark.parametrize("text", [
    "שילמתי את התשלום הראשון", "שילמתי את התשלום הראשון מתוך שלושה", "שילמתי תשלום אחד",
])
def test_first_installment_is_partial(text):
    assert "partial" in _d(text).tags, _d(text).owner_summary


def test_control_deposit_partial():
    assert "partial" in _d("שילמתי את המקדמה").tags


def test_control_amount_partial():
    d = _d("שילמתי 600")
    assert d.paid_agorot == 60000 and "partial" in d.tags


def test_control_all_installments():
    assert "partial" not in _d("שילמתי את כל התשלומים").tags


@pytest.mark.xfail(strict=True, reason="LLLLLLLLLLLLLLL: מקצה לקצה — «חלק מהסכום (2 ₪)»")
def test_end_to_end_count(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 2 מתוך 3 תשלומים")
    assert "(2 ₪)" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_partial(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600")
    assert "(600 ₪)" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
