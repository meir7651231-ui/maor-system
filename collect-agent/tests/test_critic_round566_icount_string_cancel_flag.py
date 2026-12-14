"""מבקר סבב 566 (🟡, גבי חיבורים): `is_cancelled: "0"` (מחרוזת) מ-iCount ⇒ כל מסמך «מבוטל» ⇒ אף חוב לא נקלט, בשקט.

[מאומת] `icount.map_icount_doc`: `status = 4 if d.get("is_cancelled") else …` — אמת גולמית של Python. מחרוזת "0" /
"false" (צורה נפוצה ב-API של PHP; התיעוד במודול עצמו מסומן «לאמת») היא truthy ⇒ status=4 ⇒ `iter_open_invoices`
מדלג ⇒ סנכרון ראשון: {'open': 0, 'closed': 0}, אפס חשבוניות, בלי כרטיס ובלי שגיאה — בעל העסק רואה «אין חובות».
גם `get_document` עובר באותו מיפוי (סטטוס 4 לכל מסמך). מחבר EZcount באותו ריפו כבר
מטפל בדגלים כמחרוזות (`ezcount._flag`: True/1/"1"/"true" בלבד) — iCount לא.
מצופה: is_cancelled "0"/"false"/0 ⇒ לא מבוטל (status לפי `status`), כמו `_flag`; "1"/true ⇒ 4.
✓ נבדק בלי ממצא: is_cancelled False (בוליאני, כמו במוק) ⇒ 2 פתוחות; True ⇒ 4 (496).
רכיב: app/integrations/icount.py → `map_icount_doc` (`d.get("is_cancelled")` truthy).
"""
from __future__ import annotations

import httpx
import pytest

from app.icount_mock import ICountMock, demo_clients, demo_docs
from app.integrations.icount import ICountClient, map_icount_doc


def _sync(svc, flag):
    mock = ICountMock(api_token="T", docs=[dict(d, is_cancelled=flag) for d in demo_docs()],
                      clients=demo_clients())
    svc._sources["icount"] = ICountClient(api_token="T", transport=httpx.MockTransport(mock.handler))
    svc.update_settings({"source_system": "icount"})
    return svc.sync()["open"]


def test_control_bool_false_imports(svc):
    assert _sync(svc, False) == 2


def test_control_true_is_cancelled():
    assert map_icount_doc({"doctype": "invoice", "docnum": 1, "is_cancelled": True}).status == 4


@pytest.mark.xfail(strict=True, reason="OOOOOOOOOOOO: is_cancelled \"0\" (מחרוזת) ⇒ truthy ⇒ כל מסמך «מבוטל»")
@pytest.mark.parametrize("flag", ["0", "false"])
def test_string_false_flag_not_cancelled(svc, flag):
    d = {**demo_docs()[0], "is_cancelled": flag}
    assert map_icount_doc(d).status == 0
    assert _sync(svc, flag) == 2
