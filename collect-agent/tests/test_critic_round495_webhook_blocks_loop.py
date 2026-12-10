"""מבקר 495 · DDDDDDDDDD: webhook של חשבונית ירוקה מריץ סנכרון מלא (רשת, חוסם) על ה-event loop ⇒ כל השרת קופא.

`main.gi_webhook` (וגם `source_webhook`) מוגדרים `async def` כדי לקרוא את הגוף, ואז קוראים ל-`svc.sync()` —
פונקציה סינכרונית שעושה קריאות httpx חוסמות לספק (כל העמודים של החשבוניות הפתוחות). בתוך `async def`
אין threadpool ⇒ הלולאה חסומה לכל משך הסנכרון: עמוד התשלום של הלקוח (/p/{code}), הכניסה, הדשבורד ו-/health
לא נענים. morning שולחת webhook לכל מסמך — בסוף חודש (מאות קבלות) ⇒ השרת לא זמין דקות ארוכות, וגם ה-healthcheck
של הפלטפורמה נכשל. `/sync` הרגיל (`def`) לא סובל מזה. מצופה: הסנכרון ב-threadpool (`run_in_threadpool`) או
מתוזמן ברקע, כך שבקשה אחרת נענית בזמן שהוא רץ.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import replace

import httpx
import pytest

from app.main import create_app
from tests.conftest import OWNER_TOKEN


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDD: svc.sync() חוסם את ה-event loop מתוך webhook async")
def test_other_requests_served_while_webhook_syncs(svc, monkeypatch):
    svc.s = replace(svc.s, gi_webhook_key="gwk-test")
    monkeypatch.setattr(svc, "sync", lambda *a, **k: (time.sleep(1.5), {"open": 0, "closed": 0})[1])
    app = create_app(svc, owner_token=OWNER_TOKEN)

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
            t0 = time.monotonic()
            hook = asyncio.create_task(c.post("/webhooks/greeninvoice?k=gwk-test", json={"id": "doc-1"}))
            await asyncio.sleep(0.1)          # בקשה אחרת מגיעה בזמן שה-webhook מסנכרן
            h = await c.get("/health")
            took = time.monotonic() - t0
            r = await hook
            assert r.status_code == 200, r.text
            return h.status_code, took

    status, took = asyncio.run(run())
    assert status == 200
    assert took < 0.8, f"/health נענה רק אחרי {took:.2f}s — הלולאה חסומה ע\"י הסנכרון"
