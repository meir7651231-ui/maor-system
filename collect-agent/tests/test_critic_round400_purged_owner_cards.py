"""מבקר סבב 400 (OOOOO 🟡): `app/service.py` → `_purge_rows` / `_close_purged_drafts` (מנהל 614).
614 סוגר טיוטות של לקוח מותמם (superseded + שיחה ⇒ idle) — אבל **כרטיסי ההודעות** שלו (`messages.needs_owner=1`,
callback/legal/dispute) נשארים פתוחים אחרי ההתממה עם `body=''` ⇒ «דורש טיפול שלך» (`/owner/inbox`) ומונה
תדרוך הבוקר מציגים כרטיסים ריקים: בלי שם, בלי טלפון, בלי תוכן — בעל העסק לא יכול לעשות איתם דבר.
דווקא הכרטיסים הדחופים (שדחו את ההתממה עד תקרת 180 יום, 158א) מגיעים לשם ריקים בסוף.
אותו דפוס «תיקון חלקי» כמו 607→KKKKK ו-204→LLLLL: 614 טיפל בטיוטות ולא במה שיושב לצידן.
הצעה: בהתממה — needs_owner=0 לכרטיסי הלקוח (או גוף קריא «פרטי הלקוח נמחקו בתום תקופת השמירה») + audit."""
from dataclasses import replace
from datetime import timedelta

import pytest


@pytest.fixture
def purged_with_cards(svc, fake_gi, clock):
    svc.sync()
    c = svc.db.one("SELECT * FROM customers WHERE phone LIKE '05%' AND opted_out=0 ORDER BY id")
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    for txt in ("יש לי שאלה לגבי החשבונית, תתקשרו אליי בבקשה", "אני רוצה לדבר עם עורך דין",
                "החשבונית שגויה אני לא חייב כלום"):
        svc.inbound("sms", c["phone"], txt)
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE customer_id=? AND needs_owner=1",
                      (c["id"],))["n"] == 3   # בקרה: שלושה כרטיסים פתוחים
    for i in svc.db.q("SELECT id FROM invoices WHERE customer_id=? AND status='open'", (c["id"],)):
        svc.mark_paid_outside(i["id"])
    clock.now += timedelta(days=100)
    svc.purge_closed()   # כרטיס דחוף פתוח ⇒ נדחה (158א)
    clock.now += timedelta(days=100)
    svc.purge_closed()   # מעבר לתקרת 180 יום ⇒ מותמם
    assert svc.db.one("SELECT phone, purged_at FROM customers WHERE id=?", (c["id"],))["purged_at"]
    return c


def test_purged_customer_drafts_closed_control(svc, purged_with_cards):
    """בקרה (614 מחזיק): הטיוטות של המותמם כבר לא בתור."""
    c = purged_with_cards
    assert not [d for d in svc.inbox.drafts() if d["customer_id"] == c["id"]]


@pytest.mark.xfail(strict=True, reason="OOOOO: כרטיסי needs_owner של לקוח מותמם נשארים ריקים בדורש-טיפול")
def test_purged_customer_owner_cards_not_empty_ghosts(svc, purged_with_cards):
    c = purged_with_cards
    ghosts = svc.db.q("SELECT id, intent FROM messages WHERE customer_id=? AND needs_owner=1 AND body=''",
                      (c["id"],))
    assert not ghosts, [dict(g) for g in ghosts]
