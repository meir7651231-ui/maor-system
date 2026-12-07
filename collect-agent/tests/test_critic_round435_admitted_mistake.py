"""מבקר סבב 435 · בסיס `46d9784f`.

✓ אימות: SSSSSSS ✓ (גבי מנוע, `60f48d5c`) — «…עכשיו כי היא שגויה» ⇒ מחלוקת; בקרות סבב 434 («…עכשיו כי אין לי כסף»
⇒ cant_pay) עוברות. RRRRRRR — עדיין פתוח.
✓ תקיפת 60f48d5c: «…עכשיו כי לא קיבלתי את השירות» / «…המוצר הגיע שבור» / «…כי ביטלתי את ההזמנה» ⇒ מחלוקת (נכון).
✓ דומיין · מגבלת קצב של ספק: חשבונית ירוקה מחזירה 429 בחיפוש ⇒ `sync` נכשל בבטחה (GreenInvoiceError), החשבוניות
הפתוחות לא נסגרות ואין שינוי במצב (בקרה).

TTTTTTT 🟡 [בעלים: מנוע AI] · `app/conversation.py` → `RX[Intent.DISPUTE]` (המילים-שמבטלות-את-החרגת-העיתוי של
60f48d5c): הרשימה לא מבחינה בין סיבת מחלוקת לבין הודאה / עיתוי. «אני לא חייבת אותה עכשיו, **טעות שלי**, אשלם מחר»
(הלקוחה מודה בטעות שלה) ו«אני לא חייבת אותה עדיין, **לא נכון לשלם** לפני שמגיע המועד» (עיתוי) ⇒ dispute ⇒
`disputed=1`, `paused_reason='dispute'` — הגבייה נעצרת וההבטחה לא נרשמת. בלי «לא חייבת אותה עכשיו» אותן מילים ⇒
promise / unknown. הצעה: «טעות שלי» / «סליחה על הטעות» לא סיבת מחלוקת; «לא נכון» + שם-פועל («לשלם») — לא.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import httpx
import pytest

from app.conversation import detect

ADMITS = ["אני לא חייבת אותה עכשיו, טעות שלי, אשלם מחר",
          "אני לא חייבת אותה עדיין, לא נכון לשלם לפני שמגיע המועד"]


@pytest.mark.parametrize("text", ["אני לא חייבת אותה עכשיו כי לא קיבלתי את השירות",
                                  "אני לא חייבת אותה עכשיו, המוצר הגיע שבור",
                                  "אני לא חייבת אותה עכשיו כי ביטלתי את ההזמנה"])
def test_real_reason_still_dispute_control(text):
    assert "dispute" in [i.value for i in detect(text)]


@pytest.mark.xfail(strict=True, reason="TTTTTTT — הודאה בטעות / עיתוי מזוהים כמחלוקת")
@pytest.mark.parametrize("text", ADMITS)
def test_admitted_mistake_or_timing_not_dispute(text):
    assert "dispute" not in [i.value for i in detect(text)]


@pytest.mark.xfail(strict=True, reason="TTTTTTT — לקוחה שהודתה בטעות והבטיחה מסומנת במחלוקת")
def test_admitted_mistake_not_marked_disputed(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    svc.inbound("sms", "050-1234567", ADMITS[0])
    assert not svc.db.one("SELECT disputed FROM customers WHERE id=1")["disputed"]


def test_gi_rate_limit_fails_closed_control(svc, fake_gi):
    svc.sync()
    before = [tuple(r) for r in svc.db.q("SELECT number, status FROM invoices ORDER BY id")]

    def h(req):
        if req.url.path.endswith("/documents/search"):
            return httpx.Response(429, headers={"Retry-After": "30"})
        return fake_gi.handler(req)
    svc.gi._http = httpx.Client(base_url=svc.gi._http.base_url, transport=httpx.MockTransport(h), timeout=20)
    with pytest.raises(Exception, match="429"):
        svc.sync()
    assert [tuple(r) for r in svc.db.q("SELECT number, status FROM invoices ORDER BY id")] == before
