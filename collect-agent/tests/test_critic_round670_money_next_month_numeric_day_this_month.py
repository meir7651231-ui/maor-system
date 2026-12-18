"""מבקר 670 (OOOOOOOOOOOOOOOO 🟠, שארית 887): «בחודש הבא יהיה לי כסף, אשלם ב-10» ⇒ 10.11 (החודש).
היום 8.11. מנהל 887 לימד ש«בחודש הבא יהיה לי כסף» + יום בשבוע ⇒ בחודש הבא (1.12), ו«…אשלם בעשירי» ⇒ 10.12. אבל
כשהיום בחודש כתוב בספרות: «בחודש הבא יהיה לי כסף, אשלם ב-10» / «…ב-10 לחודש» / «רק בחודש הבא יהיה לי כסף, אשלם
ב10» / «I'll have money next month, I'll pay on the 10th» ⇒ 10.11; «בחודש הבא אקבל משכורת, אשלם ב-20» / «החודש אין
לי כסף, אשלם ב-20» ⇒ 20.11 — לפני שיש ללקוח כסף; ללקוח «רשמנו… עד יום שלישי 10.11».
בקרות: «אשלם ב-10» ⇒ 10.11; «אשלם ב-10 לחודש הבא» ⇒ «10.12»; «בחודש הבא יהיה לי כסף, אשלם בעשירי» ⇒ «10.12».
"""
from datetime import date

import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOO: כסף בחודש הבא + יום בספרות ⇒ החודש")
@pytest.mark.parametrize("text", ["בחודש הבא יהיה לי כסף, אשלם ב-10", "בחודש הבא יהיה לי כסף, אשלם ב-10 לחודש",
                                  "רק בחודש הבא יהיה לי כסף, אשלם ב10",
                                  "I'll have money next month, I'll pay on the 10th",
                                  "בחודש הבא אקבל משכורת, אשלם ב-20", "החודש אין לי כסף, אשלם ב-20"])
def test_money_next_month_numeric_day_not_this_month(text):
    d = _d(text)
    assert d.promise_date is None or d.promise_date > date(2026, 11, 20), d.promise_date


def test_control_plain_numeric_day():
    assert _d("אשלם ב-10").promise_date == date(2026, 11, 10)


@pytest.mark.parametrize("text", ["אשלם ב-10 לחודש הבא", "בחודש הבא יהיה לי כסף, אשלם בעשירי"])
def test_control_next_month_reply(text):
    assert "10.12" in (_d(text).reply or "")


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOOOOOO: «רשמנו… עד יום שלישי 10.11»")
def test_end_to_end_money_next_month_on_10(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "בחודש הבא יהיה לי כסף, אשלם ב-10")
    assert "10.11" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]


def test_control_end_to_end_on_10(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם ב-10")
    assert "10.11" in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
