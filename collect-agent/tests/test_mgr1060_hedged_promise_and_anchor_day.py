"""מנהל 1060 · מבקר 868 (הבטחה מסויגת ⇒ לא «התחייב/ה») + מבקר 869 (יום-עיגון של קצב חודשי = מועד התשלום הראשון).

868: «אולי אשלם מחר» / «אשלם מחר אם אקבל משכורת» נרשמו «התחייב/ה לשלם עד 9.11» + השהיה + «רשמנו שהתשלום צפוי…».
עכשיו: UNKNOWN, תג hedged_promise, כרטיס ⏳ עם המועד שנאמר, בלי מענה ובלי השהיה.
869: «אשלם 300 בכל 20 לחודש» ⇒ הטיוטה התחילה 15.11 (ברירת מחדל). עכשיו 20.11; מועד מעבר לדחייה המותרת ⇒ כרטיס 🗓.
היום בהקשר הבדיקה: 8.11.2026.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


HEDGED = [
    ("אולי אשלם מחר", "9.11"), ("אולי אשלם 300 מחר", "9.11"), ("אני אולי אשלם מחר", "9.11"),
    ("ייתכן שאשלם מחר", "9.11"), ("יכול להיות שאעביר מחר", "9.11"), ("אשלם מחר אולי", "9.11"),
    ("אשלם מחר אם אקבל משכורת", "9.11"), ("אשלם מחר, אם יהיה לי", "9.11"), ("אשלם מחר אם אוכל", "9.11"),
    ("אם אקבל משכורת אשלם מחר", "9.11"), ("אשלם מחר רק אם תיכנס המשכורת", "9.11"),
    ("maybe I'll pay tomorrow", "9.11"), ("perhaps I will pay tomorrow", "9.11"),
    ("I'll pay tomorrow if I get paid", "9.11"), ("I'll pay tomorrow if my salary comes in", "9.11"),
    ("אולי אשלם", None),
]


@pytest.mark.parametrize(("text", "when"), HEDGED)
def test_hedged_is_not_a_promise(text, when):
    d = _d(text)
    head = d.owner_summary.split("ההודעה")[0]
    assert d.intent is Intent.UNKNOWN and "hedged_promise" in d.tags
    assert "התחייב" not in head and head.startswith("⏳") and "אולי ישלם/תשלם" in head
    assert d.promise_date is None and d.pause_until is None and d.stop is Stop.NONE
    assert d.reply is None and d.auto_send is False and d.promised_agorot is None
    assert "partial_promise" not in d.tags
    if when:
        assert f"עד {when}" in head


FIRM = ["אשלם מחר", "אשלם מחר בעזרת השם", "אשלם 300 מחר", "I'll pay tomorrow",
        "אשלם מחר, ואם יהיה לי אז גם היום", "אשלם מחר גם אם לא אקבל משכורת", "אשלם מחר אפילו אם אקבל רק חצי משכורת"]


@pytest.mark.parametrize("text", FIRM)
def test_firm_promise_untouched(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "hedged_promise" not in d.tags and d.promise_date is not None


@pytest.mark.parametrize(("text", "tag"), [("אשלם מחר אם תשלחו חשבונית", "conditional_promise"),
                                           ("אם תורידו ל-1000 אשלם מחר", "conditional_discount")])
def test_business_condition_keeps_its_own_card(text, tag):
    d = _d(text)
    assert tag in d.tags and "hedged_promise" not in d.tags


def test_question_untouched():
    assert "hedged_promise" not in _d("אולי אשלם מחר?").tags


ANCHORED = [("אשלם 300 בכל 20 לחודש", "20.11"), ("אשלם 300 בכל 10 לחודש", "10.11"), ("אשלם 300 כל אמצע חודש", "15.11"),
            ("אשלם בכל 20 לחודש 300", "20.11"), ("I'll pay 300 on the 10th of every month", "10.11"),
            ("I'll pay 300 on the 20th of each month", "20.11"),
            # מעבר ל-14 הימים של הדחייה המותרת — עדיין טיוטה (באישור בעל העסק), עם המועד שנאמר ולא 15.11
            ("אשלם 300 כל ראש חודש", "1.12"), ("אשלם 300 כל 1 לחודש", "1.12"), ("אשלם 300 בסוף כל חודש", "30.11"),
            ("אשלם 300 בכל 8 לחודש", "8.12"), ("I will pay 300 at the end of every month", "30.11"),
            ("I'll pay 300 at the start of every month", "1.12")]


@pytest.mark.parametrize(("text", "start"), ANCHORED)
def test_anchor_day_starts_the_draft(text, start):
    d = _d(text)
    head = d.owner_summary.split("ההודעה")[0]
    assert d.intent is Intent.PLAN_REQUEST and "טיוטת הצעה" in head and f"החל מ-{start}" in head, head[:160]
    assert d.plan and d.plan[0].due.strftime("%-d.%-m") == start and d.auto_send is False


def test_day_missing_in_coming_month_goes_to_owner():
    d = _d("אשלם 300 בכל 31 לחודש")   # בנובמבר אין 31 ⇒ 31.12, רחוק מחודש
    head = d.owner_summary.split("ההודעה")[0]
    assert "plan_start_requested" in d.tags and "המועד שהתבקש: 31.12" in head and "טיוטת הצעה" not in head


def test_split_with_condition_on_rest_stays_with_1012():
    d = _d("אשלם 300 מחר והשאר ביום שישי אם אקבל משכורת")
    assert d.intent is Intent.PROMISE and "hedged_promise" not in d.tags


@pytest.mark.parametrize("text", ["אשלם 300 כל חודש ב-20 לחודש", "אשלם 300 כל חודש מה-20"])
def test_existing_from_day_still_works(text):
    assert "החל מ-20.11" in _d(text).owner_summary


def test_plain_monthly_keeps_default_start():
    assert "החל מ-15.11" in _d("אשלם 300 כל חודש").owner_summary
