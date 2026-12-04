"""מבקר סבב 402 (RRRRR 🟡): `app/service.py` → `set_hold` / `_hold_pending_drafts` (מנהל 359) + `resume_customer`.
סימון ר-6 (קטין / פטירה / חדלות פירעון) עוצר טיוטות תשובה ממתינות ⇒ `superseded` (`system:owner_hold`) — נכון.
אבל «חידוש» (כולל ביטול סימון שנעשה בטעות) לא מחזיר אותן ולא אומר עליהן כלום ⇒ לקוח ששאל «איך אפשר לשלם?» לא
יקבל תשובה לעולם, והטיוטה לא בתור ולא בכרטיס. דפוס 2 («מצב תלוי אחרי מעבר») בכיוון ההפוך — ביטול שלא משחזר.
הצעה: ב-`resume_customer` — טיוטות `system:owner_hold` שנעצרו בהשהיה הזו ⇒ חזרה ל-`pending_approval` (ממילא דורשות
אישור; כך בעל העסק מכריע), או לפחות כרטיס «N תשובות נעצרו בזמן ההשהיה — לבדוק». + audit."""
from dataclasses import replace
from datetime import timedelta

import pytest


@pytest.fixture
def held_then_resumed(svc, fake_gi, clock):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.inbound("sms", c["phone"], "איך אפשר לשלם?")
    did = next(d["id"] for d in svc.inbox.drafts() if d["customer_id"] == c["id"] and d["intent"] == "how_to_pay")
    svc.set_hold(c["id"], "deceased")
    assert svc.db.one("SELECT decided_by FROM drafts WHERE id=?", (did,))["decided_by"] == "system:owner_hold"  # בקרה
    svc.resume_customer(c["id"])
    return c, did


def test_hold_still_stops_reply_control(svc, held_then_resumed):
    """בקרה (359 מחזיק): בזמן ההשהיה הטיוטה לא בתור."""
    _, did = held_then_resumed
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] != "approved"


@pytest.mark.xfail(strict=True, reason="RRRRR: תשובה שנעצרה בהשהיה נעלמת בשקט אחרי «חידוש»")
def test_resume_surfaces_reply_stopped_by_hold(svc, held_then_resumed, clock):
    c, did = held_then_resumed
    clock.now += timedelta(days=1)
    svc.plan()
    in_queue = did in [d["id"] for d in svc.inbox.drafts()]
    card = svc.db.one("SELECT 1 FROM messages WHERE customer_id=? AND needs_owner=1 AND direction='system'",
                      (c["id"],))
    assert in_queue or card, "השאלה של הלקוח לא בתור ולא בכרטיס"
