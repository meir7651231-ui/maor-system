"""מבקר 758 · YYYYYYYYYYYYYYYYYYY 🟠: «just got paid» (=קיבלתי משכורת) ⇒ PAID_CLAIM «טוען/ת ששילם/ה 1,200 ₪».

ב-אנגלית «got paid» הוא «קיבלתי את המשכורת» — לא «שילמתי». אבל «just got paid», «got paid, sending it now»,
«got paid yesterday, paying now» ⇒ PAID_CLAIM: לבעלים «דנה כהן טוען/ת ששילם/ה 1,200 ₪. התזכורות הושהו עד שתבדקו» —
בעל העסק מחפש תשלום שלא בוצע (הלקוח/ה רק אמר/ה שהכסף אצלו/ה ושישלם/תשלם עכשיו), וההשהיה מתארכת ל-15.11.
בקרות: «I got paid today, will transfer tonight» / «קיבלתי משכורת, מעבירה עכשיו» ⇒ PROMISE; «I paid» ⇒ PAID_CLAIM.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

GOT_PAID = ["just got paid", "got paid, sending it now", "got paid yesterday, paying now"]
PROMISE_CONTROLS = ["I got paid today, will transfer tonight", "קיבלתי משכורת, מעבירה עכשיו",
                    "I got paid so I'll pay tomorrow"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYYYYY: «just got paid» ⇒ PAID_CLAIM «טוען/ת ששילם/ה 1,200 ₪»")
@pytest.mark.parametrize("text", GOT_PAID)
def test_got_paid_salary_not_paid_claim(text):
    d = _d(text)
    assert d.intent is not Intent.PAID_CLAIM, (d.intent, d.owner_summary)


@pytest.mark.parametrize("text", PROMISE_CONTROLS)
def test_control_got_paid_with_future_is_promise(text):
    assert _d(text).intent is Intent.PROMISE


def test_control_real_paid_claim():
    assert _d("I paid").intent is Intent.PAID_CLAIM
