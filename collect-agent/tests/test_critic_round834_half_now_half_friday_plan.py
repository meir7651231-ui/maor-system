"""מבקר 834 · XXXXXXXXXXXXXXXXXXXXXX 🟠: «חצי עכשיו וחצי ביום שישי» ⇒ PLAN_REQUEST עם טיוטה שסותרת את ההצעה.

«I'll pay half now and half Friday» / «I can pay half now and the rest Friday» ⇒ PLAN_REQUEST, טיוטה «3 תשלומים
חודשיים של 400 ₪, החל מ-13.11»; «half now, half next week» ⇒ 3×400 מ-19.11; «אשלם חצי עכשיו וחצי ביום שישי» / «חצי עכשיו
וחצי ביום שישי» ⇒ טיוטה «600 ₪ ב-15.11, 600 ₪ ב-15.12». הלקוח/ה הציע/ה 600 היום + 600 ב-13.11 — הטיוטה (שבעלים מאשר
בלחיצה) נותנת חודש נוסף ותשלום ראשון מאוחר. המקבילה «I'll pay half tomorrow and half on Friday» ⇒ PROMISE partial
+ rest_promised 13.11 (תקין). הבדיקה: לא טיוטה שסותרת — או הבטחה עם rest_promised, או טיוטה שהתשלום האחרון בה 13.11.
בקרה: «I'll pay half tomorrow and half on Friday» ⇒ rest_promised.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = ["I'll pay half now and half Friday", "I can pay half now and the rest Friday",
         "אשלם חצי עכשיו וחצי ביום שישי", "חצי עכשיו וחצי ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _honours_friday(d):
    if d.intent is Intent.PROMISE:
        return "rest_promised" in d.tags
    return "13.11" in d.owner_summary and "15.12" not in d.owner_summary and "400 ₪" not in d.owner_summary


@pytest.mark.xfail(strict=True, reason="XXXXXXXXXXXXXXXXXXXXXX: «half now and half Friday» ⇒ טיוטה סותרת")
@pytest.mark.parametrize("text", CASES)
def test_half_now_half_friday_kept(text):
    d = _d(text)
    assert _honours_friday(d), (d.intent, d.tags, d.owner_summary[:120])


def test_control_tomorrow_friday():
    assert "rest_promised" in _d("I'll pay half tomorrow and half on Friday").tags
