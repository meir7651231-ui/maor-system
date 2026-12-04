"""מבקר סבב 398 (MMMMM 🟡): `app/service.py` → `_purge_rows` (התממה אחרי שמירה) מרוקן טיוטות פתוחות
(`body=''`, `to_addr/owner_summary/owner_actions=NULL`) אבל **לא משנה את הסטטוס** ⇒ טיוטה שהמתינה (למשל
`callback` מבקשת «תתקשרו אליי») נשארת בתור בעל העסק ככרטיס רפאים: בלי שם, בלי תוכן, בלי כתובת — ו«אישור» עובר
(status=approved) ⇒ `flush` לא שולח ולא מנקה ⇒ תקועה `approved` לנצח. (שיחה: offered_plan=NULL אבל state נשאר.)
הצעה: בהתממה — טיוטות ב-pending_approval/needs_owner/approved ⇒ סטטוס סופי (purged/superseded) + audit; approve על
טיוטה מותממת ⇒ ValueError."""
from dataclasses import replace
from datetime import timedelta

import pytest


@pytest.fixture
def purged(svc, fake_gi, clock):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.inbound("sms", c["phone"], "יש לי שאלה לגבי החשבונית, תתקשרו אליי בבקשה")
    did = next(d["id"] for d in svc.inbox.drafts() if d["customer_id"] == c["id"])
    for i in svc.db.q("SELECT id FROM invoices WHERE customer_id=? AND status='open'", (c["id"],)):
        svc.mark_paid_outside(i["id"])
    clock.now += timedelta(days=100)
    assert svc.purge_closed()["customers"] >= 1
    assert svc.db.one("SELECT phone FROM customers WHERE id=?", (c["id"],))["phone"] is None   # בקרה: הותמם
    return c, did


@pytest.mark.xfail(strict=True, reason="MMMMM: טיוטה של לקוח מותמם נשארת בתור ככרטיס ריק")
def test_purged_draft_leaves_queue(svc, purged):
    c, did = purged
    assert did not in [d["id"] for d in svc.inbox.drafts()]


@pytest.mark.xfail(strict=True, reason="MMMMM: אישור טיוטה מותממת עובר ונתקע approved")
def test_purged_draft_not_approvable(svc, purged):
    _, did = purged
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(did)
