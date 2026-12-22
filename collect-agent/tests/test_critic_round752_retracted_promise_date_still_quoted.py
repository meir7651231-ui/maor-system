"""מבקר 752 · SSSSSSSSSSSSSSSSSSS 🟠: תקיפת 17b3ac90 (741/743) — תאריך שהלקוח/ה **חזר/ה בו** עדיין מצוטט.

התיקון מצטט רק תאריך מ-audit `promise_said`, ומאתר אותו לפי `until` של ההשהיה. היום (בהקשר הבדיקה) = ראשון 8.11:
«אשלם ביום שלישי» ⇒ promise_said(10.11, until=11.11). אם באותו יום הלקוח/ה חוזר/ת בו — «בעצם לא בטוחה, אשלם כשאוכל»,
«actually not sure when, I'll pay when I can», «אשלם» — ההבטחה החדשה בלי תאריך, וההשהיה שלה היא ברירת-המחדל היום+3
= **אותו** 11.11. `promise_said_for(cid, "2026-11-11")` מוצא את שורת ה-audit הישנה ⇒ התזכורת אחרי הפקיעה:
«ציינת שתוכל/י לשלם עד 10.11» — תאריך שהלקוח/ה ביטל/ה במפורש. המפתח `until` אינו מזהה את ההבטחה האחרונה.
בקרות: «אשלם ביום שלישי» לבד ⇒ «עד 10.11»; «אשלם» לבד ⇒ הנוסח העדין בלי תאריך.
"""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import first_cycle

RETRACTED = [["אשלם ביום שלישי", "בעצם לא בטוחה, אשלם כשאוכל"],
             ["I'll pay on Tuesday", "actually not sure when, I'll pay when I can"],
             ["אשלם ביום שלישי", "אשלם"]]


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _after_lapse(api, svc, clock, texts):
    ids = first_cycle(api)
    api.post(f"/reminders/{ids[0]}/approve")
    api.post("/dispatch")
    for t in texts:
        assert api.post("/inbound", json={"sender": "0501234567", "text": t}).json()["intent"] == "promise"
    clock.now += timedelta(days=16)
    created = api.post("/plan").json()["created"]
    mine = [i for i in created if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1]
    assert mine
    return svc._reminder(mine[0])["body"]


@pytest.mark.xfail(strict=True, reason="SSSSSSSSSSSSSSSSSSS: «אשלם ביום שלישי» ⇒ «אשלם כשאוכל» ⇒ «עד 10.11»")
@pytest.mark.parametrize("texts", RETRACTED)
def test_retracted_date_not_quoted(api, svc, clock, texts):
    body = _after_lapse(api, svc, clock, texts)
    assert "עד 10.11" not in body, body


def test_control_dated_alone_quotes_date(api, svc, clock):
    assert "ציינת שתוכל/י לשלם עד 10.11" in _after_lapse(api, svc, clock, ["אשלם ביום שלישי"])


def test_control_undated_alone_no_date(api, svc, clock):
    body = _after_lapse(api, svc, clock, ["אשלם"])
    assert "ציינת שתוכל/י לשלם עד" not in body and "רק מוודאים" in body, body
