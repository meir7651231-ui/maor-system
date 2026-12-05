"""מנהל 629 (STATUS 628 «הבא» 2 — מבנה: `UPDATE plans` בלי בדיקת שורות).

באג (🟡, שרת): `inbox._try_send` — אחרי שהצעת פריסה **יצאה** מהתור, `UPDATE plans SET status='approved' WHERE … IN
('proposed','approving')` רץ ב-db.x בלי בדיקת שורות. הסדר שהוכרע בזמן השליחה (הלקוח ביקש הסדר אחר ⇒ superseded,
התיישנות ⇒ rejected) נשאר מת — אבל השיחה סומנה «הצעת פריסה נשלחה» עם הלוח של ההסדר המת, ובעל העסק לא ידע שההצעה
הישנה בידי הלקוח. «מאשר» של הלקוח נקשר להסדר אחר (החדש) או לשום דבר.
תיקון: המעבר מותנה ונבדק. ההסדר לא חי ⇒ בלי סימון «הוצע» · audit `plan_offer_sent_after_decision` · כרטיס לבעל העסק.
"""
from __future__ import annotations

import inspect
from dataclasses import replace
from datetime import timedelta

import pytest

PHONE = "050-1234567"


def _queued_offer(svc):
    svc.sync()
    cid = svc.db.one("SELECT id FROM customers WHERE phone=?", (PHONE,))["id"]
    pid = svc.propose_plan(cid, 3)
    good = svc.s
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=30)).isoformat())
    assert svc.approve_plan(pid)["queued"] is True
    svc.s = good
    dr = svc.db.one("SELECT * FROM drafts WHERE plan_id=? AND status='approved'", (pid,))
    return cid, pid, dr


def _cards(svc, cid):
    return svc.db.q("SELECT body FROM messages WHERE customer_id=? AND intent='plan_offer_after_decision'", (cid,))


def _offered(svc, cid):
    row = svc.db.one("SELECT offered_plan FROM conversations WHERE customer_id=?", (cid,))
    return bool(row and row["offered_plan"])


@pytest.mark.parametrize("dead", ["superseded", "rejected"])
def test_offer_sent_after_plan_decided_cards_owner_and_not_offered(svc, dead):
    cid, pid, dr = _queued_offer(svc)
    svc.db.x("UPDATE plans SET status=? WHERE id=?", (dead, pid))
    assert svc.inbox._try_send(dr["id"]) is True
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (dr["id"],))["status"] == "sent_dry_run"
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == dead   # לא קם לתחייה
    assert not _offered(svc, cid)
    cards = _cards(svc, cid)
    assert len(cards) == 1 and "כבר לא בתוקף" in cards[0]["body"]
    a = svc.db.one("SELECT detail FROM audit WHERE action='plan_offer_sent_after_decision'")
    assert a and f'"plan_status": "{dead}"' in a["detail"]


def test_normal_queued_offer_approves_and_marks_offered(svc):
    cid, pid, dr = _queued_offer(svc)
    assert svc.inbox._try_send(dr["id"]) is True
    assert svc.db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "approved"
    assert _offered(svc, cid)
    assert not _cards(svc, cid)


def test_source_guard_plan_update_checked():
    from app import inbox as inbox_mod
    src = inspect.getsource(inbox_mod.ConversationInbox._try_send)
    assert "self.db.x(\"UPDATE plans" not in src
    assert "plan_offer_sent_after_decision" in src
