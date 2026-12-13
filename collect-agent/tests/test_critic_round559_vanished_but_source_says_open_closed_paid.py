"""מבקר סבב 559 (🟡, גבי חיבורים): חשבונית שנעדרה מחיפוש הפתוחות נסגרת כ«שולמה» גם כשהמקור עצמו עונה שהיא פתוחה.

[מאומת] בסנכרון מלא, כל פתוחה שלא חזרה בחיפוש (`gone`) נסגרת. מנהל 496 הוסיף לכל נעלמת שאילתת `get_document`
(`_cancelled_at_source`) — אבל רק כדי לזהות ביטול (3/4). כשהמסמך חוזר עם status=0 (עדיין פתוח — החיפוש פשוט
החסיר אותו: עמוד חסר, עקביות-מאוחרת אצל הספק, סינון) — הראיה ביד, ובכל זאת הלולאה ב-`_ingest_rows` סוגרת אותה
עם close_reason=None ⇒ «נגבה» 1,200 ₪, התזכורות מבוטלות. סף ההיעלמות ההמונית (416) לא תופס חיסור של אחת מעשר.
בסנכרון הבא היא חוזרת ⇒ כרטיס api_reopened לבעל העסק — רעש שנוצר מסגירה שהמקור עצמו סתר.
מצופה: נעלמת שה-get_document שלה מחזיר סטטוס פתוח ⇒ לא נסגרת (נשארת פתוחה / נספרת «לא הופיעה»).
✓ נבדק בלי ממצא: נעלמת שה-get_document מחזיר לה status=1 (שולמה) ⇒ נסגרת ונספרת; סטטוס 4 ⇒ cancelled (496).
רכיב: app/service.py → `_ingest_rows` (לולאת הסגירה על `gone`) ; `_cancelled_at_source` (מתעלם מ-status פתוח).
"""
from __future__ import annotations

import httpx
import pytest

from tests.conftest import gi_doc


def _vanish_doc1(svc, fake_gi, status):
    fake_gi.docs[:] = [gi_doc(i, phone=f"050-{1000000 + i}", name=f"לקוח {i}") for i in range(1, 11)]
    fake_gi.page_size = 500
    svc.sync()
    fake_gi.docs[0]["status"] = status
    orig = fake_gi.handler

    def hide(req):
        r = orig(req)
        if req.url.path.endswith("/documents/search"):
            d = r.json()
            d["items"] = [x for x in d["items"] if x["id"] != "doc1"]
            d["total"] = len(d["items"])
            return httpx.Response(200, json=d)
        return r

    svc.gi._http._transport.handler = hide
    rc = fake_gi.refresh_calls
    svc.sync()
    row = svc.db.one("SELECT status, close_reason FROM invoices WHERE external_id LIKE '%doc1'")
    return row["status"], fake_gi.refresh_calls - rc, svc.dashboard()["totals"]["collected_agorot"]


def test_control_vanished_paid_is_counted(svc, fake_gi):
    assert _vanish_doc1(svc, fake_gi, 1) == ("closed", 1, 120000)


@pytest.mark.xfail(strict=True, reason="IIIIIIIIIIII: get_document אומר «פתוחה» ⇒ נסגרת כשולמה בכל זאת")
def test_vanished_but_source_open_stays_open(svc, fake_gi):
    status, asked, collected = _vanish_doc1(svc, fake_gi, 0)
    assert asked == 1   # המקור נשאל — והשיב status=0
    assert status == "open" and collected == 0
