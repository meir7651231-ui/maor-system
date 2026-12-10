"""מבקר 498 · GGGGGGGGGG: «טופל» על כרטיס «קבלה/זיכוי לבדיקה» מוריד אותו — והלקוח נשאר מושהה לתמיד, בשקט.

`CollectService._hold_customer_for_credit` משהה את הלקוח (`paused_reason='credit_review'`) ופותח כרטיס אחד לבעל
העסק; ההשהיה משתחררת רק ב-`resume_customer`. `owner_message_done` חוסם «טופל» כשיש השהיה פעילה מאחורי הכרטיס
(critic 177א — עצירת שחזור; critic 192 — השהיית bounce), אבל לא על `credit_review`. «טופל» (גם של עובד/ת) ⇒ הכרטיס
יורד, ההשהיה נשארת, אין תזכורות, והסנכרון הבא לא פותח כרטיס חדש (המפתח `credit:{cid}:{docs}` כבר קיים) ⇒ חוב
שאף אחד לא מכריע עליו ולא נגבה לעולם, בלי שום דבר ב«דורש טיפול». מצופה: כמו 192 — כל עוד הלקוח מושהה
`credit_review` הכרטיס נשאר (או «טופל» = חידוש/הכרעה מפורשת).
"""
from __future__ import annotations

from tests.test_credit_netting_and_plan_total import _admin, _doc, _svc


def test_done_on_credit_review_card_does_not_leave_silent_pause(clock):
    svc, mock = _svc(clock, [_doc(1)])
    _admin(mock, "/_mock/documents/doc1/credit", {"amount": 300, "link": False})
    svc.sync()
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    assert svc._customer_block(cid) == "credit_review"
    card = svc.db.one("SELECT id FROM messages WHERE intent='credit_review'")["id"]

    svc.owner_message_done(card, actor="owner")
    svc.sync()

    still_paused = svc._customer_block(cid) == "credit_review"
    card_open = svc.db.one("SELECT 1 FROM messages WHERE intent='credit_review' AND needs_owner=1")
    assert not still_paused or card_open, \
        "הלקוח מושהה לבדיקת זיכוי בלי שום כרטיס פתוח — חוב שלא נגבה ולא מוכרע"


def test_done_refused_with_reason_then_allowed_after_resume(clock):
    """מנהל 754: הסירוב מוסבר ונרשם; אחרי «חידוש» ללקוח «טופל» עובר."""
    svc, mock = _svc(clock, [_doc(1)])
    _admin(mock, "/_mock/documents/doc1/credit", {"amount": 300, "link": False})
    svc.sync()
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    card = svc.db.one("SELECT id FROM messages WHERE intent='credit_review'")["id"]
    out = svc.owner_message_done(card, actor="user:7")
    assert out["done"] is False and out["credit_review"] is True and "חידוש" in out["reason"]
    assert svc.db.one("SELECT 1 FROM audit WHERE action='owner_message_done_refused'")
    svc.resume_customer(cid)
    if svc.db.one("SELECT 1 FROM messages WHERE id=? AND needs_owner=1", (card,)):
        assert svc.owner_message_done(card, actor="owner")["done"] is True
    assert svc._customer_block(cid) != "credit_review"
    assert not svc.db.one("SELECT 1 FROM messages WHERE intent='credit_review' AND needs_owner=1")


def test_orphan_credit_card_can_still_be_done(clock):
    """כרטיס זיכוי שלא שויך לאף לקוח (אין השהיה מאחוריו) נסגר ב«טופל» כמו קודם."""
    svc, _ = _svc(clock, [_doc(1)])
    svc.sync()
    svc._orphan_credit_alert({"docX": "credit_unlinked"})
    card = svc.db.one("SELECT id, customer_id FROM messages WHERE intent='credit_review' AND needs_owner=1")
    assert card and card["customer_id"] is None
    assert svc.owner_message_done(card["id"], actor="owner")["done"] is True
