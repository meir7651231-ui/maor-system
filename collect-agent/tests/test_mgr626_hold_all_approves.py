"""מנהל 626 — סגירת מבקר 407.

ZZZZZ 🟡: ללקוח מסומן ר-6 **כל** אישור (גם טיוטת מערכת שלא נערכה, למשל copy_request «נשלח לכם שוב את חשבונית») דורש
`confirm_hold`; עם האישור — נשלח. הסרה / «מספר שגוי» — בלי שינוי. /app + /ui: הכפתור כבוי עד הסימון גם בלי עריכה.
YYYYY 🟢: הסיכום ללקוח מסומן לא אומר «נשלח קישור תשלום».
XXXXX 🟡: GET /owner/inbox ⇒ `linked_holds` חי לכרטיס 👥; אחרי «חידוש» יורד; payload פגום ⇒ בלי שדה (לא 500)."""
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.inbox import _drop_link_claim, linked_holds
from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

ROOT = Path(__file__).resolve().parents[1]


def _ready(svc):
    svc.sync()
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def _copy_draft(svc, hold):
    _ready(svc)
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.set_hold(c["id"], hold)
    svc.inbound("sms", c["phone"], "אפשר העתק של החשבונית?")
    return svc.db.one("SELECT * FROM drafts WHERE customer_id=? ORDER BY id DESC", (c["id"],))


def test_unedited_system_draft_needs_confirm_then_sends(svc, fake_gi):
    d = _copy_draft(svc, "minor")
    with pytest.raises(ValueError, match="confirm_hold"):
        svc.inbox.approve_draft(d["id"])
    out = svc.inbox.approve_draft(d["id"], confirm_hold=True)
    assert out["status"] in ("approved", "sent", "sent_dry_run")


def test_card_hold_check_for_system_draft(svc, fake_gi):
    d = _copy_draft(svc, "deceased")
    card = next(x for x in svc.inbox.drafts() if x["id"] == d["id"])
    assert card["hold_check"] == "נפטר/ה"


def test_drop_link_claim():
    assert _drop_link_claim("דנה שאל/ה איך משלמים — נשלח קישור תשלום.") == "דנה שאל/ה איך משלמים."
    assert _drop_link_claim("דנה שאל/ה — נשלח קישור ל-1001; על 1002 אין קישור.") == "דנה שאל/ה."
    assert _drop_link_claim("בלי טענה") == "בלי טענה"


def _shared(svc, fake_gi):
    fake_gi.docs[1]["client"]["phone"] = "050-1234567"
    _ready(svc)
    svc.set_hold(1, "minor")
    return svc.inbound("sms", "050-1234567", "אשלם ב-12")["card_id"]


def test_owner_inbox_linked_holds_live(svc, fake_gi):
    card = _shared(svc, fake_gi)
    api = TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)
    row = next(r for r in api.get("/owner/inbox").json() if r["id"] == card)
    assert [h["id"] for h in row["linked_holds"]] == [1] and row["linked_holds"][0]["hold"] == "קטין/ה"
    svc.db.x("UPDATE customers SET paused_reason=NULL WHERE id=1")   # «חידוש» ⇒ הסימון יורד בקריאה הבאה
    row = next(r for r in api.get("/owner/inbox").json() if r["id"] == card)
    assert "linked_holds" not in row


def test_linked_holds_corrupt_payload(svc):
    for bad in (None, "", "{", "[]", '{"linked_customers": "x"}', '{"linked_customers": [{"id": "1"}]}'):
        assert linked_holds(svc.db, bad) == []


def test_ui_and_app_require_hold_without_edit():
    tsx = (ROOT / "web/src/pages/Inbox.tsx").read_text(encoding="utf-8")
    ui = (ROOT / "app/ui.html").read_text(encoding="utf-8")
    assert "(!!d.hold_check && !confirmHold)" in tsx
    assert "(!!d.hold_check&&!cmHold[id])" in ui
    notices = (ROOT / "web/src/lib/notices.ts").read_text(encoding="utf-8")
    assert "withHolds(linkedCustomers(r.payload), r.linked_holds)" in notices
