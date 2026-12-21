"""גבי בדיקות 21.12 — אימות עיוור ל-N-1 (`c16b8805`): אחרי «⛔ הסרה» מכרטיס «אל תפנו אליי» (השהיית
soft_no_contact) **כל** ההודעות הנכנסות של הלקוח/ה יורדות מ-`/owner/inbox` — גם טענת תשלום שנשלחה לצד הבקשה.
«אני מעדיפה שלא תפנו אליי» + «שילמתי אתמול 500» ⇒ «⛔ הסרה» ⇒ התור ריק, אין טיוטה, החשבונית פתוחה: בעל העסק לא יודע
שיש 500 ₪ לבדוק בבנק (לפני c16b8805 הכרטיס נשאר). הצפוי: לסגור רק את כרטיסי «אל תפנו», לא טענת תשלום.
בקרות: כרטיס «אל תפנו» עצמו נסגר (N-1), ובלי הודעת `draft_stopped_opt_out` מטעה."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

PHONE = "050-1234567"
SOFT = "אני מעדיפה שלא תפנו אליי"


def _run(svc, msgs):
    svc.sync()
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    for t in msgs:
        svc.inbound("sms", PHONE, t)
    cid = svc.db.one("SELECT id FROM customers WHERE phone=?", (PHONE,))["id"]
    assert svc.db.one("SELECT paused_reason FROM customers WHERE id=?", (cid,))["paused_reason"] == "soft_no_contact"
    assert api.post(f"/customers/{cid}/opt-out").status_code == 200
    return api.get("/owner/inbox").json()


@pytest.mark.xfail(strict=True, reason="QA 21.12: c16b8805 סוגר גם טענת תשלום — ⇒ מנוע/backend")
@pytest.mark.parametrize("msgs", [[SOFT, "שילמתי אתמול 500"], ["שילמתי אתמול 500", SOFT]], ids=["after", "before"])
def test_paid_claim_card_survives_owner_opt_out(svc, msgs):
    inbox = _run(svc, msgs)
    assert any(r["direction"] == "in" and r.get("intent") == "paid_claim" for r in inbox), inbox


def test_soft_card_itself_still_closed(svc):
    inbox = _run(svc, [SOFT, "באמת, עדיף שלא תפנו"])
    assert inbox == []
    assert not svc.db.one("SELECT 1 FROM messages WHERE intent='draft_stopped_opt_out'")
