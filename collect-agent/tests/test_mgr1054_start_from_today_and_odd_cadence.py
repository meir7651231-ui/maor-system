"""מנהל 1054 · QA51 T1 + T2 (🟠) + מבקר 864 (🟠).

T1: «אשלם החל מהיום 200» ⇒ היה הבטחה על כל החוב (הסכום אחרי מועד-ההתחלה נבלע); עכשיו partial 200 ₪ להיום.
T2: «I'll start paying from today» / «אתחיל לשלם מהיום» ⇒ היו UNKNOWN; עכשיו הבטחה למועד + הערת «אתחיל לשלם» בכרטיס.
864: «אשלם 50 כל יום» / «כל 10 ימים» / «כל 3 שבועות» / «ליום» ⇒ היו הבטחה חלקית חד-פעמית בלי תאריך; עכשיו בקשת פריסה
     עם כרטיס 🗓 «בקצב שאינו חודשי (<הקצב שנכתב>)», בלי טיוטה חודשית מנוחשת.
"""
from datetime import date

import pytest

from app.conversation import START_PAYING_NOTE_1054, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _head(d):
    return d.owner_summary.split("ההודעה")[0]


# ---------- T1 ----------
@pytest.mark.parametrize(("text", "day"), [
    ("אשלם החל מהיום 200", "8.11"), ("אשלם מהיום 200", "8.11"), ("אשלם מעכשיו 200 שח", "8.11"),
    ("אשלם החל מעכשיו 200", "8.11"), ("אשלם החל ממחר 200", "9.11"), ("אעביר לכם החל מהיום 200", "8.11"),
])
def test_t1_amount_after_start_marker_is_partial(text, day):
    d = _d(text)
    assert d.intent == Intent.PROMISE and "partial_promise" in d.tags, (d.intent, d.tags)
    assert d.promised_agorot == 20000
    assert "200 ₪" in _head(d) and day in _head(d)


@pytest.mark.parametrize("text", ["אשלם מהיום 15", "אשלם החל מהיום", "אשלם החל ממחר"])
def test_t1_no_amount_or_ambiguous_small_number_stays_full(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE and "partial_promise" not in d.tags


def test_t1_monthly_after_start_marker_is_still_plan():
    assert _d("אשלם החל מהיום 200 כל חודש").intent == Intent.PLAN_REQUEST


# ---------- T2 ----------
@pytest.mark.parametrize(("text", "due"), [
    ("I'll start paying from today", date(2026, 11, 8)), ("I will begin paying from tomorrow", date(2026, 11, 9)),
    ("I'll start paying it off from today", date(2026, 11, 8)), ("We will start to pay from today", date(2026, 11, 8)),
    ("אתחיל לשלם מהיום", date(2026, 11, 8)), ("אתחיל לשלם מחר", date(2026, 11, 9)),
    ("אני אתחיל לשלם ממחר", date(2026, 11, 9)), ("נתחיל לשלם לכם מהיום", date(2026, 11, 8)),
])
def test_t2_start_paying_is_promise_with_note(text, due):
    d = _d(text)
    assert d.intent == Intent.PROMISE, (d.intent, d.tags)
    assert d.promise_date == due
    assert START_PAYING_NOTE_1054 in d.owner_summary
    assert f'"{text}"' in d.owner_summary          # הציטוט בכרטיס הוא ההודעה המקורית, לא הצורה הקנונית


@pytest.mark.parametrize("text", [
    "I'll start paying from today?", "I won't start paying from today", "I'll start paying", "אתחיל לשלם",
    "אתחיל לשלם מהיום?", "לא אתחיל לשלם מהיום", "אם אתחיל לשלם מהיום תורידו ריבית",
    "she will start paying from today",
])
def test_t2_guards_not_a_promise_from_wrapper(text):
    d = _d(text)
    assert START_PAYING_NOTE_1054 not in (d.owner_summary or "")
    assert not (d.intent == Intent.PROMISE and d.promise_date == date(2026, 11, 8) and "אתחיל" in text and "לא" in text)


def test_t2_already_recognised_forms_unchanged():
    d = _d("I'll start paying today")
    assert d.intent == Intent.PROMISE and START_PAYING_NOTE_1054 not in d.owner_summary


# ---------- 864 ----------
@pytest.mark.parametrize(("text", "pace"), [
    ("אשלם 50 כל יום", "כל יום"), ("אשלם 400 כל 10 ימים", "כל 10 ימים"), ("אשלם 100 כל יומיים", "כל יומיים"),
    ("אשלם 300 כל 3 שבועות", "כל 3 שבועות"), ("אשלם 50 ליום", "ליום"), ("אשלם 300 כל 3 חודשים", "כל 3 חודשים"),
    ("אעביר 100 כל שלושה ימים", "כל שלושה ימים"), ("אשלם 300 כל 20 יום", "כל 20 יום"),
    ("אשלם 50 בכל יום", "בכל יום"), ("I'll pay 50 every day", "every day"), ("I'll pay 50 a day", "a day"),
    ("I'll pay 400 every 10 days", "every 10 days"), ("I can pay 300 every 3 weeks", "every 3 weeks"),
])
def test_864_odd_cadence_is_plan_card_without_guessed_draft(text, pace):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST, (d.intent, d.tags)
    assert "partial_promise" not in d.tags
    assert f"בקצב שאינו חודשי ({pace})" in d.owner_summary
    assert "טיוטת הצעה" not in d.owner_summary and "לא נשלחה הצעה" in d.owner_summary
    assert "תשלומים בקצב" not in d.owner_summary   # «כל 3 חודשים»: ה-3 אינו מספר התשלומים
    assert "pay.example" not in (d.reply or "") and "₪" not in (d.reply or "")


@pytest.mark.parametrize(("text", "intent"), [
    ("אשלם 300 כל יום שישי", Intent.PLAN_REQUEST), ("אשלם 300 ביום ראשון", Intent.PROMISE),   # 1057: שבועי ⇒ פריסה
    ("אשלם 300 ליום ראשון", Intent.PROMISE), ("I'll pay 300 on the day I get paid", None),
])
def test_864_day_names_are_not_daily_cadence(text, intent):
    d = _d(text)
    assert "בקצב שאינו חודשי" not in (d.owner_summary or "")
    if intent is not None:
        assert d.intent == intent


@pytest.mark.parametrize(("text", "has"), [
    ("אשלם 600 כל חודשיים", "בקצב שאינו חודשי (כל חודשיים)"), ("אשלם 100 כל שבוע", "שבועי / דו-שבועי"),
    ("אשלם 300 כל חודש", "4 תשלומים חודשיים של 300 ₪"),
])
def test_864_existing_cadences_unchanged(text, has):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST and has in d.owner_summary
