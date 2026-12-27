"""מבקר 866 · ddddddddddddddddddddddd 🟠: קצב חודשי מעוגן («כל ראש חודש», «בכל 10 לחודש») ⇒ הבטחה חלקית חד-פעמית.

«אשלם 300 כל חודש» ⇒ PLAN_REQUEST «4 תשלומים חודשיים של 300 ₪» (תקין). אבל כשהקצב מעוגן לנקודה בחודש: «אשלם 300 כל
ראש חודש» / «כל תחילת חודש» / «כל סוף חודש» / «בכל 10 לחודש» / «כל 1 לחודש» / «בתחילת כל חודש» / «at the start of
every month» ⇒ PROMISE partial «ישלם 300 ₪ (היתרה 900 פתוחה) בלי תאריך» — אין טיוטת פריסה, השהיה 3 ימים, והבעלים לא
רואה שהלקוח ביקש תשלומים חודשיים.
בקרות: «אשלם 300 כל חודש» / «אשלם 300 כל חודש ב-20 לחודש» ⇒ PLAN_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["אשלם 300 כל ראש חודש", "אשלם 300 בכל 10 לחודש", "אשלם 300 בסוף כל חודש",
         "I'll pay 300 at the start of every month"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ddddddddddddddddddddddd: «300 כל ראש חודש» ⇒ PROMISE חלקי")
@pytest.mark.parametrize("text", CASES)
def test_monthly_anchor_is_plan(text):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אשלם 300 כל חודש", "אשלם 300 כל חודש ב-20 לחודש"])
def test_control(text):
    assert _d(text).intent == Intent.PLAN_REQUEST
