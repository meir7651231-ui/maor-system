"""מנהל 666 (המשך מבקר 430 · OOOOOOO): אחרי 664 «🔁 שלח שוב» נדחה כשהלקוחה כתבה שוב — אבל הכרטיס עדיין הציג
כפתור שתמיד ייכשל (לחיצה ⇒ לחיצה לאישור ⇒ שגיאה). עכשיו `/owner/inbox` נושא `resend_blocked` = ההסבר, מאותה
פונקציה שדוחה את השליחה (`resend_block_reason`) ⇒ הכרטיס מציג הסבר במקום כפתור. בלי חסימה ⇒ אין שדה.
"""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from tests.test_mgr660_send_error_resend import _cards, _failed, api  # noqa: F401 — fixture

ROOT = Path(__file__).resolve().parents[1]


def test_no_block_no_field(api, svc, clock):  # noqa: F811
    _failed(api, svc, clock)
    (card,) = _cards(api)
    assert "resend_blocked" not in card


def test_customer_wrote_again_card_explains(api, svc, clock):  # noqa: F811
    did, _ = _failed(api, svc, clock)
    svc.inbound("sms", "050-1234567", "עזבו, הבעל שלי כבר העביר בהעברה בנקאית אתמול")
    card = next(c for c in _cards(api) if c["message_id"] == f"senderr-draft:{did}")
    assert "הודעה חדשה" in card["resend_blocked"]
    # אותו נוסח בדיוק כמו הדחייה בלחיצה — מקור אחד
    assert card["resend_blocked"] in api.post(f"/conversation/drafts/{did}/approve", json={}).json()["detail"]


def test_opt_out_reason_on_card(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    st["down"] = False
    svc.inbound("sms", "050-1234567", "הסר")
    cards = [c for c in _cards(api) if c["message_id"] == f"senderr-draft:{did}"]
    assert cards and "הסרה" in cards[0]["resend_blocked"]


def test_stale_failure_on_card(api, svc, clock):  # noqa: F811
    did, _ = _failed(api, svc, clock)
    clock.now = clock.now + timedelta(hours=97)
    card = next(c for c in _cards(api) if c["message_id"] == f"senderr-draft:{did}")
    assert "4 ימים" in card["resend_blocked"]


def test_reason_is_read_only(api, svc, clock):  # noqa: F811
    did, _ = _failed(api, svc, clock)
    svc.inbound("sms", "050-1234567", "כבר שילמתי בהעברה")
    before = svc.db.one("SELECT COUNT(*) c FROM audit")["c"]
    _cards(api)
    _cards(api)
    assert svc.db.one("SELECT COUNT(*) c FROM audit")["c"] == before
    row = svc.db.one("SELECT status, decided_by FROM drafts WHERE id=?", (did,))
    assert (row["status"], row["decided_by"]) == ("rejected", "system:send_error")


def test_other_card_ids_ignored(svc):
    assert svc.inbox.resend_blocked_for_card(None) is None
    assert svc.inbox.resend_blocked_for_card("senderr-draft:abc") is None
    assert svc.inbox.resend_blocked_for_card("senderr-draft:999999") is None
    assert svc.inbox.resend_blocked_for_card("dlr:1") is None


def test_source_guards():
    inbox = (ROOT / "app" / "inbox.py").read_text(encoding="utf-8")
    reopen = inbox[inbox.index("def _reopen_send_error"):inbox.index("def resend_block_reason")]
    assert "self.resend_block_reason(dr)" in reopen and "raise ValueError(why)" in reopen
    dash = (ROOT / "web" / "src" / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")
    assert 'data-testid="notice-resend-blocked"' in dash
    assert dash.index("n.resendBlocked ?") < dash.index('data-testid="notice-resend"')
