"""מבקר 862 · ZZZZZZZZZZZZZZZZZZZZZZZ 🟠: מועד-התחלה קרוב בלי «החל» («מה-20», «מ-18.11») ⇒ טיוטה מ-15.11.

«אשלם 300 כל חודש החל מה-20» ⇒ «החל מ-20.11»; «החל מ-18.11» ⇒ 18.11; «ב-20 לחודש» ⇒ 20.11 (תקין). אבל בלי «החל»: «אשלם
300 כל חודש מה-20» / «מ-18.11» / «מיום רביעי» / «I'll pay 300 a month from the 20th» ⇒ «החל מ-15.11» — ברירת-המחדל,
והמועד שהלקוח נקב (בתוך 14 הימים) נזרק; התשלום הראשון נקבע לפני המשכורת שהלקוח תיאם אליה. וגם (לא נרשם): «300 כל חודש
החל מהיום» ⇒ 🗓 «לא מזוהה».
בקרות: «אשלם 300 כל חודש החל מה-20» ⇒ 20.11; «אשלם 300 כל חודש ב-20 לחודש» ⇒ 20.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = [("אשלם 300 כל חודש מה-20", "20.11"), ("אשלם 300 כל חודש מ-18.11", "18.11"),
         ("אשלם 300 כל חודש מיום רביעי", "11.11"), ("I'll pay 300 a month from the 20th", "20.11")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZZZZZZZZ: «כל חודש מה-20» ⇒ החל מ-15.11")
@pytest.mark.parametrize(("text", "start"), CASES)
def test_near_start_used(text, start):
    d = _d(text)
    assert f"החל מ-{start}" in d.owner_summary, d.owner_summary[:100]


@pytest.mark.parametrize("text", ["אשלם 300 כל חודש החל מה-20", "אשלם 300 כל חודש ב-20 לחודש"])
def test_control(text):
    assert "החל מ-20.11" in _d(text).owner_summary
