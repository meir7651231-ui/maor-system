"""מנהל 493 (מבקר 309🟠 P): מעבר CSV ⇒ API — חשבונית שקיימת רק בקובץ לא נסגרת, לא נספרת «נגבה», ובעל העסק
מקבל כרטיס; תזכורת מאושרת עליה חוזרת לאישור (לא מבוטלת בשקט), ואישור מחדש מותר לשלוח — בלי לולאה."""
from __future__ import annotations

from pathlib import Path

from tests.test_critic_round309_csv_to_api import _csv_then_api

ROOT = Path(__file__).resolve().parents[1]


def _inv(svc, num):
    return svc.db.one("SELECT * FROM invoices WHERE number=?", (num,))


def test_card_and_reminder_back_to_approval(svc):
    _csv_then_api(svc)
    inv = _inv(svc, "9999")
    assert inv["status"] == "open" and inv["adopted_from"] == "csv"
    cards = svc.db.q("SELECT body, needs_owner FROM messages WHERE intent='csv_not_in_source'")
    assert len(cards) == 1 and cards[0]["needs_owner"] == 1
    assert "9999" in cards[0]["body"] and "לא סומנה כשולמה" in cards[0]["body"] and "«שולם»" in cards[0]["body"]
    rs = svc.db.q("SELECT status, block_reason FROM reminders WHERE invoice_id=?", (inv["id"],))
    assert rs and all(r["status"] == "pending_approval" and r["block_reason"] == "csv_not_in_source" for r in rs)
    assert not svc.db.q("SELECT 1 FROM reminders WHERE invoice_id=? AND status='cancelled'", (inv["id"],))


def test_idempotent_second_sync(svc):
    _csv_then_api(svc)
    inv = _inv(svc, "9999")
    for r in svc.db.q("SELECT id FROM reminders WHERE invoice_id=? AND status='pending_approval'", (inv["id"],)):
        svc.approve(r["id"], confirm_open=True)
    svc.sync()
    assert len(svc.db.q("SELECT 1 FROM messages WHERE intent='csv_not_in_source'")) == 1
    # האישור מחדש לא חוזר שוב לאישור בסנכרון הבא
    assert svc.db.q("SELECT 1 FROM reminders WHERE invoice_id=? AND status='approved'", (inv["id"],))
    assert _inv(svc, "9999")["status"] == "open"
    assert svc.dashboard()["totals"]["collected_agorot"] == 0


def test_reapproved_passes_refresh_without_loop(svc):
    _csv_then_api(svc)
    inv = _inv(svc, "9999")
    rid = svc.db.one("SELECT id FROM reminders WHERE invoice_id=? AND status='pending_approval'", (inv["id"],))["id"]
    svc.approve(rid, confirm_open=True)
    r = svc.db.one("SELECT * FROM reminders WHERE id=?", (rid,))
    assert svc._refresh_before_send(r) == "ok"


def test_mark_paid_counts_collected(svc):
    _csv_then_api(svc)
    svc.mark_paid_outside(_inv(svc, "9999")["id"])
    assert _inv(svc, "9999")["status"] == "closed"
    assert svc.dashboard()["totals"]["collected_agorot"] == 70000


def test_back_to_csv_clears_flag(svc):
    _csv_then_api(svc)
    svc.update_design_settings({"source": {"system": "csv"}}, "owner", True)
    assert _inv(svc, "9999")["adopted_from"] is None


def test_api_invoice_still_closes_when_gone(svc, fake_gi):
    """בקרה: חשבונית של ה-API עצמו שנעלמה מהסנכרון — נסגרת כרגיל (השינוי לא חוסם סגירה לגיטימית)."""
    _csv_then_api(svc)
    assert _inv(svc, "1002")["status"] == "open"
    fake_gi.docs = [d for d in fake_gi.docs if d["id"] != "doc2"]
    svc.sync()
    assert _inv(svc, "1002")["status"] == "closed"
    assert _inv(svc, "9999")["status"] == "open"


def test_reason_text_in_both_uis():
    assert "csv_not_in_source:" in (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
    assert "csv_not_in_source:" in (ROOT / "web" / "src" / "api.ts").read_text(encoding="utf-8")
