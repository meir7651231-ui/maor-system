"""מנהל 660 (מבקר 422 · EEEEEEE 🟡): תשובה שבעל העסק אישר ונכשלה **בשליחה** (תקלת ספק) ⇒ `rejected` +
`system:send_error`, ו«אשר» החזיר «הטיוטה כבר נסגרה בלי מענה» — כשהספק חזר בעל העסק הקליד מחדש (קישור+סכום).
עכשיו: «🔁 שלח שוב» (אותו `POST /conversation/drafts/{id}/approve`) מחזיר אותה ל-pending_approval ומעביר את כל
שערי האישור והשליחה מחדש. לא נפתחת: הצעת פריסה · תשובה חדשה יותר כבר יצאה · כשל ישן מ-96 שעות · דחייה ידנית.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from app.channels import sent_mark, sent_since
from app.inbox import send_error_card_mid
from app.policy import TZ
from tests.test_no_silent_draft_drop import _approved_reply_at_night, api  # noqa: F401 — fixture

WEB = Path(__file__).resolve().parents[1] / "web" / "src"


def _fail_then(svc, st):
    real = svc.sender.send

    def send(msg):
        if st["down"]:
            raise RuntimeError("019 down; inforu down")
        return real(msg)
    svc.sender.send = send


def _failed(api, svc, clock):  # noqa: F811
    did = _approved_reply_at_night(api, svc, clock)
    st = {"down": True}
    _fail_then(svc, st)
    clock.now = datetime(2026, 11, 9, 9, 0, tzinfo=TZ)
    api.post("/dispatch")
    row = svc.db.one("SELECT status, decided_by FROM drafts WHERE id=?", (did,))
    assert (row["status"], row["decided_by"]) == ("rejected", "system:send_error")
    return did, st


def _cards(api):  # noqa: F811
    return [m for m in api.get("/owner/inbox").json() if m["intent"] == "send_error"]


def test_card_carries_draft_id_and_resend_hint(api, svc, clock):  # noqa: F811
    did, _ = _failed(api, svc, clock)
    cards = _cards(api)
    assert len(cards) == 1 and cards[0]["message_id"] == send_error_card_mid(did) == f"senderr-draft:{did}"
    assert "שלח שוב" in cards[0]["body"]


def test_resend_after_outage_sends_once_and_closes_card(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    st["down"] = False
    mark = sent_mark(svc.sender.sent)
    r = api.post(f"/conversation/drafts/{did}/approve", json={})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "sent_dry_run"
    out = sent_since(svc.sender.sent, mark)
    assert len(out) == 1 and out[0]["channel"] == "sms"
    assert _cards(api) == []
    assert svc.db.one("SELECT 1 FROM audit WHERE action='draft_resend'")
    # לחיצה כפולה ⇒ לא יוצאת פעמיים
    api.post(f"/conversation/drafts/{did}/approve", json={})
    assert len(sent_since(svc.sender.sent, mark)) == 1


def test_resend_while_still_down_fails_again_with_one_open_card(api, svc, clock):  # noqa: F811
    did, _ = _failed(api, svc, clock)
    api.post(f"/conversation/drafts/{did}/approve", json={})
    row = svc.db.one("SELECT status, decided_by FROM drafts WHERE id=?", (did,))
    assert (row["status"], row["decided_by"]) == ("rejected", "system:send_error")
    assert len(_cards(api)) == 1                                       # הישן ירד, נפתח חדש
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='draft_send_error'")["n"] == 2


def test_resend_rechecks_amount(api, svc, clock, fake_gi):  # noqa: F811
    did, st = _failed(api, svc, clock)
    st["down"] = False
    fake_gi.docs[0]["amount"] = "700.00"                               # שילם חלק בזמן התקלה
    mark = sent_mark(svc.sender.sent)
    api.post(f"/conversation/drafts/{did}/approve", json={})
    assert sent_since(svc.sender.sent, mark) == []
    assert svc.db.one("SELECT decided_by FROM drafts WHERE id=?", (did,))["decided_by"] == "system:amount_changed"


def test_resend_respects_opt_out(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    st["down"] = False
    svc.inbound("sms", "050-1234567", "הסר")                          # ביקש הסרה בזמן התקלה
    mark = sent_mark(svc.sender.sent)
    r = api.post(f"/conversation/drafts/{did}/approve", json={})
    assert r.status_code >= 400 and "הסרה" in r.text
    assert sent_since(svc.sender.sent, mark) == []                     # קישור התשלום לא יוצא אחרי «הסר»
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] == "rejected"


def test_refused_when_newer_reply_already_sent(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    st["down"] = False
    row = dict(svc.db.one("SELECT * FROM drafts WHERE id=?", (did,)))
    row.pop("id")
    row["status"] = "sent_dry_run"
    svc.db.x(f"INSERT INTO drafts({','.join(row)}) VALUES({','.join('?' * len(row))})", tuple(row.values()))
    r = api.post(f"/conversation/drafts/{did}/approve", json={})
    assert r.status_code >= 400 and "חדשה יותר" in r.text
    assert len(_cards(api)) == 1                                       # הכרטיס נשאר — לא נגענו


def test_refused_after_96_hours(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    st["down"] = False
    clock.now = clock.now + timedelta(hours=97)
    r = api.post(f"/conversation/drafts/{did}/approve", json={})
    assert r.status_code >= 400 and "4 ימים" in r.text
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] == "rejected"


def test_plan_offer_not_reopened(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    st["down"] = False
    svc.db.x("UPDATE drafts SET plan_id=7 WHERE id=?", (did,))
    with pytest.raises(ValueError, match="הצעה חדשה"):
        svc.inbox.approve_draft(did)
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] == "rejected"


def test_owner_rejected_still_closed(api, svc, clock):  # noqa: F811
    did = _approved_reply_at_night(api, svc, clock)
    svc.inbox.reject_draft(did)
    with pytest.raises(ValueError):
        svc.inbox.approve_draft(did)


def test_web_resend_button_source_guard():
    notices = (WEB / "lib" / "notices.ts").read_text(encoding="utf-8")
    dash = (WEB / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")
    assert re.search(r"senderr-draft:", notices) and "draftId" in notices
    assert 'data-testid="notice-resend"' in dash and "api.approveDraft(n.draftId" in dash
