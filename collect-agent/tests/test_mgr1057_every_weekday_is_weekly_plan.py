"""מנהל 1057 · מבקר 865 (🟠): «כל יום ראשון» = קצב שבועי חוזר, לא הבטחה חד-פעמית.

היה: «אשלם 100 כל יום ראשון» ⇒ PROMISE «התחייב/ה לשלם 100 ₪ עד 15.11» — אחרי התשלום הראשון התזכורות חוזרות כאילו
הלקוח/ה לא עמד/ה בהבטחה. עכשיו: בקשת פריסה + הערת הקצב השבועי (796) בכרטיס, כמו «אשלם 100 כל שבוע ביום ראשון».
הסכום חובה; «ביום ראשון» / «כל יום ראשון הבא» / «on Monday» נשארים הבטחה למועד אחד.
"""
import pytest

from app.conversation import WEEKLY_PACE_NOTE_796, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אשלם 100 כל יום ראשון", "אשלם 200 כל יום חמישי", "אשלם 100 בכל יום שישי", "אשלם כל יום שני 100",
    "אעביר 150 ₪ כל יום רביעי", "נשלם 100 שח כל יום שלישי", "אפשר לשלם 100 כל יום חמישי?",
    "I'll pay 100 every Monday", "I will pay 50 each Friday", "I'll pay every Friday 50", "we can pay 100 on Mondays",
])
def test_every_weekday_is_plan_with_weekly_note(text):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST, (d.intent, d.tags, d.promise_date)
    assert d.promise_date is None and "partial_promise" not in d.tags
    assert WEEKLY_PACE_NOTE_796 in d.owner_summary
    assert f'"{text}"' in d.owner_summary


@pytest.mark.parametrize("text", [
    "אשלם 100 ביום ראשון", "אשלם 100 כל יום ראשון הבא", "I'll pay 100 on Monday", "אשלם ביום חמישי 200",
])
def test_single_weekday_stays_one_time_promise(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE, (d.intent, d.tags)
    assert d.promise_date is not None


@pytest.mark.parametrize("text", ["אשלם כל יום ראשון", "אשלם כל יום שני 10:30"])
def test_no_amount_is_not_caught_by_this_rule(text):
    # שארית 1057 (BACKLOG): בלי סכום הכלל לא חל — נשאר ההתנהגות הקודמת (הבטחה ליום הקרוב).
    assert _d(text).intent == Intent.PROMISE


@pytest.mark.parametrize("text", ["לא אשלם 100 כל יום ראשון", "היא תשלם 100 כל יום ראשון"])
def test_negation_and_third_person_are_not_plan(text):
    assert _d(text).intent != Intent.PLAN_REQUEST


def test_odd_cadence_and_weekly_unchanged():
    d = _d("אשלם 50 כל יום")
    assert d.intent == Intent.PLAN_REQUEST and "בקצב שאינו חודשי (כל יום)" in d.owner_summary
    assert WEEKLY_PACE_NOTE_796 in _d("אשלם 100 כל שבוע").owner_summary
