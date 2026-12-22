"""גבי בדיקות 22.12 · מדיניות (הכרעת ראש-הצוות): «11/12» באנגלית בישראל נקרא DD/MM ⇒ 11.12.

כששתי הקריאות (ישראלית DD/MM ואמריקאית MM/DD) נותנות תאריך עתידי — הקריאה הישראלית גוברת, גם באנגלית.
הקריאה האמריקאית (מבקר 744) חלה רק כשהקריאה הישראלית בלתי-אפשרית (יום>12) או כבר עברה.
11.12 רחוק מהתקרה ⇒ `promise_over_limit` — אישור בעלים, ולכן לא נשלח ללקוח תאריך בלי בקרה.
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["I'll pay on 11/12", "I will pay 11/12"])
def test_both_readings_future_israeli_wins(text):
    d = _d(text)
    assert d.promise_date is not None and "11.12" in (d.reply or ""), (d.promise_date, d.reply)
    assert "promise_over_limit" in d.tags


@pytest.mark.parametrize("text,want", [("I'll pay on 11/13", date(2026, 11, 13)),   # יום 13 ⇒ רק אמריקאי
                                       ("I'll pay on 11/10", date(2026, 11, 10))])  # 11.10 עבר ⇒ אמריקאי
def test_us_reading_only_when_israeli_impossible_or_past(text, want):
    assert _d(text).promise_date == want
