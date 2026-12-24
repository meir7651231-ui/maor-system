"""מבקר 796 · KKKKKKKKKKKKKKKKKKKKK 🟠: בקשת פריסה שבועית לא מזוהה — «can I pay 50 a week?» ⇒ HOW_TO_PAY + קישור.

«can I pay 300 a month?» / «אפשר לשלם 300 כל חודש?» ⇒ PLAN_REQUEST עם טיוטת-הצעה, אבל בתדירות שבועית/דו-שבועית:
«can I pay 50 a week?» / «can I pay weekly?» / «can I pay 100 every two weeks?» ⇒ HOW_TO_PAY (נשלח קישור תשלום כאילו
שאל/ה איך משלמים); «אפשר לשלם 100 כל שבוע?» / «אפשר לשלם כל שבועיים?» / «I can pay 100 every week» ⇒ UNKNOWN.
הבעלים לא רואה/ה שזו בקשת פריסה; הלקוח/ה מקבל/ת קישור לתשלום מלא במקום תשובה.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

WEEKLY = ["can I pay 50 a week?", "can I pay 100 every two weeks?", "אפשר לשלם 100 כל שבוע?", "אפשר לשלם כל שבועיים?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKKKKKKK: «can I pay 50 a week?» ⇒ HOW_TO_PAY")
@pytest.mark.parametrize("text", WEEKLY)
def test_weekly_plan_is_plan_request(text):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["can I pay 300 a month?", "אפשר לשלם 300 כל חודש?", "אפשר לפרוס ל-3 חודשים?"])
def test_control_monthly_plan_request(text):
    assert _d(text).intent is Intent.PLAN_REQUEST
