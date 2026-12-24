"""גבי מנוע (Grok 20.12): ממצאי מבקר 708–713 (פענוח תשלום/יתרה/מועד) + הפתוחים של QA #33c.

כלל נקי: ניסוחי-יתרה חדשים מנורמלים לצורה הקנונית שמפענח-היתרה (905) כבר מכיר — כל מסנני הכסף-הפרטי חלים.
- 708: «שילמתי יתרה היום 300» / «I paid the balance today 300» ⇒ balance_ambiguous, לא 1,200 מלא.
- 709: «I paid, only 300 outstanding» / «שילמתי, רק 300 נשארו» ⇒ חלקי, 300 הוא היתרה (לא הסכום ששולם).
- 710: «ה-300 האחרונים בשבוע הבא» ⇒ חלקי + rest_promised.
- 711: «שילמתי 600, את השאר אשלם בפברואר» ⇒ vague_date (ההבטחה לא נבלעת).
- 712: «אשלם במוצאי שבת» ⇒ מועד = שבת הקרובה.
- 713: «300 still owed/due/unpaid/pending», «I owe you 300 more», «300 עוד בחוב» ⇒ חלקי.
- #33c: שאלות תשלום בלי «האם» + «stop sending reminders before payday» / «stop calling me Ronnie» אינם הסרה.
"""
from __future__ import annotations

from datetime import date

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.parametrize("t", ["I paid, 300 still owed", "I paid, 300 still due", "I paid, 300 still unpaid",
                               "I paid, 300 still pending", "I paid, I owe you 300 more", "שילמתי, 300 עוד בחוב",
                               "I paid, only 300 outstanding", "שילמתי, רק 300 נשארו", "I paid all but 300",
                               "I paid everything except 300"])
def test_713_709_remainder_is_partial_300(t):
    d = _d(t)
    assert d.intent == Intent.PAID_CLAIM and "partial" in d.tags and d.paid_agorot is None, (t, d.tags)
    assert "נשארו 300" in _pre(d), t


@pytest.mark.parametrize("t", ["שילמתי יתרה היום 300", "I paid the balance today 300", "I paid balance yesterday 300"])
def test_708_balance_time_amount_is_ambiguous(t):
    d = _d(t)
    assert "balance_ambiguous" in d.tags and d.paid_agorot is None, (t, d.tags)


@pytest.mark.parametrize("t", ["שילמתי, ה-300 האחרונים בשבוע הבא", "I paid, the last 300 next week",
                               "I paid, will send the other 300 on Sunday"])
def test_710_rest_amount_with_date(t):
    d = _d(t)
    assert "partial" in d.tags and "rest_promised" in d.tags and d.promise_date is not None, (t, d.tags)


def test_711_vague_rest_promise_is_tagged():
    d = _d("שילמתי 600, את השאר אשלם בפברואר")
    assert d.paid_agorot == 60000 and "vague_date" in d.tags


@pytest.mark.parametrize("t", ["אשלם במוצאי שבת", "I'll pay this weekend", "אשלם בסופ\"ש"])
def test_712_shabbat_has_date(t):
    d = _d(t)
    assert d.intent == Intent.PROMISE and d.promise_date is not None and d.promise_date.weekday() == 5, t


def test_712_end_of_week_is_coming_shabbat():
    # עודכן (מבקר 788 · CCCCCCCCCCCCCCCCCCCCC): הנעילה «בלי מועד» הייתה זהירות של המנוע, לא פסיקה ⇒ השבת הקרובה
    assert str(_d("אשלם בסוף השבוע").promise_date) == "2026-11-14"


@pytest.mark.parametrize("t,amt", [("I paid the remaining 300", 30000), ("I paid today the remaining 300", 30000),
                                   ("שילמתי 600 ו-600 נשאר", 60000), ("I paid 900, 300 still owed", 90000),
                                   ("שילמתי 900, נשארו 500", 90000), ("שילמתי 600 ועוד 600, נשארו 300", 120000)])
def test_paid_object_stays_paid(t, amt):
    assert _d(t).paid_agorot == amt, t


@pytest.mark.parametrize("t", ["I paid, 300 left in my account", "שילמתי, 300 נשארו לי בחשבון"])
def test_personal_money_stays_full(t):
    d = _d(t)
    assert d.intent == Intent.PAID_CLAIM and "partial" not in d.tags, (t, d.tags)


@pytest.mark.parametrize("t", ["I paid, the rest is not coming tomorrow", "שילמתי, היתרה לא תגיע מחר"])
def test_negated_rest_gets_no_date(t):
    assert _d(t).promise_date is None, t


def test_shabbat_date_is_next_saturday():
    ctx = build_ctx({"total": 120000, "name": "דנה כהן"})
    d = respond("אשלם במוצאי שבת", ctx)
    assert d.promise_date >= ctx.today and (d.promise_date - ctx.today).days <= 7
    assert isinstance(d.promise_date, date)


@pytest.mark.parametrize("t", ["העברתי כבר?", "העברתי כבר את ה-850?", "רגע, שילמתי? לא זוכרת"])
def test_33c_bare_paid_question(t):
    d = _d(t)
    assert Intent.PAID_CLAIM not in d.all_intents and Intent.OPT_OUT not in d.all_intents, t


@pytest.mark.parametrize("t", ["stop sending reminders before payday, I get paid on the 10th",
                               "Please stop calling me Ronnie, my name is Ronit. How do I pay?"])
def test_33c_not_permanent_optout(t):
    d = _d(t)
    assert Intent.OPT_OUT not in d.all_intents and d.stop != Stop.PERMANENT, t


@pytest.mark.parametrize("t", ["stop calling me", "stop sending reminders"])
def test_33c_controls_still_optout(t):
    assert Intent.OPT_OUT in _d(t).all_intents, t
