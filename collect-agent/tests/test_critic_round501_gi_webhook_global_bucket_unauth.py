"""מבקר 501 · IIIIIIIIII: ניחושי מפתח ל-webhook של חשבונית ירוקה מרוקנים את הדלי הגלובלי ⇒ ה-webhook האמיתי מקבל 429.

`main.rate_limit` צורך את `gi_webhook_global` (Rule(6, 60), מפתח `"*"` לכל העולם) **לפני** שבודקים את המפתח, לכל
קריאה ל-`/webhooks/greeninvoice` ו-`/webhooks/source/*` — גם קריאה עם `?k=` שגוי שתיענה 403. הדלי הפר-IP של ניחושים
(`webhook`, 120/דקה) לא עוצר את זה. כל אחד שמכיר את הנתיב (לא סוד) שולח 6 בקשות בדקה מכתובת אחת ⇒ כל webhook
אמיתי של morning (קבלה נוצרה = שולם) נדחה ב-429 בלי סוף ⇒ אין סנכרון מיידי, והלקוח ששילם ממשיך לקבל תזכורות עד
הסבב הבא. ה-webhook המאומת כבר מוגן ממזמוז ע״י המיזוג של 751. מצופה: הדלי הגלובלי נצרך רק כש-`_webhook_key_ok`.
"""
from __future__ import annotations

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import OWNER_TOKEN


@pytest.mark.xfail(strict=True, reason="IIIIIIIIII: קריאות עם מפתח שגוי צורכות את gi_webhook_global")
def test_wrong_key_calls_do_not_starve_real_webhook(svc, monkeypatch):
    svc.s = replace(svc.s, gi_webhook_key="gwk-real")
    monkeypatch.setattr(svc, "sync", lambda *a, **k: {"open": 0, "closed": 0})
    c = TestClient(create_app(svc, owner_token=OWNER_TOKEN))

    for _ in range(6):                                   # תוקף בלי המפתח — 403 כל פעם
        assert c.post("/webhooks/greeninvoice?k=guess", json={"id": "x"}).status_code == 403

    r = c.post("/webhooks/greeninvoice?k=gwk-real", json={"id": "doc-1"})
    assert r.status_code == 200, f"ה-webhook האמיתי נחסם ({r.status_code}) אחרי 6 ניחושים של מישהו אחר"
