"""מבקר 662 (GGGGGGGGGGGGGGGG 🟠): תיקון 879 — מילה בין «שבוע הבא» ליום ⇒ שוב יום השבוע.
היום ראשון 8.11. מנהל 879 סגר את «בשבוע הבא ביום שלישי» (⇒ 17.11), אבל ברגע שיש מילה/פסוק בין «שבוע הבא» לשם
היום: «אשלם בשבוע הבא אחרי יום שלישי», «אשלם ביום שלישי, לא השבוע אלא בשבוע הבא» (שלילה מפורשת של השבוע!),
«אשלם ביום שלישי, אבל של שבוע הבא», «בשבוע הבא אני אשלם, אולי ביום רביעי», «אשלם בשבוע הבא איפשהו ביום שלישי»
⇒ PROMISE ל-10.11 / 11.11 (השבוע) — תזכורת לפני המועד שהלקוח נתן; ללקוח «עד יום שלישי 10.11».
בקרות: «אשלם בשבוע הבא ביום שלישי» ⇒ 17.11; «אשלם ביום שלישי» ⇒ 10.11; «אשלם השבוע, ביום שלישי, לא בשבוע הבא»
⇒ 10.11 (נכון — כאן נשלל שבוע הבא).
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx

NEXT_SUNDAY = date(2026, 11, 15)


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGG: מילה בין «שבוע הבא» ליום ⇒ יום השבוע")
@pytest.mark.parametrize("text", ["אשלם בשבוע הבא אחרי יום שלישי",
                                  "אשלם ביום שלישי, לא השבוע אלא בשבוע הבא",
                                  "אשלם ביום שלישי, אבל של שבוע הבא",
                                  "בשבוע הבא אני אשלם, אולי ביום רביעי",
                                  "אשלם בשבוע הבא איפשהו ביום שלישי"])
def test_next_week_with_words_before_weekday(text):
    d = _d(text)
    assert d.promise_date is None or d.promise_date >= NEXT_SUNDAY, d.promise_date


@pytest.mark.parametrize("text,expected", [("אשלם בשבוע הבא ביום שלישי", date(2026, 11, 17)),
                                           ("אשלם ביום שלישי", date(2026, 11, 10)),
                                           ("אשלם השבוע, ביום שלישי, לא בשבוע הבא", date(2026, 11, 10))])
def test_control_dates(text, expected):
    assert _d(text).promise_date == expected


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGGGG: «לא השבוע אלא בשבוע הבא» ⇒ 10.11 בטיוטה")
def test_end_to_end_not_this_week_but_next(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם ביום שלישי, לא השבוע אלא בשבוע הבא")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "10.11" not in body


def test_control_end_to_end_next_week_tuesday(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם בשבוע הבא ביום שלישי")
    assert "10.11" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
