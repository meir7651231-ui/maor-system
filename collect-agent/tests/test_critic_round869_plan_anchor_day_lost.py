"""מבקר 869 · ggggggggggggggggggggggg 🟠: פריסה עם יום-עיגון («בכל 20 לחודש», «כל ראש חודש») ⇒ הטיוטה מתחילה 15.11.

תיקון 866 (d2a4d462) הפך «אשלם 300 כל ראש חודש» לבקשת פריסה — אבל יום-העיגון שהלקוח נקב נזרק: «בכל 20 לחודש» / «כל 1
לחודש» / «כל ראש חודש» / «בסוף כל חודש» ⇒ «טיוטת הצעה: 4 תשלומים חודשיים של 300 ₪, החל מ-15.11» (ברירת-המחדל). הבעלים
שולח הצעה בתאריכים שהלקוח לא ביקש; «כל חודש ב-20 לחודש» / «on the 20th of every month» ⇒ «החל מ-20.11» (תקין).
בקרות: «אשלם 300 כל חודש ב-20 לחודש» ⇒ 20.11; «אשלם 300 כל חודש מה-20» ⇒ 20.11.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

# נסגר במנהל 1060 (`_month_anchor_start_869`): יום-העיגון הוא מועד התשלום הראשון — ה-xfail הוסרו.
CASES = [("אשלם 300 בכל 20 לחודש", "20.11"), ("אשלם 300 כל 1 לחודש", "1.12"),
         ("אשלם 300 כל ראש חודש", "1.12"), ("אשלם 300 בסוף כל חודש", "30.11")]


def _head(text):
    d = respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))
    return d.owner_summary.split("ההודעה")[0]


@pytest.mark.parametrize(("text", "start"), CASES)
def test_anchor_day_kept(text, start):
    head = _head(text)
    assert "טיוטת הצעה" in head and f"החל מ-{start}" in head, head[:140]


@pytest.mark.parametrize("text", ["אשלם 300 כל חודש ב-20 לחודש", "אשלם 300 כל חודש מה-20"])
def test_control(text):
    head = _head(text)
    assert "טיוטת הצעה" in head and "החל מ-20.11" in head
