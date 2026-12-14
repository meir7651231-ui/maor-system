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


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPPPP: client_id \"0\" ⇒ icount:0 ⇒ לקוחות שונים מתמזגים")
def test_string_zero_client_id_keeps_two_customers(svc):
    assert _customers(svc, "0") == 2
