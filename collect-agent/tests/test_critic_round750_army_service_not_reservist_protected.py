"""מבקר 750 · QQQQQQQQQQQQQQQQQQQ 🟠: שירות צבאי שאינו נוסח «מילואים» ⇒ בלי ההגנה של `reservist` (השהיה ל-30 יום).

«אני במילואים», «קיבלתי צו 8», «I'm doing reserve duty», «בעלי במילואים» ⇒ CANT_PAY + `reservist` + השהיה עד 8.12.
אבל: «אני בצבא», «אני חייל בסדיר», «I'm in the army», «I'm deployed», «I'm in miluim» (תעתיק) ⇒ UNKNOWN + Stop.NONE —
התזכורות ממשיכות לחייל/ת בשירות; ועם תוספת «אשלם כשאשתחרר» / «will pay when I'm back» ⇒ PROMISE עם השהיה של 3 ימים
בלבד (11.11) — ואז, לפי 741, «ציינת שתוכל/י לשלם עד 11.11». אותו מצב-חיים כמו מילואים, יחס שונה לגמרי.
בקרות: «אני במילואים», «קיבלתי צו 8», «I'm doing reserve duty», «אני במילואים, אשלם כשאשתחרר» ⇒ reservist עד 8.12.
"""
from datetime import date

import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

SERVICE = ["אני בצבא", "אני חייל בסדיר", "I'm in the army", "I'm deployed", "I'm in miluim",
           "אני בצבא, אשלם כשאשתחרר", "I'm deployed, will pay when I'm back"]
CONTROLS = ["אני במילואים", "קיבלתי צו 8", "I'm doing reserve duty", "אני במילואים, אשלם כשאשתחרר"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQQQQQQ: «אני בצבא» ⇒ UNKNOWN+NONE; «…אשלם כשאשתחרר» ⇒ 3 ימים")
@pytest.mark.parametrize("text", SERVICE)
def test_army_service_gets_reservist_like_pause(text):
    d = _d(text)
    assert d.stop is not Stop.NONE and d.pause_until is not None and d.pause_until >= date(2026, 12, 1), (
        d.intent, d.tags, d.pause_until)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_reservist_pause(text):
    d = _d(text)
    assert "reservist" in d.tags and d.pause_until == date(2026, 12, 8)
