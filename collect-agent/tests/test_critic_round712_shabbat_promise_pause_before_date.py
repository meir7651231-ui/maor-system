"""מבקר 712 (EEEEEEEEEEEEEEEEEE 🟡): «אשלם במוצאי שבת / בשבת / אחרי שבת» ⇒ בלי מועד, ההשהיה נגמרת לפני היום שנקב.
היום (בהקשר הבדיקה) ראשון 8.11.2026. «אשלם ביום שישי» ⇒ 13.11, «I'll pay on Saturday night» ⇒ 14.11, ההשהיה עד
למחרת. אבל «אשלם במוצאי שבת», «אשלם במוצ"ש», «אשלם בשבת», «אשלם אחרי שבת», «I'll pay after Shabbat», «I'll pay this
weekend» ⇒ promise_date ריק, בלי vague_date, וההשהיה רק עד 11.11 (ברירת-מחדל) — תזכורת נשלחת ביום רביעי, לפני
המועד שהלקוח נקב (מוצ"ש 14.11), והלקוח מוטרד על הבטחה שעוד לא הגיע זמנה.
בקרות: «אשלם ביום שישי» ⇒ 13.11; «I'll pay on Saturday night» ⇒ 14.11; «אשלם בטבת» ⇒ vague_date.
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEEEE: שבת / מוצ\"ש ⇒ השהיה נגמרת לפני המועד")
@pytest.mark.parametrize("text", ["אשלם במוצאי שבת", 'אשלם במוצ"ש', "אשלם בשבת", "אשלם אחרי שבת",
                                  "I'll pay after Shabbat", "I'll pay this weekend"])
def test_shabbat_promise_not_reminded_before(text):
    d = _d(text)
    assert "vague_date" in d.tags or (d.pause_until and d.pause_until >= date(2026, 11, 14))


@pytest.mark.parametrize("text,dd", [("אשלם ביום שישי", date(2026, 11, 13)),
                                     ("I'll pay on Saturday night", date(2026, 11, 14))])
def test_control_dated(text, dd):
    assert _d(text).promise_date == dd


def test_control_vague():
    assert "vague_date" in _d("אשלם בטבת").tags


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEEEEEE: מקצה לקצה")
def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם במוצאי שבת")
    pu = out.get("pause_until")
    assert "vague_date" in (out.get("tags") or []) or (pu and str(pu) >= "2026-11-14")
