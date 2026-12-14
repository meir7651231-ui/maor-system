"""מבקר סבב 561 (🔴, גבי חיבורים): זיכוי לא-משויך של יוסי משהה את דנה (אותו טלפון) — ויוסי ממשיך לקבל תזכורות.

[מאומת] 2.16: זיכוי שלא ניתן לשייך ⇒ `_hold_for_credit_review` משהה את **הלקוח של הזיכוי** (credit_review) כדי
לא לדרוש סכום שגוי. הלקוח נמצא לפי `customer_key(doc)` — המפתח הגולמי (מזהה ⇒ מייל ⇒ טלפון). אבל הקליטה עצמה
משתמשת ב-`_customer_key_db` (מבקר 26 · 2.11): בלי מזהה לקוח, שני אנשים שונים עם אותו טלפון מקבלים מפתחות נפרדים —
דנה = `phone:9725…`, יוסי = `phone:9725…|name:יוסי לוי`. זיכוי 300 ₪ של יוסי (בלי קישור, בלי מזהה לקוח) ממופה
ל-`phone:9725…` ⇒ **דנה** מושהית, הכרטיס לבעל העסק אומר «לדנה כהן יש זיכוי», ויוסי — בעל הזיכוי — לא מושהה ומקבל
תזכורת על מלוא 1,200 ₪. בדיוק ההטעיה ש-2.16 נועד למנוע, ועוד השהיה של אדם אחר.
מצופה: הזיכוי משויך באותו מפתח של הקליטה (`_customer_key_db`) ⇒ יוסי מושהה, דנה לא.
✓ נבדק בלי ממצא: כשלכל אחד מייל משלו — הזיכוי בלי מייל לא נשייך לאף אחד ⇒ התראה כללית (orphan), בלי השהיה שגויה.
רכיב: app/service.py → `_hold_for_credit_review` (`self.customer_key(doc)` במקום `_customer_key_db`).
"""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc


def _noid(d):
    d["client"].pop("id")
    d["client"].pop("emails")
    return d


def _paused(svc, fake):
    svc.sync()
    fake.docs.append({"id": "cr1", "number": "9001", "type": 330, "status": 0, "amount": "300.00",
                      "currency": "ILS", "documentDate": "2026-11-08",
                      "client": {"name": "יוסי לוי", "phone": "050-1234567"}})
    out = svc.sync()
    rows = svc.db.q("SELECT name, paused_reason FROM customers")
    return out, {r["name"]: r["paused_reason"] for r in rows}


@pytest.fixture
def shared(fake_gi):
    fake_gi.docs[:] = [_noid(gi_doc(1, name="דנה כהן")), _noid(gi_doc(2, name="יוסי לוי"))]
    return fake_gi


def test_control_two_customers_split_by_name(svc, shared):
    svc.sync()
    keys = sorted(r["external_id"] for r in svc.db.q("SELECT external_id FROM customers"))
    assert len(keys) == 2 and keys[1].startswith(keys[0] + "|name:")


def test_credit_review_holds_the_credit_owner(svc, shared):
    out, paused = _paused(svc, shared)
    assert out.get("review") == 1
    assert paused == {"דנה כהן": None, "יוסי לוי": "credit_review"}


def test_credit_for_unknown_name_on_shared_phone_holds_nobody(svc, shared):
    """גבי backend 14.12: זיכוי בשם שאין לו לקוח באותו טלפון ⇒ לא משהים את דנה/יוסי (לא מנחשים) ⇒ התראה כללית."""
    svc.sync()
    shared.docs.append({"id": "cr2", "number": "9002", "type": 330, "status": 0, "amount": "300.00",
                        "currency": "ILS", "documentDate": "2026-11-08",
                        "client": {"name": "רינה אחרת", "phone": "050-1234567"}})
    svc.sync()
    assert all(r["paused_reason"] is None for r in svc.db.q("SELECT paused_reason FROM customers"))
    assert svc.db.one("SELECT 1 FROM messages WHERE intent=? AND customer_id IS NULL", (svc.CREDIT_REVIEW,)) \
        or svc.db.one("SELECT 1 FROM messages WHERE needs_owner=1 AND body LIKE '%זיכוי%'")
