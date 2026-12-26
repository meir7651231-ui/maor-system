"""מבקר 836 · ZZZZZZZZZZZZZZZZZZZZZZ 🟡: שארית 34b47e5e (מנהל 1020) — «חצי עכשיו והשאר מאוחר» ⇒ «עכשיו» אבד.

1020 תיקן «חצי עכשיו וחצי ביום שישי» ⇒ הבטחה 600 היום + 600 ב-13.11 (תקין). אבל כשהחצי השני מאוחר או לא ידוע: «אשלם
חצי עכשיו וחצי בחודש הבא» / «אשלם חצי עכשיו וחצי אחרי המשכורת» / «אשלם חצי עכשיו והשאר בעוד חודשיים» ⇒ PLAN_REQUEST
עם טיוטה «600 ₪ ב-15.11, 600 ₪ ב-15.12» — ה-«עכשיו» אבד (תשלום ראשון בעוד שבוע), ו«בעוד חודשיים» נהיה 15.12. הבדיקה:
התשלום הראשון היום (8.11) — בהבטחה או בטיוטה.
בקרה: «אשלם חצי עכשיו וחצי ביום שישי» ⇒ promise_date 8.11 + rest_promised.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם חצי עכשיו וחצי בחודש הבא", "אשלם חצי עכשיו וחצי אחרי המשכורת", "אשלם חצי עכשיו והשאר בעוד חודשיים",
         "I'll pay half now and the rest next month"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="ZZZZZZZZZZZZZZZZZZZZZZ: «חצי עכשיו וחצי בחודש הבא» ⇒ תשלום ראשון 15.11")
@pytest.mark.parametrize("text", CASES)
def test_half_now_first_payment_today(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-08" or "8.11" in d.owner_summary, (d.intent, d.owner_summary[:120])


def test_control_friday():
    d = _d("אשלם חצי עכשיו וחצי ביום שישי")
    assert str(d.promise_date) == "2026-11-08" and "rest_promised" in d.tags
