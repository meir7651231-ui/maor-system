"""מבקר 780 · UUUUUUUUUUUUUUUUUUUU 🟠: אחרי 0cf0e5a8 (778) — «2 תשלומים של 12 חודשים» ⇒ partial 24 ₪.

התיקון של 778 מכפיל «N תשלומים של X»: «שילמתי 2 תשלומים של 400» ⇒ 800 ₪ (תקין). אבל X שאינו סכום מוכפל גם הוא:
«שילמתי 2 תשלומים של 12 חודשים» ⇒ paid_agorot=2400 ולבעלים «טוען/ת ששילם/ה חלק (24 ₪) מתוך 1,200 ₪» — סכום מומצא;
לפני 0cf0e5a8 (נבדק ב-worktree) ⇒ בלי סכום. שארית: «שילמתי 2 תשלומים של 400 בחודש שעבר» (בלי מטבע) ⇒ עדיין בלי סכום
(«…של 400 ש"ח בחודש שעבר» ⇒ 800, תקין). בקרות: «I paid 2 installments of 12 months» ⇒ installment_count_claim בלי סכום.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUUUUUU: «2 תשלומים של 12 חודשים» ⇒ 24 ₪")
def test_months_count_not_amount():
    d = _d("שילמתי 2 תשלומים של 12 חודשים")
    assert d.paid_agorot != 2400, (d.paid_agorot, d.owner_summary)


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUUUUUUUU: «2 תשלומים של 400 בחודש שעבר» ⇒ בלי סכום")
def test_n_payments_of_x_with_time_tail():
    assert _d("שילמתי 2 תשלומים של 400 בחודש שעבר").paid_agorot == 80000


@pytest.mark.parametrize(("text", "agorot"), [("שילמתי 2 תשלומים של 400", 80000),
                                               ('שילמתי 2 תשלומים של 400 ש"ח בחודש שעבר', 80000)])
def test_control_multiplied(text, agorot):
    assert _d(text).paid_agorot == agorot


def test_control_en_months_no_amount():
    assert _d("I paid 2 installments of 12 months").paid_agorot is None
