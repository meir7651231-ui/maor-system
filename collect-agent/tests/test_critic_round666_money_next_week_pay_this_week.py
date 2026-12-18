"""מבקר 666 (KKKKKKKKKKKKKKKK 🟠, רגרסיה של מנהל 883): «בשבוע הבא יהיה לי כסף, אשלם ביום שלישי» ⇒ שלישי השבוע.
היום ראשון 8.11. 883 החזיר «שבוע הבא» של פסוקית-אירוע («יש לי חתונה») ליום של השבוע — אבל עכשיו גם פסוקית
שבה הכסף רק מגיע בשבוע הבא מושכת את היום לשבוע הזה, לפני שיש ללקוח כסף:
  «בשבוע הבא יהיה לי כסף, אשלם ביום שלישי» ⇒ 10.11 (לפני 883: 17.11);
  «רק בשבוע הבא יהיה לי כסף, אשלם ביום רביעי» ⇒ 11.11 (היה 18.11);
  «בשבוע הבא יש לי חתונה, אז אשלם ביום רביעי בשבוע שאחריו» ⇒ 11.11 (היה 18.11; נכון: 25.11).
תזכורת שבוע לפני שהלקוח אמר שיהיה לו כסף. ללא עקביות: «בשבוע הבא נכנסת המשכורת, אז ביום שלישי אשלם» ⇒ 17.11.
בקרות: «בשבוע הבא נכנסת המשכורת, אז ביום שלישי אשלם» ⇒ 17.11; «בשבוע הבא יש לי חתונה אז אשלם ביום רביעי» ⇒
11.11 (883); «אשלם ביום שלישי» ⇒ 10.11.
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKK: «בשבוע הבא יהיה לי כסף» ⇒ היום של השבוע")
@pytest.mark.parametrize("text", ["בשבוע הבא יהיה לי כסף, אשלם ביום שלישי",
                                  "רק בשבוע הבא יהיה לי כסף, אשלם ביום רביעי",
                                  "בשבוע הבא יש לי חתונה, אז אשלם ביום רביעי בשבוע שאחריו"])
def test_money_or_week_after_not_this_week(text):
    d = _d(text)
    assert d.promise_date is None or d.promise_date >= date(2026, 11, 15), d.promise_date


@pytest.mark.parametrize("text,expected", [("בשבוע הבא נכנסת המשכורת, אז ביום שלישי אשלם", date(2026, 11, 17)),
                                           ("בשבוע הבא יש לי חתונה אז אשלם ביום רביעי", date(2026, 11, 11)),
                                           ("אשלם ביום שלישי", date(2026, 11, 10))])
def test_control_dates(text, expected):
    assert _d(text).promise_date == expected


@pytest.mark.xfail(strict=True, reason="KKKKKKKKKKKKKKKK: טיוטה «עד יום רביעי 11.11» לפני שיש כסף")
def test_end_to_end_money_next_week(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "רק בשבוע הבא יהיה לי כסף, אשלם ביום רביעי")
    assert "11.11" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_salary_next_week(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "בשבוע הבא נכנסת המשכורת, אז ביום שלישי אשלם")
    assert "17.11" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
