"""מנהל 1037 (מבקר 849 🟠): שעה ביום נקראה כיום-בחודש.

«אשלם בשמונה בערב» / «אשלם ב-8 בערב» ⇒ היה «עד 8.12 (30 ימים)» + promise_over_limit; «אשלם עד 12 בלילה» ⇒ 12.11;
«אשלם עד חצות» / «by 6pm» ⇒ הבטחה בלי מועד. עכשיו: ביטוי שעה אחד ⇒ הבטחה להיום + תג clock_time_today + הערה
בכרטיס; מועד אחר בהודעה («מחר ב-8 בערב») נשאר המועד; «ב-8 לחודש» / «ב-8» / «?» / סירוב — בלי שינוי.
"""
import pytest

from app.conversation import CLOCK_TIME_TAG_1037, Intent, respond
from evals.harness import build_ctx

TODAY = "2026-11-08"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אשלם בשמונה בערב", "אשלם בשש בערב", "אשלם ב-8 בערב", "אשלם ב 8 בערב", "אשלם עד 12 בלילה", "אשלם ב-12 בצהריים",
    "אשלם בעשר בבוקר", "אשלם עד 10 בלילה", "אשלם עד חצות", "אשלם עד הצהריים", "אשלם עד 18:00", "אשלם בשעה 20:30",
    "אני אשלם בשמונה בערב", "אשלם באחת עשרה בלילה", "אשלם ב-4 אחר הצהריים",
    "I'll pay by midnight", "I'll pay by 6pm", "I'll pay at 10pm", "I will pay by noon", "I'll pay at 6:30 pm",
])
def test_clock_time_is_today(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE
    assert str(d.promise_date) == TODAY, (d.promise_date, d.tags)
    assert CLOCK_TIME_TAG_1037 in d.tags and "promise_over_limit" not in d.tags
    assert text in d.owner_summary and "נקרא כשעה ביום" in d.owner_summary


def test_partial_amount_kept():
    d = _d("אשלם 500 ב-8 בערב")
    assert str(d.promise_date) == TODAY and "partial_promise" in d.tags and CLOCK_TIME_TAG_1037 in d.tags
    assert "500 ₪" in d.owner_summary and "700 ₪" in d.owner_summary


@pytest.mark.parametrize("text,date", [
    ("אשלם מחר ב-8 בערב", "2026-11-09"), ("אשלם ביום שישי בעשר בבוקר", "2026-11-13"),
    ("אשלם ב-20 לחודש ב-8 בערב", "2026-11-20"), ("אשלם מחר בבוקר", "2026-11-09"),
    ("אשלם מחר עד הצהריים", "2026-11-09"), ("אשלם הערב", TODAY), ("I'll pay at 8 tonight", TODAY),
    ("I'll pay tomorrow at 6pm", "2026-11-09"),
])
def test_other_date_wins_and_untouched(text, date):
    d = _d(text)
    assert str(d.promise_date) == date and CLOCK_TIME_TAG_1037 not in d.tags


@pytest.mark.parametrize("text", ["אשלם ב-8", "אשלם ב-8 לחודש בערב", "אשלם ב-8.12", "אשלם ב-8 בערב?"])
def test_day_of_month_unchanged(text):
    d = _d(text)
    assert "promise_over_limit" in d.tags and CLOCK_TIME_TAG_1037 not in d.tags


@pytest.mark.parametrize("text", ["לא אשלם ב-8 בערב", "שילמתי ב-8 בערב", "התקשרו אליי ב-8 בערב"])
def test_non_promise_unchanged(text):
    d = _d(text)
    assert d.intent is not Intent.PROMISE and CLOCK_TIME_TAG_1037 not in d.tags


@pytest.mark.xfail(strict=True, reason="שארית 1037 (א): שני ביטויי שעה ⇒ לא נוגעים")
def test_two_clock_phrases_open():
    assert str(_d("אשלם ב-8 בערב או ב-9 בבוקר").promise_date) == TODAY
