"""מבקר 743 · JJJJJJJJJJJJJJJJJJJ 🔴: נוסח «ציינת שתוכל/י לשלם עד {date}» מצטט את סוף-ההשהיה, לא את מה שהלקוח/ה אמר/ה.

היום (בהקשר הבדיקה) = יום ראשון 8.11. «אשלם ביום חמישי» ⇒ promise_date=12.11, השהיה עד 13.11 (יום חסד) —
והתזכורת אחרי הפקיעה אומרת «ציינת שתוכל/י לשלם עד 13.11». «אשלם ב-20.11» ⇒ «עד 21.11». «אשלם מחר» ⇒ «עד 10.11».
כלומר הטקסט קורא את `promise:until` (תאריך+1) וטוען שזה התאריך שהלקוח/ה נקב/ה — סטייה של יום בכל הבטחה מתוארכת.
חמור יותר מעבר לתקרה: «אשלם ב-30.11» / «I'll pay on 30/11» / «בתחילת החודש הבא» מקוצרים (`promise_over_limit`) ל-22.11,
והלקוח/ה מקבל/ת ב-24.11 «ציינת שתוכל/י לשלם עד 23.11» — תאריך שלא נאמר, לפני המועד שכן נאמר, בטענה שהוא עבר.
שורש משותף עם 741 (תאריך מומצא), ענף אחר: הבטחות **מתוארכות**. הערה: בקרת 741 נעלה בטעות «עד 13.11» — רוככה כאן
לבדיקה כללית, כי התאריך הנכון הוא 12.11.
"""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import first_cycle

DATED = [("אשלם ביום חמישי", "12.11"), ("אשלם ב-20.11", "20.11"), ("I'll pay on 20/11", "20.11"), ("אשלם מחר", "9.11")]
OVER_LIMIT = ["אשלם ב-30.11", "I'll pay on 30/11", "אשלם בתחילת החודש הבא", "I'll pay on the 1st of next month"]


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _after_lapse(api, svc, clock, text):
    ids = first_cycle(api)
    api.post(f"/reminders/{ids[0]}/approve")
    api.post("/dispatch")
    r = api.post("/inbound", json={"sender": "0501234567", "text": text}).json()
    assert r["intent"] == "promise"
    clock.now += timedelta(days=16)
    created = api.post("/plan").json()["created"]
    mine = [i for i in created if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1]
    assert mine
    return svc._reminder(mine[0])["body"]


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJJJ: «אשלם ביום חמישי» (12.11) ⇒ «ציינת שתוכל/י לשלם עד 13.11»")
@pytest.mark.parametrize("text,said", DATED)
def test_lapsed_text_quotes_the_date_the_customer_gave(api, svc, clock, text, said):
    body = _after_lapse(api, svc, clock, text)
    assert f"ציינת שתוכל/י לשלם עד {said} " in body, body


@pytest.mark.xfail(strict=True, reason="JJJJJJJJJJJJJJJJJJJ: הבטחה ל-30.11 ⇒ «ציינת שתוכל/י לשלם עד 23.11»")
@pytest.mark.parametrize("text", OVER_LIMIT)
def test_over_limit_promise_not_told_capped_date(api, svc, clock, text):
    body = _after_lapse(api, svc, clock, text)
    assert "ציינת שתוכל/י לשלם עד 23.11" not in body, body


@pytest.mark.parametrize("text", [t for t, _ in DATED])
def test_control_dated_promise_still_gets_lapsed_followup(api, svc, clock, text):
    body = _after_lapse(api, svc, clock, text)
    assert "ציינת שתוכל/י לשלם עד" in body, body
