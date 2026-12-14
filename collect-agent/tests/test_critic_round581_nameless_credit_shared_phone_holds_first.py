"""מבקר סבב 581 · DDDDDDDDDDDDD 🟡 (גבי חיבורים) — תקיפת תיקון 561: זיכוי **בלי שם** בטלפון משותף משהה את דנה (ניחוש).

תיקון 561 (b252825b) — `_credit_customer_key`: בלי מזהה לקוח, זיכוי משויך לפי השם בתוך הקשר המשותף; שם שאין לו
לקוח ⇒ מפתח שאינו קיים ⇒ התראה כללית בלי השהיית אדם אחר («לא מנחשים»). אבל כשלזיכוי **אין שם בכלל**
(`if not name … return key`) ⇒ המפתח הגולמי `phone:…` ⇒ הלקוח הראשון שנקלט בטלפון הזה (דנה) מושהה «credit_review»,
ויוסי — שאולי הזיכוי שלו — ממשיך לקבל תזכורת על מלוא החוב. זה בדיוק הניחוש ש-561 סגר לשם זר, דרך שם ריק.
(מסמך זיכוי בלי שם לקוח: «לקוח מזדמן», ייצוא חלקי, זיכוי שהוקלד ידנית עם טלפון בלבד.)
ביקורת: שם זר («רינה אחרת») באותו טלפון ⇒ אף אחד לא מושהה (תיקון 561 עובד); טלפון של לקוח יחיד בלי שם ⇒ משויך אליו.
רכיב: app/service.py → `_credit_customer_key` (`if not name or …: return key` גם כשהקשר משותף לכמה לקוחות).
"""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc


def _noid(d):
    d["client"].pop("id")
    d["client"].pop("emails")
    return d


def _credit(svc, fake, name, docs):
    fake.docs[:] = docs
    svc.sync()
    fake.docs.append({"id": "cr9", "number": "9009", "type": 330, "status": 0, "amount": "300.00",
                      "currency": "ILS", "documentDate": "2026-11-08",
                      "client": {"name": name, "phone": "050-1234567"}})
    svc.sync()
    return {r["name"]: r["paused_reason"] for r in svc.db.q("SELECT name, paused_reason FROM customers")}


def _shared():
    return [_noid(gi_doc(1, name="דנה כהן")), _noid(gi_doc(2, name="יוסי לוי"))]


def test_control_foreign_name_holds_nobody(svc, fake_gi):
    assert _credit(svc, fake_gi, "רינה אחרת", _shared()) == {"דנה כהן": None, "יוסי לוי": None}


def test_control_single_customer_nameless_credit_held(svc, fake_gi):
    assert _credit(svc, fake_gi, "", [_noid(gi_doc(1, name="דנה כהן"))]) == {"דנה כהן": "credit_review"}


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDD: זיכוי בלי שם בטלפון משותף ⇒ דנה מושהית (ניחוש)")
def test_nameless_credit_on_shared_phone_holds_nobody(svc, fake_gi):
    paused = _credit(svc, fake_gi, "", _shared())
    assert paused == {"דנה כהן": None, "יוסי לוי": None}, paused
