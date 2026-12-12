"""מנהל 782 (מבקר 519 SSSSSSSSSS) — עמוד החייב /p כשחשבונית הקוד נסגרה ונשארו פתוחות מאותה תזכורת מאוחדת.

הבאג: המספר, הסכום, המועד וקישור התשלום נלקחו תמיד מחשבונית הקוד, גם אחרי שנסגרה ⇒ העמוד דרש את מה ששולם,
והחשבונית שבאמת פתוחה לא הופיעה; ובשלוש חשבוניות עם קישור תשלום משותף, הכפתור הוביל ל-409.
"""
from __future__ import annotations

import re

from app.main import landing_page
from tests.conftest import gi_doc


def _merged(svc, fake_gi, extra):
    """תזכורת מאוחדת על doc1 (1001, 1,200 ₪) + המסמכים הנוספים; מחזיר (קוד של 1001, שורות החשבוניות)."""
    for n, amount, due in extra:
        fake_gi.docs.append(gi_doc(n, client_id="cl1", amount=amount, due=due))
    svc.sync()
    rows = [svc.db.one("SELECT * FROM invoices WHERE external_id=?", (f"doc{n}",)) for n in (1, *[x[0] for x in extra])]
    rid = svc.db.x("INSERT INTO reminders(invoice_id,step,template_key,scheduled_for,status,requires_approval,"
                   "body,payload) VALUES(?,0,'friendly','2026-11-08T10:00:00','sent_dry_run',1,'','[]')",
                   (rows[0]["id"],))
    for r in rows:
        svc.db.x("INSERT OR IGNORE INTO reminder_invoices(reminder_id,invoice_id) VALUES(?,?)", (rid, r["id"]))
    return svc._short_code(rows[0]), rows


def _text(info):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", landing_page(info)))


def _pay(svc, row):
    svc.db.x("UPDATE invoices SET status='paid' WHERE id=?", (row["id"],))


def test_code_invoice_paid_one_left_shows_the_open_one(svc, fake_gi):
    code, rows = _merged(svc, fake_gi, [(5, "300.00", "2026-10-15")])
    _pay(svc, rows[0])
    info = svc.landing(code)
    assert info["open"] and info["count"] == 1
    assert info["number"] == rows[1]["number"] and info["amount_agorot"] == 30000
    assert info["due"] == "2026-10-15"
    assert info["pay_url"] == svc._payment_link(rows[1])
    t = _text(info)
    assert "1,200" not in t and "1005" in t and "300" in t and "1001" not in t


def test_payer_view_reports_the_open_invoice(svc, fake_gi):
    code, rows = _merged(svc, fake_gi, [(5, "300.00", "2026-10-15")])
    _pay(svc, rows[0])
    v = svc.payer_view(code)
    assert v["number"] == rows[1]["number"] and v["amount_agorot"] == 30000
    assert "1,200" not in v["amount"] and "300" in v["amount"]


def test_code_invoice_still_open_unchanged(svc, fake_gi):
    code, rows = _merged(svc, fake_gi, [(5, "300.00", "2026-10-15")])
    _pay(svc, rows[1])                                   # שולמה דווקא האחרת
    info = svc.landing(code)
    assert info["count"] == 1 and info["number"] == rows[0]["number"] and info["amount_agorot"] == 120000
    assert info["pay_url"] == svc._payment_link(rows[0])
    t = _text(info)
    assert "1,200" in t and "1005" not in t


def test_nothing_paid_unchanged(svc, fake_gi):
    code, rows = _merged(svc, fake_gi, [(5, "300.00", "2026-10-15")])
    info = svc.landing(code)
    assert info["count"] == 2 and info["number"] == rows[0]["number"] and info["total_agorot"] == 150000
    assert info["amount_agorot"] == 120000


def test_all_paid_page_is_closed(svc, fake_gi):
    code, rows = _merged(svc, fake_gi, [(5, "300.00", "2026-10-15")])
    for r in rows:
        _pay(svc, r)
    info = svc.landing(code)
    assert not info["open"] and info["pay_url"] is None and info["number"] == rows[0]["number"]
    assert "החשבונית סגורה" in _text(info)


def test_code_invoice_paid_two_left_lists_both_and_pay_link_works(svc, fake_gi):
    code, rows = _merged(svc, fake_gi, [(5, "300.00", "2026-10-15"), (6, "450.00", "2026-10-20")])
    _pay(svc, rows[0])
    info = svc.landing(code)
    assert info["count"] == 2 and info["total_agorot"] == 75000
    assert info["number"] == rows[1]["number"]
    assert info["pay_url"] == svc._payment_link(rows[1])   # לפני התיקון None ⇒ הכפתור המשותף הוביל ל-409
    t = _text(info)
    assert "1,200" not in t and "1005" in t and "1006" in t and "750" in t


def test_held_customer_shows_no_amount_for_the_open_one(svc, fake_gi):
    code, rows = _merged(svc, fake_gi, [(5, "300.00", "2026-10-15")])
    _pay(svc, rows[0])
    svc.db.x("UPDATE customers SET paused_reason='distress' WHERE id=?", (rows[0]["customer_id"],))
    info = svc.landing(code)
    assert info["held"] and info["number"] == rows[1]["number"]
    assert info["amount"] == "" and info["amount_agorot"] == 0 and info["pay_url"] is None and info["due"] is None
    assert "300" not in _text(info) and "1,200" not in _text(info)
