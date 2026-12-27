"""מבקר 859 · WWWWWWWWWWWWWWWWWWWWWWW 🟠: סכום-תשלום אחרי «כל חודש / בתשלומים של» ⇒ נבלע בטיוטת הפריסה.

«אשלם 300 כל חודש» ⇒ «4 תשלומים חודשיים של 300 ₪» (תקין). אבל «אשלם כל חודש 300» / «אשלם כל חודש 200» / «אשלם
בתשלומים חודשיים של 300» / «אשלם בתשלומים של 200» ⇒ טיוטה גנרית «3 תשלומים חודשיים של 400 ₪» — הבעלים מאשר / מציע 400
ללקוח שביקש 200–300, והלקוח מקבל הצעה שאינו יכול לעמוד בה. וגם (לא נרשם): «אשלם חודשי 300» / «I'll pay every month
300» / «אשלם כל שבוע 100» ⇒ PROMISE בלי תאריך (לא פריסה כלל).
בקרות: «אשלם 300 כל חודש» ⇒ «של 300 ₪»; «אשלם 4 תשלומים של 300» ⇒ «של 300 ₪».
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = [("אשלם כל חודש 300", "300"), ("אשלם כל חודש 200", "200"),
         ("אשלם בתשלומים חודשיים של 300", "300"), ("אשלם בתשלומים של 200", "200")]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWWWWWWWWWWW: «כל חודש 300» ⇒ טיוטה של 400")
@pytest.mark.parametrize(("text", "amt"), CASES)
def test_plan_uses_stated_amount(text, amt):
    d = _d(text)
    assert d.intent == Intent.PLAN_REQUEST and f"של {amt} ₪" in d.owner_summary, d.owner_summary[:90]


@pytest.mark.parametrize("text", ["אשלם 300 כל חודש", "אשלם 4 תשלומים של 300"])
def test_control(text):
    assert "של 300 ₪" in _d(text).owner_summary
