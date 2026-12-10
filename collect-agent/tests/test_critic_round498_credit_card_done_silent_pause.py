"""מבקר 498 · GGGGGGGGGG: «טופל» על כרטיס «קבלה/זיכוי לבדיקה» מוריד אותו — והלקוח נשאר מושהה לתמיד, בשקט.

`CollectService._hold_customer_for_credit` משהה את הלקוח (`paused_reason='credit_review'`) ופותח כרטיס אחד לבעל
העסק; ההשהיה משתחררת רק ב-`resume_customer`. `owner_message_done` חוסם «טופל» כשיש השהיה פעילה מאחורי הכרטיס
(critic 177א — עצירת שחזור; critic 192 — השהיית bounce), אבל לא על `credit_review`. «טופל» (גם של עובד/ת) ⇒ הכרטיס
יורד, ההשהיה נשארת, אין תזכורות, והסנכרון הבא לא פותח כרטיס חדש (המפתח `credit:{cid}:{docs}` כבר קיים) ⇒ חוב
שאף אחד לא מכריע עליו ולא נגבה לעולם, בלי שום דבר ב«דורש טיפול». מצופה: כמו 192 — כל עוד הלקוח מושהה
`credit_review` הכרטיס נשאר (או «טופל» = חידוש/הכרעה מפורשת).
"""
from __future__ import annotations

import pytest

from tests.test_credit_netting_and_plan_total import _admin, _doc, _svc


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGG: «טופל» על credit_review משאיר השהיה שקטה לתמיד")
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
