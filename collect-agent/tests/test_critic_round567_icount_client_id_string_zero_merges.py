"""מבקר סבב 567 (🔴, גבי חיבורים): iCount `client_id: "0"` (לקוח מזדמן, כמחרוזת) ⇒ כל הלקוחות האלה מתמזגים ללקוח אחד.

[מאומת] `icount.map_icount_doc`: `client_external_id = f"icount:{d['client_id']}" if d.get("client_id") else ""` —
אמת גולמית. מחרוזת "0" היא truthy ⇒ `icount:0` לכל מסמך של «לקוח מזדמן» ⇒ `customer_key` = מזהה הלקוח ⇒ נועה ואבי
(שמות, טלפונים ומיילים שונים במסמך) נקלטים ללקוח **אחד**: השם נדרס לאחרון, שתי החשבוניות על אותו customer_id ⇒
תזכורת מאוחדת חושפת חוב של אחד לשני (בדיוק מה שמבקר 2.0.2 / 26 נועדו למנוע). אותו דפוס כמו OOO (`is_cancelled`
כמחרוזת) — שדה אחר, נזק אחר (פרטיות). בלי מזהה (מספר 0 / ריק) ⇒ מייל/טלפון ⇒ נפרדים.
מצופה: client_id "0" / 0 / ריק ⇒ אין מזהה לקוח ⇒ זיהוי לפי מייל/טלפון ⇒ שני לקוחות.
✓ נבדק בלי ממצא: client_id 0 (מספר) ⇒ שני לקוחות נפרדים.
רכיב: app/integrations/icount.py → `map_icount_doc` (`if d.get("client_id")`). (גם `rivhit.map_rivhit_open_doc`:
`cid not in (None, "", 0)` — "0" עובר.)
"""
from __future__ import annotations

import httpx
import pytest

from app.icount_mock import ICountMock, demo_docs
from app.integrations.icount import ICountClient


def _customers(svc, cid):
    docs = demo_docs()
    docs[0].update(client_id=cid, client_mobile="050-0000011", client_email="noa@example.com")
    docs[1].update(client_id=cid, client_mobile="052-0000012", client_email="avi@example.com",
                   status=0, remainingsum=900.0)
    mock = ICountMock(api_token="T", docs=docs, clients={})
    svc._sources["icount"] = ICountClient(api_token="T", transport=httpx.MockTransport(mock.handler))
    svc.update_settings({"source_system": "icount"})
    assert svc.sync()["open"] == 2
    return len({r["customer_id"] for r in svc.db.q("SELECT customer_id FROM invoices "
                                                    "WHERE external_id LIKE 'icount:%'")})


def test_control_int_zero_keeps_two_customers(svc):
    assert _customers(svc, 0) == 2


# PPPPPPPPPPPP נסגר (גבי backend 14.12): `base.ext_id` — "0"/0/ריק ⇒ אין מזהה לקוח
def test_string_zero_client_id_keeps_two_customers(svc):
    assert _customers(svc, "0") == 2


# ---- גבי backend 14.12: מזהה לקוח «אפס» בכל צורה = אין מזהה (iCount + Rivhit) ----

@pytest.mark.parametrize("v", [None, "", " ", 0, "0", "0.0", " 0 ", "null", "None", False])
def test_ext_id_empty_forms(v):
    from app.integrations.base import ext_id
    assert ext_id(v) == ""


@pytest.mark.parametrize(("v", "out"), [(17, "17"), ("17", "17"), (" 42 ", "42"), ("00012", "00012")])
def test_ext_id_real_ids(v, out):
    from app.integrations.base import ext_id
    assert ext_id(v) == out


@pytest.mark.parametrize("cid", ["0", 0, "", None])
def test_icount_map_no_client_ext_for_zero(cid):
    from app.integrations.icount import map_icount_doc
    d = dict(demo_docs()[0], client_id=cid)
    assert map_icount_doc(d).client_external_id == ""


@pytest.mark.parametrize("cid", ["0", 0, " "])
def test_rivhit_map_no_client_ext_for_zero(cid):
    from app.integrations.rivhit import map_rivhit_open_doc
    inv = map_rivhit_open_doc({"customer_id": cid, "document_type": 1, "document_number": 5, "balance": 100})
    assert inv.client_external_id == ""
    assert map_rivhit_open_doc({"customer_id": "17", "document_type": 1, "document_number": 5,
                                "balance": 100}).client_external_id == "rivhit:17"
