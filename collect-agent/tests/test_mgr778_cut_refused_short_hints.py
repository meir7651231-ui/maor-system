"""מנהל 778 (ה«לידיעה» של 777): אחרי שספק השליחה סירב להודעה שנקטעה, גוף הכרטיס כבר אמר «לא יצאה ללקוח» —
אבל הרמזים הקצרים המשיכו לשלוח את בעל העסק ליומנים: טבלת החשבוניות («לא ידוע אם יצאה»), והסירוב לאישור חוזר
(«בדקו ב«יומן יוצאים» וביומן של הספק»).

עכשיו הכרטיס מסומן (`payload`), ומהסימון נגזר:
  · `invoice_rows`: `last_sent.not_sent` + `last_reminder.send_not_sent`.
  · אישור/דחייה חוזרים של התזכורת / הטיוטה: «…ספק השליחה סירב לקבל את ההודעה — היא לא יצאה…», בלי «יומן».
  · נפילה אמיתית / שגיאה שאינה סירוב ספק ⇒ בלי סימון — הנוסח הישן («לא ידוע», «בדקו ביומן») נשאר.
  · הסימון נשאר גם אחרי «טופל» בכרטיס.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from app.integrations.base import IntegrationError
from tests.test_mgr775_out_pending_before_provider_call import PENDING, _approved
from tests.test_mgr777_cut_card_after_refusal import _slow_draft, _slow_reminder
from tests.test_no_silent_draft_drop import api  # noqa: F401 — fixture


def _row(svc, rid):
    iid = svc._reminder(rid)["invoice_id"]
    return next(x for x in svc.dashboard()["invoices"] if x["invoice_id"] == iid)


def test_refused_reminder_row_says_not_sent(svc, clock):
    rid, _ = _slow_reminder(svc, clock, IntegrationError("כל הספקים נכשלו"))
    row = _row(svc, rid)
    assert row["last_sent"]["unknown"] is True and row["last_sent"]["not_sent"] is True
    assert row["last_reminder"]["status"] == "send_unknown" and row["last_reminder"]["send_not_sent"] is True


def test_refused_reminder_reapprove_refusal_does_not_point_to_logs(svc, clock):
    rid, _ = _slow_reminder(svc, clock, IntegrationError("כל הספקים נכשלו"))
    for act in (svc.approve, svc.reject):
        with pytest.raises(ValueError) as e:
            act(rid)
        assert "סירב לקבל את ההודעה" in str(e.value) and "לא יצאה" in str(e.value)
        assert "יומן" not in str(e.value)


def test_marker_survives_owner_done(svc, clock):
    rid, _ = _slow_reminder(svc, clock, IntegrationError("כל הספקים נכשלו"))
    svc.db.x("UPDATE messages SET needs_owner=0 WHERE message_id=?", (f"sendunk:{rid}",))
    assert _row(svc, rid)["last_sent"]["not_sent"] is True


def test_real_crash_keeps_unknown_wording(svc, clock):
    """הספק קיבל והתהליך נפל ⇒ לא ידוע אם יצאה ⇒ בלי סימון, והסירוב ממשיך להפנות ליומנים."""
    rid = _approved(svc)
    svc._claim_reminder(rid)
    cid = svc._invoice(svc._reminder(rid)["invoice_id"])["customer_id"]
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,message_id,created_at) "
             "VALUES(?,?,'sms','x',?,?)", (cid, PENDING, f"sendref:r{rid}", clock.now.isoformat()))
    svc._recover_stuck_sends(clock.now + timedelta(minutes=31))
    row = _row(svc, rid)
    assert row["last_sent"]["unknown"] is True and "not_sent" not in row["last_sent"]
    assert "send_not_sent" not in row["last_reminder"]
    with pytest.raises(ValueError) as e:
        svc.approve(rid)
    assert "יומן" in str(e.value) and "סירב" not in str(e.value)


def test_refused_draft_reapprove_refusal_says_not_sent(api, svc, clock):  # noqa: F811
    _slow_draft(api, svc, clock, IntegrationError("ארוך מדי"))
    did = svc.db.one("SELECT id FROM drafts WHERE status='send_unknown'")["id"]
    for act in (svc.inbox.approve_draft, svc.inbox.reject_draft):
        with pytest.raises(ValueError) as e:
            act(did)
        assert "סירב לקבל את ההודעה" in str(e.value) and "יומן" not in str(e.value)


def test_draft_other_error_is_not_marked(api, svc, clock):  # noqa: F811
    """שגיאה שאינה סירוב ספק ⇒ «ייתכן שהיא יצאה» ⇒ בלי סימון, והסירוב ממשיך להפנות ליומנים."""
    _slow_draft(api, svc, clock, RuntimeError("boom"))
    did = svc.db.one("SELECT id FROM drafts WHERE status='send_unknown'")["id"]
    assert svc.send_cut_not_sent([f"sendunk-draft:{did}"]) == set()
    with pytest.raises(ValueError) as e:
        svc.inbox.approve_draft(did)
    assert "יומן" in str(e.value) and "סירב" not in str(e.value)


def test_list_view_carries_the_flag_only_when_true(svc, clock):
    """/ui קורא view=list: הסימון מגיע לשם; שורה רגילה — בלי השדה (התצוגה לא משתנה)."""
    rid, _ = _slow_reminder(svc, clock, IntegrationError("כל הספקים נכשלו"))
    iid = svc._reminder(rid)["invoice_id"]
    rows = svc.dashboard("list")["invoices"]
    mine = next(x for x in rows if x["invoice_id"] == iid)
    assert mine["last_sent"]["not_sent"] is True and mine["last_reminder"]["send_not_sent"] is True
    for x in rows:
        if x["invoice_id"] != iid:
            assert "not_sent" not in (x["last_sent"] or {}) and "send_not_sent" not in (x["last_reminder"] or {})
