"""מבקר סבב 363: תקיפת מנהל 564 (ZZZ — מספרים מיוחדים) + מספר חשבונית באותיות גדולות.

נבדק [מאומת]:
  ✓ 564 ZZZ: «1-900-123-456», «1 900 123 456», «1.900.123.456», «1001 התקשר 1-800-800-800», «1001 צלצלו *6789»,
    «1001 טלפון 1700500500», «1001 call 1-800-123-456», «1001 חייגו 1 700 500 500» ⇒ לא מגיעים ללקוח;
    בשם — «דנה *6789», «דנה 1-900-123-456», «דנה חייגו 1700-500-500» ⇒ «שלום,».
    לגיטימי נשמר: «1900-2026», «INV-1700-12», «1800», «2026/1900».
    ℹ️ «*2026*» ⇒ מושמט (חסימת-שווא קלה); «1-9OO-123-456» (אות O) ⇒ עובר (לא ניתן לחיוג).
  ✓ «תודה ששילמת» אחרי סגירה — אין שליחה יזומה (ויש מסנן שחוסם «קיבלנו את התשלום» בתשובות הבוט).
  🟠 AAAA (קיים לפני 564) · app/service.py → build_messages + app/compliance.py (`\\b[A-Z]{4,}\\b` = «pressure»):
    מספר חשבונית עם קידומת של 4+ אותיות גדולות — פורמט נפוץ ב-ERP — ⇒ **אין תזכורת בכלל**
    (block_reason=compliance, 0 הודעות):
    «ORDER-12», «INVOICE-2026-1», «SALES-001», «PROJ-12», «DEMO-5», «TEST-1», «WORK-2026-3». (3 אותיות — «INV-12»,
    «REF-9», «TLV-2026» — תקין.) כמו GGG בשם הלקוח (542): השם/המספר של המקור לא אמור להפיל את כל התזכורת.
"""
from __future__ import annotations

import pytest

from tests.conftest import gi_doc


def _pv(svc, fake_gi, num):
    d = gi_doc(1)
    d["number"] = num
    fake_gi.docs[:] = [d]
    svc.sync()
    svc.plan()
    return svc.preview(svc.db.q("SELECT id FROM reminders")[0]["id"])


@pytest.mark.parametrize("num", ["1-900-123-456", "1 900 123 456", "1001 צלצלו *6789", "1001 call 1-800-123-456"])
def test_564_special_hidden(svc, fake_gi, num):
    sms = [m["body"] for m in _pv(svc, fake_gi, num)["messages"] if m["channel"] == "sms"][0]
    assert "חשבונית ע\"ס" in sms


@pytest.mark.parametrize("num", ["1900-2026", "INV-1700-12", "INV-12", "REF-9", "TLV-2026"])
def test_564_legit_kept(svc, fake_gi, num):
    pv = _pv(svc, fake_gi, num)
    assert pv["block_reason"] is None and any(f"חשבונית {num} " in m["body"] for m in pv["messages"])


@pytest.mark.xfail(strict=True, reason="AAAA: מספר חשבונית עם 4+ אותיות גדולות ⇒ אין תזכורת (compliance)")
@pytest.mark.parametrize("num", ["ORDER-12", "INVOICE-2026-1", "SALES-001", "PROJ-12", "WORK-2026-3"])
def test_uppercase_doc_number_not_blocking(svc, fake_gi, num):
    pv = _pv(svc, fake_gi, num)
    assert pv["block_reason"] != "compliance" and pv["messages"]
