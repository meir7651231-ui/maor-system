"""מנהל 502 («הבא» 2 של 501): «עד/לפני <חג>» נפתר מלוח החגים המובנה (policy.HOLIDAYS) ל**ערב החג**.

היה: «אשלם עד פסח» ⇒ מעורפל ⇒ «עד איזה תאריך בערך?» אחרי שהלקוח כבר נקב במועד. עכשיו: ערב החג (יום לפני היום
הראשון), «לפני החגים» = ערב ראש השנה. אותם גבולות כמו «אחרי» (מנהל 481): רק כשהחג מתחיל בתוך 60 יום וערב החג לא
עבר; מעבר ל-max_defer_days ⇒ «בדוק ואשר». שלילה לפני הביטוי באותו משפט / חג שלא בטבלה / רחוק ⇒ ללא שינוי (שאלה).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.conversation import Intent, State, holiday_after, holiday_before, normalize, respond
from evals.harness import build_ctx


def _ask(text: str, today: date, state: str = "awaiting_date", **spec):
    return respond(text, replace(build_ctx({"state": state, **spec}), today=today))


@pytest.mark.parametrize(("text", "today", "want", "label"), [
    ("אשלם עד פסח", date(2027, 3, 25), date(2027, 4, 21), "פסח"),            # פסח 22.4 ⇒ ערב 21.4
    ("לפני הפסח", date(2027, 4, 10), date(2027, 4, 21), "פסח"),
    ("עד ערב פסח", date(2027, 4, 12), date(2027, 4, 21), "פסח"),
    ("עד פסח", date(2027, 4, 21), date(2027, 4, 21), "פסח"),                 # ערב החג היום
    ("לפני החגים", date(2027, 8, 25), date(2027, 10, 1), "ראש השנה"),      # תשרי ⇒ ערב ראש השנה
    ("עד סוכות", date(2027, 10, 1), date(2027, 10, 15), "סוכות"),
    ("לפני שבועות", date(2027, 5, 20), date(2027, 6, 10), "שבועות"),
    ("I'll pay by Passover", date(2027, 4, 1), date(2027, 4, 21), "פסח"),
    ("before the holidays", date(2027, 8, 25), date(2027, 10, 1), "ראש השנה"),
])
def test_resolves_to_eve(text, today, want, label):
    assert holiday_before(normalize(text), today) == (want, label)


@pytest.mark.parametrize(("text", "today"), [
    ("עד פסח", date(2026, 12, 1)),               # מעבר ל-60 יום ⇒ מעורפל
    ("עד פסח", date(2027, 4, 23)),               # באמצע החג ⇒ פסח הבא רחוק ⇒ מעורפל
    ("עד חנוכה", date(2026, 12, 1)),             # לא בטבלה
    ("לא יכולה לשלם עד פסח", date(2027, 4, 12)),  # שלילה = רק אחריו ⇒ לא «ערב החג»
    ("not before Passover", date(2027, 4, 12)),
    ("אשלם אחרי פסח", date(2027, 4, 12)),        # «אחרי» — המסלול של 481
    ("לקראת פסח", date(2027, 4, 12)),
    ("עד פסח", date(2029, 8, 1)),                # הטבלה נגמרת ⇒ אין המצאה
])
def test_not_resolved(text, today):
    assert holiday_before(normalize(text), today) is None


def test_within_limit_records_promise_and_names_eve():
    r = _ask("אשלם לפני פסח", date(2027, 4, 12), state="idle")
    assert r.intent == Intent.PROMISE and r.next_state == State.PROMISED
    assert r.promise_date == date(2027, 4, 21) and r.pause_until == date(2027, 4, 22)
    assert "עד ערב פסח (" in r.reply and "ולא נשלח תזכורות עד אז" in r.reply
    assert "עד איזה תאריך" not in r.reply


def test_over_limit_goes_to_owner():
    r = _ask("עד פסח", date(2027, 3, 25))
    assert r.next_state == State.PROMISED and "promise_over_limit" in r.tags
    assert r.requested_date == date(2027, 4, 21)
    assert r.promise_date == date(2027, 4, 8) and r.pause_until == date(2027, 4, 9)   # התקרה לא נעקפת
    assert "עד ערב פסח (" in r.reply and "בעל העסק יאשר" in r.reply


def test_negated_stays_out_of_promise_to_eve():
    r = _ask("לא יכולה לשלם עד פסח", date(2027, 4, 12))
    assert r.promise_date != date(2027, 4, 21)


def test_far_holiday_still_asks():
    r = _ask("עד פסח", date(2026, 12, 1))
    assert r.next_state == State.AWAITING_DATE and r.promise_date is None and "עד איזה תאריך" in r.reply


def test_after_route_unchanged():
    assert holiday_after(normalize("אשלם עד אחרי פסח"), date(2027, 4, 12)) == (date(2027, 5, 5), "פסח")
    r = _ask("אשלם עד אחרי פסח", date(2027, 4, 12))
    assert r.requested_date == date(2027, 5, 5) and "אחרי פסח (עד" in r.reply and "ערב" not in r.reply


def test_explicit_date_wins():
    r = _ask("אשלם עד פסח, ב-15 באפריל", date(2027, 4, 10))
    assert r.promise_date == date(2027, 4, 15) and "ערב" not in r.reply
