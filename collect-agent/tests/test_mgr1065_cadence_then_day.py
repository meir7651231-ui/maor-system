"""מנהל 1065 · וריאנט מבקר 869 / 870 (🟡): היום-בחודש אחרי הקצב, בלי «לחודש».

«אשלם 300 כל חודש ב-20» ⇒ הטיוטה התחילה 15.11 (ברירת המחדל) והיום שהלקוח/ה נקב/ה נזרק;
«כל חודש ב-20 לחודש» כבר נתן 20.11.
עכשיו אותו דין של 869 (`_month_anchor_start_869`): יום-העיגון = מועד התשלום הראשון (ההופעה הקרובה, עד חודש קדימה);
יום שלא קיים בחודש הקרוב ⇒ כרטיס 🗓. היום בהקשר הבדיקה: 8.11.2026.
"""
from datetime import date

import pytest

from app.conversation import Intent, _cadence_then_day_1065, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _head(text):
    return _d(text).owner_summary.split("ההודעה")[0]


DAY = [("אשלם 300 כל חודש ב-20", "20.11"), ("אשלם 300 כל חודש ב20", "20.11"), ("אשלם 300 כל חודש ב 20", "20.11"),
       ("אשלם 300 בכל חודש ב-20", "20.11"), ("אשלם 300 לחודש ב-20", "20.11"), ("אשלם 300 בחודש ב-20", "20.11"),
       ("אשלם 300 כל חודש ביום ה-20", "20.11"), ("אשלם 300 כל חודש בתאריך 20", "20.11"),
       ("אפשר לשלם 300 כל חודש ב-20?", "20.11"), ("אשלם 300 כל חודש ב-9", "9.11"),
       # מעבר ל-14 הימים של הדחייה המותרת — עדיין טיוטה (באישור בעל העסק), כמו 869
       ("אשלם 300 כל חודש ב-1", "1.12"), ("אשלם 300 כל חודש ב-8", "8.12")]


@pytest.mark.parametrize(("text", "start"), DAY)
def test_day_after_cadence_starts_the_draft(text, start):
    d = _d(text)
    head = d.owner_summary.split("ההודעה")[0]
    assert d.intent is Intent.PLAN_REQUEST and "טיוטת הצעה" in head and f"החל מ-{start}" in head, head[:160]
    assert d.plan and d.plan[0].due.strftime("%-d.%-m") == start and d.auto_send is False


def test_day_missing_in_coming_month_goes_to_owner():
    d = _d("אשלם 300 כל חודש ב-31")   # בנובמבר אין 31 ⇒ 31.12, רחוק מחודש
    head = d.owner_summary.split("ההודעה")[0]
    assert "plan_start_requested" in d.tags and "המועד שהתבקש: 31.12" in head and "טיוטת הצעה" not in head


# המספר אינו יום-בחודש ⇒ הכלל לא חל (ברירת המחדל / הקריאה הקודמת נשארת)
NOT_A_DAY = ["אשלם 300 כל חודש", "אשלם 300 כל חודש ב-20:00", "אשלם 300 כל חודש ב-20 ₪", "אשלם 300 כל חודש ב-10 בבוקר",
             "אשלם 300 כל חודש ב-20 ימים", "אשלם 300 כל חודש ב-32", "אשלם 300 כל חודש עד ה-20",
             "אשלם 300 לחודש ב-4 תשלומים", "אשלם 300 כל חודש ב-20 בדצמבר", "אשלם 300 כל חודש ל-20"]


@pytest.mark.parametrize("text", NOT_A_DAY)
def test_number_that_is_not_a_day_keeps_default(text):
    assert _cadence_then_day_1065(text, date(2026, 11, 8)) == (False, None)
    assert "החל מ-15.11" in _head(text)


COUNTS = [("אשלם 300 כל חודש ב-2 תשלומים", "600 ₪ ב-15.11"),
          ("אשלם 300 כל חודש ב-3 חודשים", "3 תשלומים חודשיים של 400 ₪, החל מ-15.11")]


@pytest.mark.parametrize(("text", "expect"), COUNTS)
def test_count_of_payments_untouched(text, expect):
    assert _cadence_then_day_1065(text, date(2026, 11, 8)) == (False, None)
    assert expect in _head(text)


EXISTING = [("אשלם 300 כל חודש ב-20 לחודש", "20.11"), ("אשלם 300 כל חודש ב-20.11", "20.11"),
            ("אשלם 300 כל חודש מה-20", "20.11"), ("אשלם 300 בכל 20 לחודש", "20.11"),
            ("I'll pay 300 every month on the 20th", "20.11")]


@pytest.mark.parametrize(("text", "start"), EXISTING)
def test_existing_readings_unchanged(text, start):
    assert f"החל מ-{start}" in _head(text)


def test_explicit_far_start_still_wins():
    d = _d("אשלם 300 כל חודש ב-20, החל מדצמבר")
    assert "plan_start_requested" in d.tags and "טיוטת הצעה" not in d.owner_summary.split("ההודעה")[0]


def test_year_rollover():
    assert _cadence_then_day_1065("אשלם 300 כל חודש ב-5", date(2026, 12, 20)) == (True, date(2027, 1, 5))
    assert _cadence_then_day_1065("אשלם 300 כל חודש ב-30", date(2027, 1, 30)) == (True, date(2027, 3, 30))
