"""מבקר 783 · XXXXXXXXXXXXXXXXXXXX 🟠: שארית 781 — יחידות-מידה עדיין מוכפלות לשקלים («2 תשלומים של 10 ק"ג» ⇒ 20 ₪).

4cc3f524 סגר שיעורים/מפגשים/שעות/דקות (וגם קורסים/יחידות ⇒ בלי סכום), אבל הגישה היא רשימת-חסימה: יחידות שלא ברשימה
עדיין מוכפלות — «שילמתי 2 תשלומים של 10 ק"ג» ⇒ 20 ₪, «…של 20 ליטר» ⇒ 40 ₪, «…של 15 מטר» ⇒ 30 ₪, «…של 100 גרם»
⇒ 200 ₪. כפל צריך לקרות רק כש-X הוא סכום (בלי יחידה, או עם ₪/ש"ח/שקל) — לא כשאחריו מילה שאינה מטבע.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

UNITS = [('שילמתי 2 תשלומים של 10 ק"ג', 2000), ("שילמתי 2 תשלומים של 20 ליטר", 4000),
         ("שילמתי 2 תשלומים של 15 מטר", 3000), ("שילמתי 2 תשלומים של 100 גרם", 20000)]
CONTROLS = [("שילמתי 2 תשלומים של 400", 80000), ('שילמתי 2 תשלומים של 400 ש"ח', 80000),
            ("שילמתי 2 תשלומים של 50", 10000)]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXXXXXX: «2 תשלומים של 10 ק\"ג» ⇒ 20 ₪")
@pytest.mark.parametrize(("text", "bogus"), UNITS)
def test_measure_unit_not_multiplied(text, bogus):
    d = _d(text)
    assert d.paid_agorot != bogus, (d.paid_agorot, d.owner_summary)


@pytest.mark.parametrize(("text", "agorot"), CONTROLS)
def test_control_money_multiplied(text, agorot):
    assert _d(text).paid_agorot == agorot


def test_control_lessons_closed_by_781():
    assert _d("שילמתי 2 תשלומים של 10 שיעורים").paid_agorot != 2000
