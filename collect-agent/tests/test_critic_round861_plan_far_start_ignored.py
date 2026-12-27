"""מבקר 861 · YYYYYYYYYYYYYYYYYYYYYYY 🟠: מועד-התחלה רחוק בלי «החל» («מהחודש הבא», «מדצמבר») ⇒ טיוטה מ-15.11.

«אשלם 300 כל חודש החל מהחודש הבא» / «החל מ-1.12» / «starting next month» ⇒ 🗓 «מועד התחלה שלא ניתן לאשר אוטומטית»
(תקין — מעל 14 יום). אבל «אשלם כל חודש 300 מהחודש הבא» / «אשלם 300 כל חודש מדצמבר» / «אשלם 4 תשלומים של 300 מהחודש
הבא» ⇒ «טיוטת הצעה: 4 תשלומים חודשיים של 300 ₪, החל מ-15.11» — התשלום הראשון מוקדם בחודש ממה שהלקוח ביקש, והבעלים מאשר
טיוטה שהלקוח אמר במפורש שאינו יכול לעמוד בה.
בקרות: «אשלם 300 כל חודש החל מהחודש הבא» ⇒ 🗓; «אשלם 300 כל חודש החל ממחר» ⇒ «החל מ-9.11».
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם כל חודש 300 מהחודש הבא", "אשלם 300 כל חודש מדצמבר", "אשלם 4 תשלומים של 300 מהחודש הבא",
         "אשלם 300 לחודש מהחודש הבא"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYYYYYYYYY: «כל חודש 300 מהחודש הבא» ⇒ החל מ-15.11")
@pytest.mark.parametrize("text", CASES)
def test_far_start_not_default(text):
    d = _d(text)
    assert "החל מ-15.11" not in d.owner_summary, d.owner_summary[:100]


def test_control_with_hachel():
    assert "🗓" in _d("אשלם 300 כל חודש החל מהחודש הבא").owner_summary


def test_control_tomorrow():
    assert "החל מ-9.11" in _d("אשלם 300 כל חודש החל ממחר").owner_summary
