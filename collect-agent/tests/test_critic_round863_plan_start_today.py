"""מבקר 863 · aaaaaaaaaaaaaaaaaaaaaaa 🟡: פריסה שמתחילה היום ⇒ 🗓 «לא מזוהה» או טיוטה מ-15.11.

«אשלם 300 כל חודש החל ממחר» ⇒ «החל מ-9.11»; «מה-20» ⇒ 20.11 (תקין, f17029a0). אבל מועד-התחלה = היום: «אשלם 300 כל
חודש החל מהיום» / «החל מעכשיו» / «החל מ-8.11» / «4 תשלומים של 300 החל מהיום» ⇒ 🗓 «מועד התחלה שלא ניתן לאשר אוטומטית
(מעבר ל-14 ימים או לא מזוהה)» — כרטיס לבעלים על בקשה פשוטה; ו-«300 כל חודש מהיום» / «starting today» ⇒ «החל מ-15.11».
היום (8.11) הוא בבירור בתוך 14 הימים.
בקרות: «אשלם 300 כל חודש החל ממחר» ⇒ 9.11; «אשלם 300 כל חודש מה-20» ⇒ 20.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם 300 כל חודש החל מהיום", "אשלם 300 כל חודש החל מ-8.11", "אשלם 300 כל חודש מהיום",
         "I'll pay 300 a month starting today"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="aaaaaaaaaaaaaaaaaaaaaaa: «כל חודש החל מהיום» ⇒ 🗓 / 15.11")
@pytest.mark.parametrize("text", CASES)
def test_plan_starts_today(text):
    d = _d(text)
    head = d.owner_summary.split("ההודעה")[0]
    assert "טיוטת הצעה" in head and "החל מ-8.11" in head, d.owner_summary[:100]


CONTROLS = [("אשלם 300 כל חודש החל ממחר", "9.11"), ("אשלם 300 כל חודש מה-20", "20.11")]


@pytest.mark.parametrize(("text", "start"), CONTROLS)
def test_control(text, start):
    assert f"החל מ-{start}" in _d(text).owner_summary
