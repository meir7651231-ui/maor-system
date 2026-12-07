"""מנהל 664 (מבקר 430 · OOOOOOO 🟠): «🔁 שלח שוב» (660) בדק רק שלא **יצאה** תשובה חדשה יותר — לא שהלקוחה
**כתבה** משהו חדש. טיוטה שנכשלה בשליחה (`rejected`) לא מוחלפת בהודעה חדשה כמו טיוטה רגילה ⇒ בשליחה החוזרת יצא
קישור תשלום ישן ללקוחה שבינתיים כתבה «כבר העביר בהעברה». עכשיו: הודעה נכנסת אחרי ניסוח התשובה, או טיוטה חדשה
יותר ללקוח ⇒ השליחה החוזרת נדחית בהסבר, הטיוטה נשארת סגורה, ושום דבר לא יוצא.
"""
from __future__ import annotations

from pathlib import Path

from app.channels import sent_mark, sent_since
from tests.test_mgr660_send_error_resend import _failed, api  # noqa: F401 — fixture

SRC = Path(__file__).resolve().parents[1] / "app" / "inbox.py"


def test_new_inbound_blocks_resend_with_reason(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    svc.inbound("sms", "050-1234567", "עזבו, הבעל שלי כבר העביר בהעברה בנקאית אתמול")
    st["down"] = False
    mark = sent_mark(svc.sender.sent)
    r = api.post(f"/conversation/drafts/{did}/approve", json={})
    assert r.status_code >= 400
    assert "הודעה חדשה" in r.text
    assert sent_since(svc.sender.sent, mark) == []
    row = svc.db.one("SELECT status, decided_by FROM drafts WHERE id=?", (did,))
    assert (row["status"], row["decided_by"]) == ("rejected", "system:send_error")
    assert not svc.db.one("SELECT 1 FROM audit WHERE action='draft_resend'")


def test_newer_draft_blocks_resend_even_with_frozen_clock(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    # טיוטה חדשה יותר באותו רגע בדיוק (שעון קפוא — created_at לא מבדיל) ⇒ עדיין נחסם
    svc.db.x("INSERT INTO drafts(customer_id,channel,to_addr,body,intent,status,escalate,created_at) "
             "SELECT customer_id,channel,to_addr,'x','other','needs_owner','none',created_at FROM drafts WHERE id=?",
             (did,))
    st["down"] = False
    mark = sent_mark(svc.sender.sent)
    assert api.post(f"/conversation/drafts/{did}/approve", json={}).status_code >= 400
    assert sent_since(svc.sender.sent, mark) == []


def test_without_new_message_resend_still_sends(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    st["down"] = False
    mark = sent_mark(svc.sender.sent)
    assert api.post(f"/conversation/drafts/{did}/approve", json={}).status_code == 200
    assert len(sent_since(svc.sender.sent, mark)) == 1


def test_opt_out_reason_wins_over_new_message(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    st["down"] = False
    svc.inbound("sms", "050-1234567", "הסר")
    r = api.post(f"/conversation/drafts/{did}/approve", json={})
    assert r.status_code >= 400 and "הסרה" in r.text


def test_source_guard_checks_inbound_after_draft():
    src = SRC.read_text(encoding="utf-8")
    body = src[src.index("def _reopen_send_error"):src.index("_QUEUE_GATES =")]
    assert "direction='in' AND created_at>?" in body
    assert body.index("cust[\"opted_out\"]") < body.index("direction='in' AND created_at>?")
