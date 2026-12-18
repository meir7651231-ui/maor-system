"""מבקר 668 (MMMMMMMMMMMMMMMM 🟠): «השבוע אין לי כסף, אשלם ביום שלישי» ⇒ הבטחה ליום שלישי השבוע.
היום ראשון 8.11. מנהל 885 לימד ש«בשבוע הבא יהיה לי כסף, אשלם ביום שלישי» ⇒ 17.11 (לא לפני שיש כסף), אבל אותו
עיקרון בניסוח אחר נשבר: «השבוע אין לי כסף, אשלם ביום שלישי» / «השבוע אני בלי כסף, ביום רביעי אשלם» /
«no money this week, I'll pay tuesday» ⇒ 10.11 / 11.11 — השבוע שהלקוח אמר שאין בו כסף; «בחודש הבא יהיה לי כסף,
אשלם ביום שלישי» / «I'll have money next month, I'll pay on tuesday» ⇒ 10.11. ללקוח: «רשמנו… עד יום שלישי 10.11».
בקרות: «אשלם ביום שלישי» ⇒ 10.11; «בשבוע הבא יהיה לי כסף, אשלם ביום שלישי» ⇒ 17.11 (885); «השבוע אין לי כסף» ⇒
cant_pay.
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMM: «השבוע אין לי כסף» / «בחודש הבא יהיה» ⇒ היום של השבוע")
@pytest.mark.parametrize("text", ["השבוע אין לי כסף, אשלם ביום שלישי", "השבוע אני בלי כסף, ביום רביעי אשלם",
                                  "no money this week, I'll pay tuesday", "בחודש הבא יהיה לי כסף, אשלם ביום שלישי",
                                  "I'll have money next month, I'll pay on tuesday"])
def test_no_money_now_weekday_not_this_week(text):
    d = _d(text)
    assert d.promise_date is None or d.promise_date >= date(2026, 11, 15), d.promise_date


@pytest.mark.parametrize("text,expected", [("אשלם ביום שלישי", date(2026, 11, 10)),
                                           ("בשבוע הבא יהיה לי כסף, אשלם ביום שלישי", date(2026, 11, 17))])
def test_control_dates(text, expected):
    assert _d(text).promise_date == expected


def test_control_no_money_this_week_alone():
    assert _d("השבוע אין לי כסף").intent.value == "cant_pay"


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMM: «רשמנו… עד יום שלישי 10.11» לשבוע בלי כסף")
def test_end_to_end_no_money_this_week(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "השבוע אין לי כסף, אשלם ביום שלישי")
    assert "10.11" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_tuesday(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם ביום שלישי")
    assert "10.11" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
