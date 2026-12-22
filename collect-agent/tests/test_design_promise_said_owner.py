"""גבי עיצוב 22.12 (מבקר 741/743 — הצד של הבעלים): האות «💔» לבעלים מציג את התאריך **שהלקוח/ה נקב/ה**, כמו הנוסח ללקוח.

היה: `promise_lapsed` = סוף-ההשהיה (13.11) ⇒ הצ׳יפ «הבטיח/ה לשלם עד 13.11», בזמן שהלקוח קיבל «ציינת שתוכל/י לשלם
עד 12.11» — יום שונה בין שני המסכים. עכשיו `/reminders` (summary + list) מחזיר גם `promise_said` — רק כשנאמר תאריך,
ותמיד **אותו** תאריך שהמנוע מצטט ללקוח. בלי תאריך שנאמר ⇒ השדה חסר והממשק אומר «ההשהיה נגמרה ב-…».
"""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import first_cycle


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _lapse(api, svc, clock, text, days=8):
    ids = first_cycle(api)
    api.post(f"/reminders/{ids[0]}/approve")
    api.post("/dispatch")
    assert api.post("/inbound", json={"sender": "0501234567", "text": text}).json()["intent"] == "promise"
    clock.now += timedelta(days=days)
    created = api.post("/plan").json()["created"]
    mine = [i for i in created if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1]
    assert mine
    return mine[0]


def _rows(api, view):
    return {r["id"]: r for r in api.get(f"/reminders?status=pending_approval&view={view}").json()}


@pytest.mark.parametrize("view", ["summary", "list"])
def test_said_date_is_what_the_customer_said_not_pause_end(api, svc, clock, view):
    rid = _lapse(api, svc, clock, "אשלם ביום חמישי")   # 8.11 ⇒ 12.11; ההשהיה עד 13.11
    r = _rows(api, view)[rid]
    assert r["promise_lapsed"] == "2026-11-13" and r["promise_said"] == "2026-11-12", r
    assert "ציינת שתוכל/י לשלם עד 12.11 " in svc._reminder(rid)["body"]   # אותו יום כמו ללקוח
    assert all("promise_said" not in x for k, x in _rows(api, view).items() if k != rid)


@pytest.mark.parametrize("text", ["אשלם", "אשלם אחרי חנוכה"])
def test_undated_promise_has_no_said_field(api, svc, clock, text):
    rid = _lapse(api, svc, clock, text)
    for view in ("summary", "list"):
        r = _rows(api, view)[rid]
        assert r.get("promise_lapsed") and "promise_said" not in r, (view, r)


def test_over_limit_approved_quotes_requested_date(api, svc, clock):
    ids = first_cycle(api)
    api.post(f"/reminders/{ids[0]}/approve")
    api.post("/dispatch")
    api.post("/inbound", json={"sender": "0501234567", "text": "אשלם ב-30.11"})
    svc.decide_promise_request(1, True)
    clock.now += timedelta(days=25)
    rid = [i for i in api.post("/plan").json()["created"]
           if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1][0]
    assert _rows(api, "summary")[rid]["promise_said"] == "2026-11-30"


def test_corrupt_said_is_ignored(api, svc, clock):
    rid = _lapse(api, svc, clock, "אשלם ביום חמישי")
    # audit append-only ⇒ רשומה חדשה ופגומה לאותו (לקוח, until): האחרונה גוברת ⇒ אין תאריך (כמו promise_said_for)
    svc.audit("customer", "promise_said", {"customer": 1, "said": "12/11", "until": "2026-11-13"})
    assert svc.promise_said_for(1, "2026-11-13") is None
    assert "promise_said" not in _rows(api, "summary")[rid]
