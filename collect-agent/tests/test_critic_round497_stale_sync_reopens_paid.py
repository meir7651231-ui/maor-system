"""מבקר 497 · FFFFFFFFFF: תמונה ישנה מסנכרון מקביל פותחת מחדש חשבונית ששולמה (ומדווחת «נפתחה שוב» כוזב).

752 הוסיף ל-`CollectService.sync` מספור ריצות: ריצה שמשיכתה התחילה לפני ריצה שכבר נקלטה מסומנת
`sync_stale_snapshot` ונקלטת עם `full=False` — כלומר היא לא **סוגרת**. אבל היא עדיין קולטת את התמונה הישנה
(`ingest`), ושם מסמך שמופיע כפתוח בתמונה הישנה ונסגר בינתיים בסנכרון החדש **נפתח מחדש** (`api_invoice_reopened`).
תרחיש: webhook של morning על קבלה (סנכרון B, ב-threadpool) רץ בזמן ש-«סנכרון עכשיו» (A) כבר משך את הרשימה
לפני התשלום. B סוגר את 1001 כשולמה; A מסיים אחריו ופותח אותה שוב ⇒ הלקוח ששילם חוזר לתור התזכורות, ובעל העסק
מקבל כרטיס כוזב «נסגרה ועכשיו שוב פתוחה (למשל קבלה שבוטלה)». מצופה: ריצה ישנה (`stale`) לא משנה סטטוס של
חשבוניות שהריצה החדשה כבר קלטה — לא סוגרת וגם לא פותחת (או מדלגת על הקליטה כולה).
"""
from __future__ import annotations

import threading

import pytest


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFF: ריצה ישנה (stale) פותחת מחדש חשבונית ששולמה")
def test_stale_snapshot_does_not_reopen_paid_invoice(svc, fake_gi, monkeypatch):
    svc.sync()
    orig_adopt = svc.adopt_source_business_name
    box: dict = {}

    def adopt(*a, **k):                     # A כבר משך (1001 פתוחה); בינתיים הלקוח שילם ו-B מסנכרן
        if "b" not in box:
            box["b"] = t = threading.Thread(target=svc.sync)
            fake_gi.docs[:] = [d for d in fake_gi.docs if d["id"] != "doc1"]
            t.start()
            t.join(10)
            assert svc.db.one("SELECT status FROM invoices WHERE number='1001'")["status"] == "closed"
        return orig_adopt(*a, **k)

    monkeypatch.setattr(svc, "adopt_source_business_name", adopt)
    svc.sync()                              # A מסיים עם התמונה הישנה

    assert svc.db.one("SELECT status FROM invoices WHERE number='1001'")["status"] == "closed", \
        "חשבונית ששולמה נפתחה מחדש מתמונה ישנה של סנכרון מקביל"
    assert not svc.db.one("SELECT 1 FROM messages WHERE intent='api_reopened'"), \
        "כרטיס «נפתחה שוב» כוזב לבעל העסק"
