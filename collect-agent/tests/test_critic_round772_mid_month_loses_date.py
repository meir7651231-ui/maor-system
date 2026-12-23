"""מבקר 772 · MMMMMMMMMMMMMMMMMMMM 🟡: «אשלם באמצע החודש» / «I'll pay mid-month» ⇒ הבטחה בלי תאריך.

היום ראשון 8.11. «end of month» ו-«בסוף החודש» כבר מקבלים תאריך (759), וגם «אשלם באמצע דצמבר» / «I'll pay mid December»
⇒ 22.11 (תקרה); אבל אמצע **החודש הנוכחי** — «אשלם באמצע החודש», «I'll pay mid-month»,
«I'll pay in the middle of the month» ⇒ promise_date=None + «עד איזה תאריך בערך?»,
אף שאמצע נובמבר (~15.11) הוא מועד עתידי וברור.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

MID = ["אשלם באמצע החודש", "I'll pay mid-month", "I'll pay in the middle of the month"]
CONTROLS = ["אשלם באמצע דצמבר", "I'll pay mid December"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMMMMMM: «אשלם באמצע החודש» ⇒ בלי תאריך")
@pytest.mark.parametrize("text", MID)
def test_mid_month_has_date(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date is not None, (d.intent, d.promise_date)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_mid_named_month_dated(text):
    assert _d(text).promise_date is not None
