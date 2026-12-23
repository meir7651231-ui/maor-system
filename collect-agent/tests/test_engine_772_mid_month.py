"""גבי מנוע 23.12 · מבקר 772: «אמצע החודש» ⇒ ה-15 — וריאציות, קצה (אחרי ה-13 ⇒ החודש הבא), «הבא», ובקרות."""
from datetime import date

import pytest

from app.conversation import Intent, _mid_month_772, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["אשלם עד אמצע החודש", "אעביר בסביבות אמצע החודש", "אשלם באמצע החודש הזה",
                                  "I'll pay mid month",
                                  "I'll pay by the middle of this month", "will pay mid-this-month"])
def test_mid_month_variants(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == date(2026, 11, 15), (text, d.promise_date)


def test_mid_month_edge_rolls_to_next():
    assert _mid_month_772(date(2026, 11, 8), False) == date(2026, 11, 15)
    assert _mid_month_772(date(2026, 11, 13), False) == date(2026, 11, 15)
    assert _mid_month_772(date(2026, 11, 14), False) == date(2026, 12, 15)
    assert _mid_month_772(date(2026, 12, 20), False) == date(2027, 1, 15)
    assert _mid_month_772(date(2026, 11, 8), True) == date(2026, 12, 15)


@pytest.mark.parametrize("text", ["אשלם באמצע החודש הבא", "I'll pay mid next month"])
def test_mid_next_month_not_this_month(text):
    d = _d(text)
    # 15.12 > תקרת 14 יום ⇒ promise_over_limit (מועד = התקרה, כמו «באמצע דצמבר»), לא ה-15 בחודש הזה
    assert d.intent is Intent.PROMISE and "promise_over_limit" in d.tags and d.promise_date != date(2026, 11, 15)


@pytest.mark.parametrize("text", ["אשלם באמצע השבוע", "שילמתי באמצע החודש"])
def test_controls_untouched(text):
    assert _d(text).promise_date != date(2026, 11, 15), text
