"""גבי בדיקות 22.12 (סט #38): אימות עיוור ל-promise_said (662ce43b/fa353b8b) בניסוחים שמחוץ לבדיקות העיצוב.

אינווריאנט: מה שהבעלים רואה (`promise_said` ב-/reminders) ומה שהלקוח/ה מקבל/ת (גוף התזכורת) — אותו יום.
- יש `promise_said` ⇒ גוף התזכורת מצטט בדיוק את אותו יום («עד D.M»).
- אין `promise_said` ⇒ הגוף לא מצטט תאריך-שנאמר («ציינת שתוכל/י לשלם עד») — וה-UI אומר «ההשהיה נגמרה ב-…».
"""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import first_cycle


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _lapse_texts(api, svc, clock, texts, days):
    ids = first_cycle(api)
    api.post(f"/reminders/{ids[0]}/approve")
    api.post("/dispatch")
    for t in texts:
        assert api.post("/inbound", json={"sender": "0501234567", "text": t}).json()["intent"] == "promise", t
    clock.now += timedelta(days=days)
    created = api.post("/plan").json()["created"]
    mine = [i for i in created if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1]
    assert mine, texts
    return mine[0]


def _dm(iso):
    d = date.fromisoformat(iso)
    return f"{d.day}.{d.month}"


CASES = [  # (רצף הודעות, ימים עד הפקיעה, התאריך הצפוי שנאמר)
    (["I'll pay on Thursday"], 8, "2026-11-12"),
    (["I'll pay on 11/13"], 8, "2026-11-13"),                    # 744: קריאה אמריקאית (11/12 דו-משמעי — ראו דוח)
    (["אשלם מחר", "בעצם אשלם ביום רביעי"], 8, "2026-11-11"),      # ההבטחה האחרונה גוברת בשני המסכים
    (["אשלם ב-10.11"], 6, "2026-11-10"),
]


@pytest.mark.parametrize("texts,days,said", CASES)
@pytest.mark.parametrize("view", ["summary", "list"])
def test_owner_and_customer_see_same_said_day(api, svc, clock, texts, days, said, view):
    rid = _lapse_texts(api, svc, clock, texts, days)
    r = {x["id"]: x for x in api.get(f"/reminders?status=pending_approval&view={view}").json()}[rid]
    body = svc._reminder(rid)["body"]
    assert r.get("promise_said") == said, (r, body)
    assert f"עד {_dm(said)}" in body, body


@pytest.mark.parametrize("text", ["I'll pay soon", "אשלם כשאוכל"])
def test_undated_never_quotes_a_date_anywhere(api, svc, clock, text):
    rid = _lapse_texts(api, svc, clock, [text], 8)
    r = {x["id"]: x for x in api.get("/reminders?status=pending_approval&view=summary").json()}[rid]
    assert r.get("promise_lapsed") and "promise_said" not in r, r
    assert "ציינת שתוכל/י לשלם עד" not in svc._reminder(rid)["body"]
