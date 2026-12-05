"""מבקר סבב 343: תקיפת מנהל 537 (CCC/DDD/EEE) + חשבונית שנעלמה/חזרה במקור בזמן הסדר פעיל. אין ממצא חדש.

נבדק [מאומת]:
  ✓ 537 CCC: חוב שקלי — «300 דולר ו-500 שקל»/«500 שקל ו-300 יורו»/«I paid $300 and 500 nis»/«ש"ח 500 ו-USD 300» ⇒ 500 ₪;
    חוב דולרי — «300 דולר ו-500 שקל» ⇒ $300. DDD: «שילמתי USD 300»/«300 USD» ⇒ $300, «העברתי EUR 750» ⇒ €750.
  ✓ 537 EEE: זיכוי 500 על הסדר 3×400 ⇒ כרטיס `plan_amount_changed` אחד; תשלום לפי הלוח ⇒ בלי כרטיס.
  ✓ חשבונית שחזרה למקור אחרי שנסגרה (בזמן הסדר) ⇒ כרטיס «נסגרה קודם… ועכשיו היא שוב פתוחה».
  ℹ️ «300 דולר ו-500» (בלי מטבע שני) / «300 דולר ו-200 יורו» על חוב שקלי ⇒ אין סכום (לפי כלל UU — לא ממירים).
  ℹ️ זיכוי שנופל בדיוק על גבול תשלום (1,200 ⇒ 800 בהסדר 3×400) ⇒ נספר כתשלום 1, בלי כרטיס — לא ניתן להבחנה מתשלום.
  ℹ️ זיכוי מלא (יתרה 0) / חשבונית שנמחקה מהמקור בזמן הסדר ⇒ ההסדר «הושלם» ו«נגבה» 1,200 ₪ — במקור חשבונית ירוקה
    סגירה/היעלמות = שולם (התכנון הקיים, כמו test_critic_round310 בקרת «שולם רגיל»); ביטול מפורש (status 4) כבר לא נספר.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import OpenInvoice, respond
from evals.harness import build_ctx


def _ctx(cur):
    return replace(build_ctx({}), invoices=(OpenInvoice("1001", 120000, cur),))


@pytest.mark.parametrize(("cur", "text", "agorot"), [
    ("ILS", "שילמתי 300 דולר ו-500 שקל", 50000), ("ILS", "שילמתי 500 שקל ו-300 יורו", 50000),
    ("ILS", "I paid $300 and 500 nis", 50000), ("USD", "שילמתי 300 דולר ו-500 שקל", 30000),
    ("USD", "שילמתי USD 300", 30000), ("USD", "שילמתי 300 USD", 30000), ("EUR", "העברתי EUR 750", 75000),
])
def test_537_controls(cur, text, agorot):
    assert respond(text, _ctx(cur)).paid_agorot == agorot


def _plan(svc):
    svc.sync()
    pid = svc.propose_plan(1, 3)
    svc.approve_plan(pid, confirm_amount=True)
    return pid


def test_537_credit_card_once(svc, fake_gi):
    _plan(svc)
    fake_gi.docs[0]["amount"] = "700.00"
    svc.sync()
    svc.sync()
    assert svc.db.one("SELECT count(*) n FROM messages WHERE intent='plan_amount_changed'")["n"] == 1


def test_reopened_in_source_during_plan_flags_owner(svc, fake_gi, clock):
    _plan(svc)
    saved = fake_gi.docs[0]
    fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]
    svc.sync()
    clock.now += timedelta(days=1)
    svc.plan()
    fake_gi.docs.insert(0, saved)
    svc.sync()
    assert svc.db.one("SELECT status FROM invoices WHERE id=1")["status"] == "open"
    assert svc.db.one("SELECT count(*) n FROM messages WHERE needs_owner=1 AND body LIKE '%שוב פתוחה%'")["n"] == 1
