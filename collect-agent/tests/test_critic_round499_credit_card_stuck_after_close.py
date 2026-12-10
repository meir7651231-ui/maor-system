"""מבקר 499 · HHHHHHHHHH: אחרי 754 כרטיס «קבלה/זיכוי לבדיקה» נתקע גם כשהחשבונית נסגרה — וההנחיה שהוא נותן לא עובדת.

754 (`CollectService.owner_message_done`) מסרב ל«טופל» על `credit_review`
 כל עוד `customers.paused_reason='credit_review'`,
ומסביר: «ואז חידוש בכרטיס הלקוח (**או סגרו את החשבונית אם שולמה**) — אחר כך אפשר לסמן טופל». אבל סגירת החשבונית
במקור + סנכרון לא משחררים את ההשהיה (`_hold_customer_for_credit` לא מנוקה ב-ingest/סגירה) ⇒ הכרטיס נשאר ב«דורש
טיפול» לתמיד, «טופל» ממשיך להחזיר את אותה הנחיה, ובעל העסק שעשה בדיוק מה שנאמר לו לא מצליח להוריד אותו (רק «חידוש»
ללקוח שאין לו חוב). מצופה: כשאין ללקוח חוב פתוח — ההשהיה credit_review משתחררת בסנכרון (או ש«טופל» מותר), כמו בהנחיה.
"""
from __future__ import annotations

import pytest

from tests.test_credit_netting_and_plan_total import _admin, _doc, _svc


@pytest.mark.xfail(strict=True, reason="HHHHHHHHHH: סגירת החשבונית לא משחררת את כרטיס/השהיית credit_review")
def test_credit_card_can_be_done_after_invoice_closed(clock):
    svc, mock = _svc(clock, [_doc(1)])
    _admin(mock, "/_mock/documents/doc1/credit", {"amount": 300, "link": False})
    svc.sync()
    card = svc.db.one("SELECT id FROM messages WHERE intent='credit_review'")["id"]
    assert svc.owner_message_done(card)["done"] is False          # 754: מסורב בזמן ההשהיה — תקין

    _admin(mock, "/_mock/documents/doc1/pay")                     # «סגרו את החשבונית אם שולמה»
    svc.sync()
    assert svc.db.one("SELECT status FROM invoices WHERE external_id='doc1'")["status"] == "closed"

    res = svc.owner_message_done(card)
    assert res["done"] is True, "החשבונית נסגרה כמו שההנחיה ביקשה — והכרטיס עדיין לא יורד"
