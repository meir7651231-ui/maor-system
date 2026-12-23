"""פסיקה 23.12 §6 (legal-rulings-2026-12-23.md) — «העברתי לחשבון שגוי»: ההשהיה הקצרה מספיקה **בשני תנאי-חובה**,
ושניהם בצד הבקאנד: (1) כל תזכורת שנבנית אחרי הטענה יוצאת **רק באישור בעל העסק** (לא דרך dispatch בלי approve);
(2) הנוסח לא מאשים ולא דורש «לשלם שוב». הבדיקה הקיימת (test_legal_owner_product_items) נועלת רק את החלטת המנוע;
כאן — מקצה לקצה. ⚠ ממצא (גבי backend 23.12): הפסיקה מתארת «השהיה קצרה עד 15.11 ואחר כך התזכורות חוזרות», אבל
בפועל הלקוח מושהה `paid_claim` **בלי תאריך** — עד שבעל העסק מחדש (pause_until=15.11 בהחלטה לא נכתב ללקוח). זה מחמיר
מהנדרש (§6: «אין חובה להשהות עד הכרעה» — מותר). נעול: אין תזכורת לפני חידוש; אחרי חידוש — רק באישור.
"""
import re
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import AUTH, OWNER_TOKEN
from tests.test_design_promise_lapsed_signal import first_cycle

ACCUSE = re.compile(r"טענתמ|טענת |לטענתכמ|כביכול|לשלמ שוב|לשלם שוב|מחדש את התשלומ|claimed|again")


@pytest.fixture
def client(svc):
    return TestClient(create_app(svc, owner_token=OWNER_TOKEN), headers=AUTH)


def _sent(svc, cid=1):
    return svc.db.one("SELECT COUNT(*) n FROM reminders r JOIN invoices i ON i.id=r.invoice_id WHERE i.customer_id=? "
                      "AND r.sent_at IS NOT NULL", (cid,))["n"]


@pytest.mark.parametrize("text", ["העברתי לחשבון שגוי", "שילמתי בטעות לחשבון אחר"])
def test_after_wrong_account_reminders_need_owner_approval(client, svc, clock, text):
    ids = first_cycle(client)
    client.post(f"/reminders/{ids[0]}/approve")
    client.post("/dispatch")
    before = _sent(svc)
    r = client.post("/inbound", json={"sender": "0501234567", "text": text}).json()
    assert "paid_wrong_account" in r["tags"] and r["stop"] == "pause" and not r.get("auto_sent"), r
    clock.now += timedelta(days=30)
    assert not [i for i in client.post("/plan").json()["created"]
                if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1], "מוחזק עד הכרעת בעל העסק"
    assert client.post("/customers/1/resume").status_code == 200   # בעל העסק בדק וחידש
    created = client.post("/plan").json()["created"]
    mine = [i for i in created if svc._invoice(svc._reminder(i)["invoice_id"])["customer_id"] == 1]
    assert mine, "אחרי החידוש התזכורות חוזרות (§6: מותר)"
    assert all(svc._reminder(i)["status"] == "pending_approval" for i in mine)
    # תנאי (2): בלי האשמה ובלי «לשלם שוב»
    for i in mine:
        assert not ACCUSE.search(svc._reminder(i)["body"]), svc._reminder(i)["body"]
    # תנאי (1): dispatch בלי אישור — אף תזכורת לא יוצאת
    client.post("/dispatch")
    assert _sent(svc) == before
    assert all(svc._reminder(i)["status"] == "pending_approval" for i in mine)
    # ורק אישור של בעל העסק שולח
    assert client.post(f"/reminders/{mine[0]}/approve").status_code == 200
    client.post("/dispatch")
    assert _sent(svc) == before + 1


def test_only_manual_approve_sets_approved():
    """הגנת-מקור: המעבר ל-approved בקוד היישום קורה רק ב-`approve` (פעולת בעל העסק) — ובשחרור תפיסה של שליחה
    שכבר אושרה (sending ⇒ approved). מסלול אישור-אוטומטי חדש ⇒ הבדיקה נכשלת ומחייבת פסיקה (§6 תנאי 1)."""
    import pathlib
    src = pathlib.Path("app/service.py").read_text(encoding="utf-8")
    hits = re.findall(r"UPDATE reminders SET status='approved'[^\"]*\"\s*\n?\s*\"?[^\"]*", src)
    assert len(hits) == 2, hits
    assert sum("status='sending'" in h for h in hits) == 1, hits
    other = [p for p in pathlib.Path("app").glob("*.py") if p.name not in ("service.py", "demo.py")]
    assert not [p.name for p in other if "status='approved'" in p.read_text(encoding="utf-8")
                and "UPDATE reminders" in p.read_text(encoding="utf-8")]
