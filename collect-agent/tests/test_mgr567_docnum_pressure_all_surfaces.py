"""מבקר 364 + מנהל 567 · המשך AAAA/566: מספר חשבונית שהוא עצמו לחץ לא מגיע לחייב **בשום משטח**.

566 הסתיר מספר-לחץ («URGENT-12», «תביעה 5») רק ב-SMS/מייל (ניסיון-חוזר אחרי חסימה). נבדק [מאומת] לפני התיקון:
  🟠 עמוד התשלום `/p/` הציג «חשבונית URGENT-12» (וגם ברשימת המאוחד), ותשובות השיחה (`_numbers`) ציטטו
     «בטח. נשלח לכם שוב את חשבונית URGENT-12…» — אותו מספר שהמסנן חוסם ב-SMS.
תיקון: `security.customer_doc_number` מריץ את מסנן הניסוח על «חשבונית <מספר>» — הפרה חדשה מעבר לבסיס ⇒ "".
  ℹ️ «FINAL-NOTICE-3» / «LEGAL-7» עוברים גם ב-SMS (`final\\s+notice` דורש רווח) — עקבי בין המשטחים, לא נחסם כאן.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.conversation import _numbers
from app.main import landing_page
from app.security import clean_doc_number, customer_doc_number
from tests.conftest import gi_doc

FLAGGED = ["URGENT-12", "PAYNOW-3", "תביעה 5", "דחוף 12", "OVERDUE-2", "מבצע 3", "URGЕNT-1"]
LEGIT = ["1001", "ORDER-12", "INVOICE-2026-1", "SALES-001", "INV-12", "REF-9", "2026/0012", "FINAL-NOTICE-3"]


def _info(n, items=()):
    return dict(business="סטודיו", number=n, due="", open=True, code="abc", amount="100 ₪", total="200 ₪",
                pay_url="", pay_shared=False, opted_out=False, invoices=list(items))


@pytest.mark.parametrize("n", FLAGGED)
def test_flagged_hidden_everywhere(n):
    assert customer_doc_number(n) == ""
    assert clean_doc_number(n) == n                       # המפתח ב-DB ביט-זהה
    assert _numbers(SimpleNamespace(invoices=[SimpleNamespace(number=n)])) == ""
    html = landing_page(_info(n))
    assert n not in html and "(ללא מספר)" in html


@pytest.mark.parametrize("n", LEGIT)
def test_legit_shown_everywhere(n):
    assert customer_doc_number(n) == n
    assert _numbers(SimpleNamespace(invoices=[SimpleNamespace(number=n)])) == f"חשבונית {n}"
    assert f"חשבונית {n}" in landing_page(_info(n)).replace("&#x27;", "'")


def test_landing_multi_list_hides_flagged():
    items = [dict(number="URGENT-12", amount="100 ₪", due="", code="a1", can_pay=False),
             dict(number="1002", amount="100 ₪", due="", code="a2", can_pay=False)]
    html = landing_page(_info("URGENT-12", items))
    assert "URGENT-12" not in html and "חשבונית 1002" in html


def test_conversation_mixed_keeps_legit():
    ctx = SimpleNamespace(invoices=[SimpleNamespace(number="URGENT-12"), SimpleNamespace(number="1002")])
    assert _numbers(ctx) == "חשבונית 1002"


def test_sms_still_sent_name_kept(svc, fake_gi):
    d = gi_doc(1, client_id="cl1", name="דנה כהן")
    d["number"] = "URGENT-12"
    fake_gi.docs[:] = [d]
    svc.sync()
    svc.plan()
    pv = svc.preview(svc.db.q("SELECT id FROM reminders")[0]["id"])
    assert pv["block_reason"] is None and pv["messages"]
    assert all("URGENT-12" not in m["body"] for m in pv["messages"])
    assert "דנה" in [m["body"] for m in pv["messages"] if m["channel"] == "sms"][0]
