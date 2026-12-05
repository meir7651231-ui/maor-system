"""מנהל 495 (מבקר 311🟡 S): מעבר חשבונית ירוקה ⇒ iCount — חשבוניות GI פתוחות לא «יתומות לתמיד»: מסומנות פעם אחת
(`adopted_from`), כרטיס לבעל העסק, תזכורת מאושרת חוזרת לאישור עם סיבה ניתנת-לפעולה, אישור מחדש («הסכום עדיין
פתוח») מותר לשלוח 24 שעות — בלי לולאה; לא נסגרות ולא נספרות «נגבה»."""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest

from app.service import api_from_previous_text
from tests.test_critic_round311_api_to_api import _gi_then_icount

ROOT = Path(__file__).resolve().parents[1]


def _gi_invs(svc):
    return svc.db.q("SELECT * FROM invoices WHERE external_id NOT LIKE 'icount:%' AND source!='csv'")


def test_flagged_card_and_back_to_approval(svc):
    _gi_then_icount(svc)
    invs = _gi_invs(svc)
    assert invs and all(i["status"] == "open" and i["adopted_from"] == "greeninvoice" for i in invs)
    cards = svc.db.q("SELECT body FROM messages WHERE intent='api_from_previous_source' AND needs_owner=1")
    assert len(cards) == len(invs)
    assert "חשבונית ירוקה" in cards[0]["body"] and "«שולם»" in cards[0]["body"]
    rs = svc.db.q("SELECT r.status, r.block_reason FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                  "WHERE i.external_id NOT LIKE 'icount:%'")
    assert rs and all(r["status"] == "pending_approval" and r["block_reason"] == "api_from_previous_source"
                      for r in rs)


def test_idempotent_second_sync(svc):
    _gi_then_icount(svc)
    n = len(svc.db.q("SELECT 1 FROM messages WHERE intent='api_from_previous_source'"))
    svc.sync()
    assert len(svc.db.q("SELECT 1 FROM messages WHERE intent='api_from_previous_source'")) == n


def test_reapprove_requires_confirm_open_then_passes_24h(svc):
    _gi_then_icount(svc)
    r = svc.db.one("SELECT r.* FROM reminders r JOIN invoices i ON i.id=r.invoice_id "
                   "WHERE i.external_id NOT LIKE 'icount:%' AND r.status='pending_approval'")
    with pytest.raises(ValueError, match="מהמקור הקודם"):
        svc.approve(r["id"])
    svc.approve(r["id"], confirm_open=True)
    r = svc.db.one("SELECT * FROM reminders WHERE id=?", (r["id"],))
    assert svc._refresh_before_send(r) == "ok"
    later = svc.clock() + timedelta(hours=25)
    svc.clock = lambda: later
    assert svc._refresh_before_send(r) == "failed"
    assert svc.db.one("SELECT block_reason FROM reminders WHERE id=?", (r["id"],))["block_reason"] == \
        "api_from_previous_source"


def test_not_closed_not_collected_mark_paid_counts(svc):
    _gi_then_icount(svc)
    assert svc.dashboard()["totals"]["collected_agorot"] == 0
    inv = _gi_invs(svc)[0]
    svc.mark_paid_outside(inv["id"])
    assert svc.dashboard()["totals"]["collected_agorot"] == inv["amount_agorot"]


def test_back_to_gi_clears_flag(svc):
    _gi_then_icount(svc)
    svc.update_design_settings({"source": {"system": "greeninvoice"}}, "owner", True)
    svc.sync()
    assert all(i["adopted_from"] is None for i in _gi_invs(svc) if i["status"] == "open")


def test_dispatch_before_sync_flags_instead_of_refresh_failed(svc):
    """מעבר ⇒ dispatch לפני סנכרון: לא «ננסה שוב» — מסומנת וחוזרת לאישור."""
    from app.demo_data import demo_source_factory
    factory, _ = demo_source_factory()
    svc._source_factory = factory
    svc.sync()
    svc.confirm_open_list([x["id"] for x in svc.open_list()["pending"]], [])
    svc.plan()
    for x in svc.db.q("SELECT id FROM reminders"):
        svc.approve(x["id"])
    svc.update_design_settings({"source": {"system": "icount"}}, "owner", True)
    assert svc.dispatch() == []
    reasons = {r["block_reason"] for r in svc.db.q("SELECT block_reason FROM reminders")}
    assert "refresh_failed" not in reasons and "api_from_previous_source" in reasons


def test_text_pure_and_labels_in_both_uis():
    t = api_from_previous_text("1001", "חשבונית ירוקה", "iCount")
    assert "1001" in t and "לא סומנה כשולמה" in t and "₪" not in t
    assert "api_from_previous_source:" in (ROOT / "app" / "ui.html").read_text(encoding="utf-8")
    assert "api_from_previous_source:" in (ROOT / "web" / "src" / "api.ts").read_text(encoding="utf-8")
    assert "api_from_previous_source:" in (ROOT / "web" / "src" / "lib" / "notices.ts").read_text(encoding="utf-8")
