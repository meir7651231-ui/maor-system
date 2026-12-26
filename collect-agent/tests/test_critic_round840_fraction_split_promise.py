"""מבקר 840 · DDDDDDDDDDDDDDDDDDDDDDD 🟠: שארית 1024 — פיצול בשבר מפורש בשני החלקים ⇒ PROMISE רגיל.

«אשלם רבע מחר והשאר ביום שישי» ⇒ partial 300 + rest_promised 13.11 (תקין), וגם «אשלם חצי מחר וחצי ביום שישי» ו-«אשלם 300
מחר ו-900 ביום שישי». אבל כשגם החלק השני הוא שבר שאינו «חצי»: «אשלם רבע מחר ושלושה רבעים ביום שישי» / «אשלם שליש מחר
ושני שלישים ביום שישי» / «I'll pay a third tomorrow and two thirds on Friday» /
«אשלם רבע מחר ורבע ביום שישי» ⇒ PROMISE בלי תגיות — לבעלים «התחייב/ה לשלם עד 9.11» כאילו הכול מחר, ומועד
החלק השני (13.11) אובד.
בקרות: «אשלם רבע מחר והשאר ביום שישי» / «אשלם חצי מחר וחצי ביום שישי» ⇒ rest_promised.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם רבע מחר ושלושה רבעים ביום שישי", "אשלם שליש מחר ושני שלישים ביום שישי",
         "I'll pay a third tomorrow and two thirds on Friday",
         "I'll pay a quarter tomorrow and three quarters on Friday"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDDDDDDDDD: «רבע מחר ושלושה רבעים ביום שישי» בלי partial")
@pytest.mark.parametrize("text", CASES)
def test_fraction_split_keeps_both_parts(text):
    d = _d(text)
    assert "partial_promise" in d.tags and "13.11" in d.owner_summary, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["אשלם רבע מחר והשאר ביום שישי", "אשלם חצי מחר וחצי ביום שישי"])
def test_control(text):
    d = _d(text)
    assert "rest_promised" in d.tags and "13.11" in d.owner_summary
