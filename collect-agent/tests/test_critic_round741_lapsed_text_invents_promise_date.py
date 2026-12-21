"""מבקר 741 · HHHHHHHHHHHHHHHHHHH 🔴: תקיפת 18858748 (מנהל 333) — נוסח «ציינת שתוכל/י לשלם עד {date}» **ממציא תאריך**.

הבטחה בלי תאריך («אשלם», «I'll pay soon») או עם מועד עמום («אשלם אחרי חנוכה») ⇒ המנוע רושם לבעלים «בלי תאריך.
שאלתי עד מתי; הושהה ל-3 ימים» — אבל ההשהיה נשמרת כ-`promise:until=<היום+3>`. אחרי הפקיעה, `promise_lapsed_for`
קורא את התאריך הזה כאילו הלקוח/ה נקב/ה בו, והתזכורת ללקוח/ה אומרת «ציינת שתוכל/י לשלם עד 11.11» — תאריך שלא
נאמר מעולם (ובמקרה של «אחרי חנוכה» — סותר את מה שנאמר). טענה עובדתית כוזבת בהודעת גבייה ללקוח.
בקרה: «אשלם ביום חמישי» ⇒ יש הודעת-פקיעה מתוארכת (התאריך עצמו — ממצא 743: 13.11 במקום 12.11).
"""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import first_cycle

UNDATED = ["אשלם", "I'll pay soon", "אשלם אחרי חנוכה"]


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _after_lapse(api, svc, clock, text):
    ids = first_cycle(api)
    api.post(f"/reminders/{ids[0]}/approve")
    api.post("/dispatch")
    r = api.post("/inbound", json={"sender": "0501234567", "text": text}).json()
    assert r["intent"] == "promise"
    clock.now += timedelta(days=8)
    created = api.post("/plan").json()["created"]
    mine = [i for i in created if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1]
    assert mine
    return svc._reminder(mine[0])["body"]


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHHHHHHHHHHH: הבטחה בלי תאריך ⇒ «ציינת שתוכל/י לשלם עד 11.11»")
@pytest.mark.parametrize("text", UNDATED)
def test_undated_promise_not_told_invented_date(api, svc, clock, text):
    body = _after_lapse(api, svc, clock, text)
    assert "ציינת שתוכל/י לשלם עד" not in body, body


def test_control_dated_promise_keeps_its_date(api, svc, clock):
    body = _after_lapse(api, svc, clock, "אשלם ביום חמישי")
    assert "ציינת שתוכל/י לשלם עד" in body, body
