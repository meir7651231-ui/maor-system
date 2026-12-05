"""כמה קריאות ל-API של morning גבי עושה בחודש — מדידה מול ה-mock (גבי מחקר, 5.12.2026).

רקע: בתנאי השימוש של morning (§15.4, נקרא 5.12.2026) יש מכסה חודשית לממשק ה-MCP/AI, ובדף
developers.morning.co מגבלת קריאות חודשית ל-MCP: Best 500 · Extra 2,500 · Prime 5,000. **מגבלה ל-REST
API (שגבי משתמש בו) לא פורסמה.** אם תחול גם על REST — עסק ב-Best עם 40 חשבוניות פתוחות עלול לחרוג.
הבדיקה מודדת את הנפח בפועל ונועלת את המספר ש-team/market.md §1.4ב מצהיר; שינוי בקוד שמגדיל
את הנפח מעבר להצהרה ⇒ נכשל, ומעדכנים את המחקר (ואת השאלה ל-morning ב-team/outreach-pack.md).
"""
from __future__ import annotations

import re
from datetime import timedelta
from pathlib import Path

import httpx

from app.config import load_settings
from app.db import DB
from app.greeninvoice import GreenInvoiceClient
from app.service import CollectService
from tests.conftest import SANDBOX, FakeGreenInvoice, gi_doc

MARKET = (Path(__file__).resolve().parents[1] / "team" / "market.md").read_text(encoding="utf-8")
OPEN = 40          # «לקוח טיפוסי» ב-market.md §4.1


def _month_calls(clock, open_n: int = OPEN) -> tuple[int, int, dict[str, int]]:
    docs = [gi_doc(i, phone=f"050-{1000000 + i:07d}", client_id=f"cl{i}") for i in range(1, open_n + 1)]
    fake = FakeGreenInvoice(docs, page_size=50)
    calls: dict[str, int] = {}

    def counting(req: httpx.Request) -> httpx.Response:
        key = req.url.path.split("/api/v1/")[-1].split("/")[0]
        calls[key] = calls.get(key, 0) + 1
        return fake.handler(req)

    gi = GreenInvoiceClient(SANDBOX, "test-id", "test-secret", transport=httpx.MockTransport(counting))
    s = load_settings({"BUSINESS_NAME": "סטודיו מאיר", "SMS_SENDER_ID": "StudioMeir",
                       "PUBLIC_BASE_URL": "https://gabi.example", "SMS_WEBHOOK_KEY": "whk-test",
                       "EMAIL_REPLY_TO": "owner@studio.example", "EMAIL_WEBHOOK_KEY": "ewk-test",
                       "PAYMENT_LINK": "https://www.greeninvoice.co.il/pay/studio",
                       "REAL_DATA_ALLOWED": "1"})
    svc = CollectService(s, DB(":memory:"), gi=gi, clock=clock)
    sent = 0
    for _ in range(30):                      # חודש: סנכרון יומי ⇒ תכנון ⇒ אישור הכול ⇒ שליחה
        svc.sync()
        for rid in svc.plan():
            try:
                svc.approve(rid, confirm_open=True)
            except Exception:  # noqa: BLE001, S112 — חסימה עניינית (למשל שעות) אינה חלק מהמדידה
                continue
        sent += len(svc.dispatch())
        clock.now += timedelta(days=1)
    return sum(calls.values()), sent, calls


def test_monthly_api_calls_within_market_estimate(clock):
    m = re.search(r"api-calls-estimate: open=(\d+) max_calls_per_month=(\d+)", MARKET)
    assert m, "חסר סימון api-calls-estimate ב-market.md §1.4ב"
    assert int(m.group(1)) == OPEN
    n, sent, by_path = _month_calls(clock)
    print(f"\nAPI calls/month={n} reminders_sent={sent} by_path={by_path}")
    assert sent >= OPEN, f"רק {sent} תזכורות נשלחו — המדידה לא משקפת חודש עבודה אמיתי"
    assert n <= int(m.group(2)), f"{n} קריאות בחודש > {m.group(2)} שב-market.md — לעדכן את המחקר"
    assert n > 30, "המדידה לא רצה (פחות מסנכרון אחד ביום)"
