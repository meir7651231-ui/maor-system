"""מבקר סבב 403 (SSSSS 🟠): `app/inbox.py` → `approve_draft` (+ יצירת הטיוטה ב-`handle_inbound` תחת השהיה קשה).
מנהל 359 (מבקר 205🔴): סימון ר-6 (קטין / פטירה / חדלות פירעון) עוצר טיוטות ממתינות ⇒ «אפשר לשלם בקישור…» לא יוצא
למשפחת נפטר/ת, לקטין/ה, למי שבהליך; `approve_draft` על טיוטה כזו ⇒ ValueError עם הסבר («חידוש» קודם).
אבל טיוטה שנוצרת **אחרי** הסימון (הלקוח כתב «איך אפשר לשלם?» בזמן ההשהיה) נוצרת `pending_approval` עם קישור תשלום,
בלי תג ובלי מילה על הסימון בסיכום (`owner_summary` = «נשלח קישור תשלום») — ו«אישור» שולח מיד. ההגנה של 359 תלויה
בתזמון בלבד: אותה תשובה לאותו קטין נחסמת אם נוסחה דקה לפני הסימון ויוצאת אם נוסחה דקה אחריו.
הצעה: תחת השהיית בעלים (OWNER_HOLDS) — טיוטות גבייה (how_to_pay / plan / קישור תשלום) נוצרות needs_owner עם תג
הסימון, ו-`approve_draft` דוחה כמו ב-359 (או דורש אישור מפורש שמציין את הסימון). בקרה: טיוטה מלפני הסימון חסומה."""
from dataclasses import replace
from datetime import timedelta

import pytest


@pytest.fixture
def cust(svc, fake_gi):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    return c


def _how_to_pay(svc, cid):
    return next(d["id"] for d in svc.inbox.drafts() if d["customer_id"] == cid and d["intent"] == "how_to_pay")


def test_draft_before_mark_blocked_control(svc, cust):
    """בקרה (359 מחזיק): נוסחה לפני הסימון ⇒ האישור נדחה עם הסבר."""
    svc.inbound("sms", cust["phone"], "איך אפשר לשלם?")
    did = _how_to_pay(svc, cust["id"])
    svc.set_hold(cust["id"], "minor")
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(did)


@pytest.mark.parametrize("reason", ["minor", "deceased", "insolvency"])
@pytest.mark.xfail(strict=True, reason="SSSSS: טיוטת קישור תשלום שנוצרה אחרי סימון ר-6 נשלחת באישור רגיל")
def test_draft_after_mark_not_sent_blindly(svc, cust, reason):
    svc.set_hold(cust["id"], reason)
    svc.inbound("sms", cust["phone"], "איך אפשר לשלם?")
    did = _how_to_pay(svc, cust["id"])
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(did)
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] not in (
        "approved", "sending", "sent", "sent_dry_run")
