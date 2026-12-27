"""מבקר 864 · bbbbbbbbbbbbbbbbbbbbbbb 🟠: קצב «כל יום / כל N ימים / כל 3 שבועות» ⇒ הבטחה חלקית חד-פעמית, לא פריסה.

«אשלם 600 כל חודשיים» ⇒ PLAN_REQUEST 🗓 «פריסה בקצב שאינו חודשי» (תקין); «אשלם 100 כל שבוע» ⇒ PLAN_REQUEST + הערת-קצב
(תקין). אבל «אשלם 50 כל יום» / «אשלם 400 כל 10 ימים» / «אשלם 100 כל יומיים» / «אשלם 300 כל 3 שבועות» / «אשלם 50
ליום» ⇒ PROMISE partial «ישלם 50 ₪ (היתרה 1,150 פתוחה) בלי תאריך» — הבעלים לא רואה שזו בקשת פריסה חוזרת, והשהיה 3
ימים בלבד.
בקרות: «אשלם 600 כל חודשיים» ⇒ PLAN_REQUEST; «אשלם 100 כל שבוע» ⇒ PLAN_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["אשלם 50 כל יום", "אשלם 400 כל 10 ימים", "אשלם 100 כל יומיים", "אשלם 300 כל 3 שבועות"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="bbbbbbbbbbbbbbbbbbbbbbb: «50 כל יום» ⇒ PROMISE חלקי, לא פריסה")
@pytest.mark.parametrize("text", CASES)
def test_odd_cadence_is_plan(text):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אשלם 600 כל חודשיים", "אשלם 100 כל שבוע"])
def test_control(text):
    assert _d(text).intent == Intent.PLAN_REQUEST
