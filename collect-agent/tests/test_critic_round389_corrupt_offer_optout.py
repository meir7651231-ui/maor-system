"""מבקר סבב 389 · DDDDD 🟠: `conversations.offered_plan` פגום ⇒ «הסר אותי» נופל ⇒ ההסרה לא נרשמת (§30א).

`app/inbox.py` → בניית ההקשר (`json.loads(conv["offered_plan"])` + `Installment(i["n"], i["due"], …)`) בלי הגנה,
ומחושבת **לפני** טיפול בבקשת ההסרה. `{not json` / `[{"n":1}]` / `5` ⇒ JSONDecodeError / KeyError / TypeError.
ב-webhook של 019 ⇒ 500 בכל ניסיון חוזר של הספק (המפתח משוחרר) ⇒ הלקוח לעולם לא מוסר. אותו דפוס:
`app/service.py` (`json.loads(conv["offered_plan"])` ב-~6361/6384). ‏599/600 הגנו על payload/installments/owner_actions
— לא על offered_plan.
"""
from __future__ import annotations

import dataclasses
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN


@pytest.fixture
def cust(svc, fake_gi):
    svc.sync()
    for i in svc.plan():
        svc.approve(i)
    svc.dispatch()
    c = svc.db.one("SELECT * FROM customers WHERE phone IS NOT NULL AND last_sent_at IS NOT NULL")
    svc.inbox   # noqa: B018 — יוצר את טבלת conversations
    return c


def _corrupt(svc, cid, junk):
    svc.db.x("INSERT INTO conversations(customer_id,state,offered_plan,updated_at) VALUES(?,?,?,?) "
             "ON CONFLICT(customer_id) DO UPDATE SET offered_plan=excluded.offered_plan",
             (cid, "idle", junk, "2026-12-01T00:00:00"))


@pytest.mark.xfail(strict=True, reason="DDDDD: offered_plan פגום ⇒ «הסר» נופל ולא נרשם")
@pytest.mark.parametrize("junk", ["{not json", '[{"n":1}]', "5"])
def test_opt_out_survives_corrupt_offered_plan(svc, cust, junk):
    _corrupt(svc, cust["id"], junk)
    try:
        svc.inbound("sms", cust["phone"], "הסר אותי")
    finally:
        opted = svc.db.one("SELECT opted_out FROM customers WHERE id=?", (cust["id"],))["opted_out"]
    assert opted == 1


@pytest.mark.xfail(strict=True, reason="DDDDD: ה-webhook של 019 מחזיר 500 בכל ניסיון — ההסרה אובדת")
def test_019_opt_out_with_corrupt_offered_plan(svc, cust):
    _corrupt(svc, cust["id"], "{not json")
    svc.s = dataclasses.replace(svc.s, sms_webhook_key="w" * 32)
    pub = TestClient(create_app(svc, owner_token=OWNER_TOKEN), raise_server_exceptions=False)
    r = pub.post("/webhooks/sms/019?k=" + "w" * 32,
                 content=urlencode({"phone": cust["phone"], "message": "הסר אותי"}),
                 headers={"content-type": "application/x-www-form-urlencoded"})
    assert r.status_code == 200
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=?", (cust["id"],))["opted_out"] == 1
