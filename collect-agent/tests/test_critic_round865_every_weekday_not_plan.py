"""מבקר 865 · ccccccccccccccccccccccc 🟠: «כל יום ראשון / כל יום חמישי» ⇒ הבטחה חד-פעמית, לא פריסה שבועית.

«אשלם 100 כל שבוע» / «אשלם 100 כל שבוע ביום ראשון» ⇒ PLAN_REQUEST (תקין). אבל «אשלם 100 כל יום ראשון» / «אשלם 200 כל
יום חמישי» / «אשלם 100 בכל יום שישי» / «אשלם כל יום שני 100» / «I'll pay 100 every Monday» ⇒ PROMISE «התחייב/ה לשלם
100 ₪ עד 15.11» (או 9.11 בלי partial / בלי תאריך) — הבעלים רואה הבטחה חד-פעמית, הלקוח ביקש תשלום שבועי חוזר, ואחרי
התשלום הראשון התזכורות חוזרות כאילו הלקוח לא עמד בהבטחה.
בקרות: «אשלם 100 כל שבוע» / «אשלם 100 כל שבוע ביום ראשון» ⇒ PLAN_REQUEST.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["אשלם 100 כל יום ראשון", "אשלם 200 כל יום חמישי", "אשלם כל יום שני 100", "I'll pay 100 every Monday"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ccccccccccccccccccccccc: «100 כל יום ראשון» ⇒ PROMISE חד-פעמי")
@pytest.mark.parametrize("text", CASES)
def test_every_weekday_is_plan(text):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST, (d.intent, d.tags, d.promise_date)


@pytest.mark.parametrize("text", ["אשלם 100 כל שבוע", "אשלם 100 כל שבוע ביום ראשון"])
def test_control(text):
    assert _d(text).intent == Intent.PLAN_REQUEST
