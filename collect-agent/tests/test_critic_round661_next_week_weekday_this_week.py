"""מבקר 661 (FFFFFFFFFFFFFFFF 🟠): «בשבוע הבא ביום שלישי» נרשם ליום שלישי **השבוע**.
היום ראשון 8.11. «אשלם בשבוע הבא ביום שלישי», «אשלם ביום שלישי בשבוע הבא», «אשלם שבוע הבא ביום רביעי», «next week
on tuesday I will pay» ⇒ PROMISE ל-10.11 / 11.11 (השבוע), השהיה עד 11.11 / 12.11 — תזכורת שבוע לפני המועד שהלקוח
נתן במפורש (17.11 / 18.11). מנהל 262 טיפל ב«שלישי הבא» (דו-משמעי ⇒ שאלה), אבל כאן «שבוע הבא» מפורש ונבלע.
בקרות: «אשלם ביום שלישי» ⇒ 10.11; «אשלם בשבוע הבא» ⇒ 15.11; «אשלם ביום ראשון בשבוע הבא» ⇒ 15.11.
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFF: «שבוע הבא + יום» ⇒ היום הזה השבוע")
@pytest.mark.parametrize("text,earliest", [("אשלם בשבוע הבא ביום שלישי", date(2026, 11, 15)),
                                           ("אשלם ביום שלישי בשבוע הבא", date(2026, 11, 15)),
                                           ("אשלם שבוע הבא ביום רביעי", date(2026, 11, 15)),
                                           ("next week on tuesday I will pay", date(2026, 11, 15))])
def test_next_week_weekday_not_this_week(text, earliest):
    d = _d(text)
    assert d.promise_date is None or d.promise_date >= earliest, d.promise_date


@pytest.mark.parametrize("text,expected", [("אשלם ביום שלישי", date(2026, 11, 10)),
                                           ("אשלם בשבוע הבא", date(2026, 11, 15)),
                                           ("אשלם ביום ראשון בשבוע הבא", date(2026, 11, 15))])
def test_control_dates(text, expected):
    assert _d(text).promise_date == expected


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFF: מקצה לקצה — «עד יום שלישי 10.11» על «שבוע הבא ביום שלישי»")
def test_end_to_end_next_week_tuesday(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם בשבוע הבא ביום שלישי")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "10.11" not in body


def test_control_end_to_end_tuesday(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם ביום שלישי")
    assert "10.11" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
