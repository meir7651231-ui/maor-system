"""מבקר 841 · EEEEEEEEEEEEEEEEEEEEEEE 🟠: שארית 12239757 (1026) — אחוז + «והשאר» ⇒ PROMISE רגיל, הפיצול אובד.

«אשלם 50% מחר» ⇒ partial 600 (תקין), ו-«אשלם רבע מחר והשאר ביום שישי» ⇒ partial + rest_promised 13.11 (תקין). אבל
«אשלם 50% מחר והשאר ביום שישי» / «אשלם 25% עכשיו והשאר ביום שישי» / «I'll pay 50% tomorrow and the rest on Friday» /
«אשלם חמישים אחוז מחר והיתרה ביום שישי» / «אשלם 50% מחר ו-50% ביום שישי» ⇒ PROMISE בלי תגיות — לבעלים «התחייב/ה לשלם
עד 9.11» כאילו הכול מחר; 13.11 אובד. «אשלם 50 אחוז היום והשאר מחר» ⇒ 9.11 בלבד (היום אובד).
בקרות: «אשלם 50% מחר» ⇒ partial; «אשלם רבע מחר והשאר ביום שישי» ⇒ rest_promised.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם 50% מחר והשאר ביום שישי", "אשלם 25% עכשיו והשאר ביום שישי",
         "I'll pay 50% tomorrow and the rest on Friday", "אשלם חמישים אחוז מחר והיתרה ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEEEEEEEEE: «אשלם 50% מחר והשאר ביום שישי» בלי rest_promised")
@pytest.mark.parametrize("text", CASES)
def test_percent_split_keeps_rest(text):
    d = _d(text)
    assert "rest_promised" in d.tags and "13.11" in d.owner_summary, (d.intent, d.tags)


def test_control_percent():
    assert "partial_promise" in _d("אשלם 50% מחר").tags


def test_control_fraction_split():
    assert "rest_promised" in _d("אשלם רבע מחר והשאר ביום שישי").tags
