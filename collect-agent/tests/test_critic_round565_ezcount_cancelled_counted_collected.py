"""מבקר סבב 565 (🟡, גבי חיבורים): מסמך EZcount שבוטל במקור נספר «נגבה» — המחבר ממפה ביטול לסטטוס 1 («שולם»).

[מאומת] מנהל 496 (מבקר 310 R): נעלמת מהסנכרון ⇒ `_cancelled_at_source` שואל `get_document`; סטטוס ב-
`CANCELLED_STATUSES` (3/4) ⇒ `close_reason='cancelled'` ⇒ 0 ב«נגבה». חשבונית ירוקה מחזירה 3/4, ו-iCount ממפה
`is_cancelled ⇒ 4` (`icount.map_icount_doc`). אבל `ezcount.map_ezcount_doc` מקפל `is_cancelled` / `cancelled` /
status «cancelled» יחד עם «closed»/«paid» ל-`status=1 if closed` ⇒ ה-get_document של מסמך מבוטל עונה 1 ⇒ הסגירה
עם close_reason=None ⇒ «נגבה» 1,800 ₪ על מסמך שבוטל — R של 310 במחבר EZcount.
מצופה: ביטול ב-EZcount ⇒ סטטוס 4 (כמו iCount) ⇒ cancelled ⇒ 0 ב«נגבה»; «שולם» ⇒ נספר כמו היום.
✓ נבדק בלי ממצא: EZcount «שולם» (balance 0) ⇒ נסגרת ונספרת; iCount is_cancelled ⇒ 4.
רכיב: app/integrations/ezcount.py → `map_ezcount_doc` (`closed = _flag(d, "is_cancelled", "cancelled", …)` ⇒
`status=1`) ; app/service.py → `_cancelled_at_source` (מסתמך על 3/4).
"""
from __future__ import annotations

import httpx
import pytest

from app.ezcount_mock import EZcountMock, demo_docs
from app.integrations.ezcount import EZcountClient, map_ezcount_doc
from app.integrations.icount import map_icount_doc
from app.service import CANCELLED_STATUSES

KEY, DEV = "demo-ezcount-key", "dev@example.com"


def _ez(svc, act):
    mock = EZcountMock(api_key=KEY, developer_email=DEV, docs=demo_docs())
    svc._sources["ezcount"] = EZcountClient(api_key=KEY, developer_email=DEV,
                                            transport=httpx.MockTransport(mock.handler))
    svc.update_settings({"source_system": "ezcount"})
    svc.sync()
    getattr(mock, act)("ez-0001")
    svc.sync()
    row = svc.db.one("SELECT status, close_reason FROM invoices WHERE external_id='ezcount:ez-0001'")
    return row["status"], row["close_reason"], svc.dashboard()["totals"]["collected_agorot"]


def test_control_ezcount_paid_counted(svc):
    assert _ez(svc, "pay") == ("closed", None, 180000)


def test_control_icount_cancel_maps_to_4():
    assert map_icount_doc({"doctype": "invoice", "docnum": 1, "is_cancelled": True}).status in CANCELLED_STATUSES


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNN: EZcount is_cancelled ⇒ status 1 ⇒ נספר «נגבה»")
def test_ezcount_cancelled_not_collected(svc):
    assert map_ezcount_doc({**demo_docs()[0], "is_cancelled": True}).status in CANCELLED_STATUSES
    assert _ez(svc, "cancel") == ("closed", "cancelled", 0)
