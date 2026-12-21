"""משפט 20.12 N-1 → backend (BACKLOG, הוראה 20.12): `/owner/inbox` — אחרי «⛔ הסרה» מכרטיס «אל תפנו אליי»
(`POST /customers/{cid}/opt-out`) ההודעה הנכנסת המקורית נשארה `needs_owner` בתור, ולצידה נוספה הודעת מערכת
`draft_stopped_opt_out` («הלקוח ביקש הסרה… פנו ללקוח אישית») — מטעה, כי בעל העסק הוא שהסיר (ההערה בקוד אמרה
«אין צורך בהודעה», אבל הסגירה רצה **אחרי** `_opt_out` שכבר עצר את הטיוטה והודיע).

נמדד לפני התיקון: BEFORE [in/unknown/route=owner_opt_out] ⇒ AFTER [system/draft_stopped_opt_out, in/unknown].
אחרי: התור ריק. גבולות: תשובה **שאושרה** ונעצרת עדיין מודיעה (מידע אמיתי); הסרה ידנית ללקוח שלא בהשהיית
soft_no_contact לא סוגרת את הודעותיו הנכנסות (בעל העסק לא קרא אותן מהכרטיס הזה).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN

PHONE = "050-1234567"
SOFT = "אני מעדיפה שלא תפנו אליי"


def _api(svc):
    svc.sync()
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _cid(svc):
    return svc.db.one("SELECT id FROM customers WHERE phone=?", (PHONE,))["id"]


def test_soft_card_closed_and_no_misleading_notice(svc):
    api = _api(svc)
    svc.inbound("sms", PHONE, SOFT)
    before = api.get("/owner/inbox").json()
    assert [(r["direction"], r.get("route")) for r in before] == [("in", "owner_opt_out")]
    assert api.post(f"/customers/{_cid(svc)}/opt-out").status_code == 200
    assert api.get("/owner/inbox").json() == []
    assert not svc.db.one("SELECT 1 FROM messages WHERE intent='draft_stopped_opt_out'")
    # ההסרה עצמה מלאה, והטיוטה סגורה בשם בעל העסק
    assert svc.db.one("SELECT opted_out FROM customers WHERE id=?", (_cid(svc),))["opted_out"] == 1
    assert {d["decided_by"] for d in svc.db.q("SELECT decided_by FROM drafts WHERE customer_id=?", (_cid(svc),))} \
        == {"owner:opt_out"}
    a = svc.db.one("SELECT detail FROM audit WHERE action='owner_opt_out' ORDER BY id DESC")
    assert '"closed_cards": 1' in a["detail"]


def test_approved_reply_stopped_still_notifies(svc):
    api = _api(svc)
    svc.inbound("sms", PHONE, "איך משלמים?")
    cid = _cid(svc)
    svc.db.x("UPDATE drafts SET status='approved' WHERE customer_id=?", (cid,))
    assert api.post(f"/customers/{cid}/opt-out").status_code == 200
    assert svc.db.one("SELECT 1 FROM messages WHERE intent='draft_stopped_opt_out' AND customer_id=?", (cid,))


def test_manual_opt_out_without_soft_pause_keeps_inbound_cards(svc):
    api = _api(svc)
    svc.inbound("sms", PHONE, "מתי נגמר?")
    cid = _cid(svc)
    assert any(r["direction"] == "in" for r in api.get("/owner/inbox").json())
    assert api.post(f"/customers/{cid}/opt-out").status_code == 200
    assert any(r["direction"] == "in" for r in api.get("/owner/inbox").json())


# ─── QA 21.12 (3fa3e118): ההסרה לא בולעת כרטיסים אחרים ─────────────────────────────────────────────────────────
@pytest.mark.parametrize("other, intent", [("אני לא חייבת כלום, החיוב שגוי", "dispute"),
                                           ("מה המידע שיש לכם עליי?", "unknown")], ids=["dispute", "dsr"])
def test_opt_out_keeps_dispute_and_dsr_cards(svc, other, intent):
    api = _api(svc)
    svc.inbound("sms", PHONE, SOFT)
    svc.inbound("sms", PHONE, other)
    assert api.post(f"/customers/{_cid(svc)}/opt-out").status_code == 200
    left = [(r["body"], r["intent"]) for r in api.get("/owner/inbox").json() if r["direction"] == "in"]
    assert (other, intent) in left            # הכרטיס האחר לא נבלע
    if intent == "unknown":                   # בקשת עיון: ההשהיה עדיין «אל תפנו» ⇒ כרטיס «אל תפנו» עצמו נסגר
        assert left == [(other, intent)]
    # מחלוקת מחליפה את ההשהיה (dispute) ⇒ שמרני: לא נסגר אף כרטיס
