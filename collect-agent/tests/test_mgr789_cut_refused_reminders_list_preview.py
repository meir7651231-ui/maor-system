"""מנהל 789 (ה«לידיעה» השלישית של 778): אחרי שספק השליחה סירב להודעה שנקטעה, טבלת החשבוניות והכרטיס כבר אמרו
«לא יצאה» — אבל שורת התור ב-`/ui` (`/reminders?view=list`) והכותרת «תצוגה מקדימה · …» המשיכו להציג את הנוסח
הכללי («אולי יצאה. לבדוק ביומן היוצאים…») ולשלוח את בעל העסק לחפש הודעה שלא יצאה.

עכשיו `send_not_sent: true` (קיים רק כשנכון) מגיע גם ב:
  · `/reminders` — שלוש התצוגות (`view=list`, `view=summary`, מלאה), גם עם `status=send_unknown`.
  · `/reminders/{rid}/preview`.
  · `/ui`: הכותרת של התצוגה המקדימה משתמשת בו (שורת התור כבר קראה את השדה מאז 778).
נפילה אמיתית (לא ידוע אם יצאה) ⇒ בלי השדה. תזכורת שאינה `send_unknown` ⇒ בלי השדה, גם אם יש כרטיס מסומן.
"""
from __future__ import annotations

import pathlib
from datetime import timedelta

import pytest

from app.integrations.base import IntegrationError
from tests.test_mgr775_out_pending_before_provider_call import PENDING, _approved
from tests.test_mgr777_cut_card_after_refusal import _slow_reminder
from tests.test_no_silent_draft_drop import api  # noqa: F401 — fixture

VIEWS = ("?view=list", "?view=summary", "", "?view=list&status=send_unknown", "?status=send_unknown")


def _refused(svc, clock) -> int:
    return _slow_reminder(svc, clock, IntegrationError("כל הספקים נכשלו"))[0]


def _crashed(svc, clock) -> int:
    rid = _approved(svc)
    svc._claim_reminder(rid)
    cid = svc._invoice(svc._reminder(rid)["invoice_id"])["customer_id"]
    svc.db.x("INSERT INTO messages(customer_id,direction,channel,body,message_id,created_at) "
             "VALUES(?,?,'sms','x',?,?)", (cid, PENDING, f"sendref:r{rid}", clock.now.isoformat()))
    svc._recover_stuck_sends(clock.now + timedelta(minutes=31))
    return rid


@pytest.mark.parametrize("view", VIEWS)
def test_refused_reminder_marked_in_every_reminders_view(api, svc, clock, view):  # noqa: F811
    rid = _refused(svc, clock)
    rows = api.get("/reminders" + view).json()
    mine = next(r for r in rows if r["id"] == rid)
    assert mine["status"] == "send_unknown" and mine["send_not_sent"] is True
    for r in rows:                                    # קיים רק כשנכון — שאר השורות זהות לקודם
        if r["id"] != rid:
            assert "send_not_sent" not in r


@pytest.mark.parametrize("view", VIEWS)
def test_real_crash_has_no_marker_in_reminders(api, svc, clock, view):  # noqa: F811
    rid = _crashed(svc, clock)
    rows = api.get("/reminders" + view).json()
    mine = next(r for r in rows if r["id"] == rid)
    assert mine["status"] == "send_unknown" and "send_not_sent" not in mine


def test_preview_carries_marker_only_when_refused(api, svc, clock):  # noqa: F811
    rid = _refused(svc, clock)
    p = api.get(f"/reminders/{rid}/preview").json()
    assert p["status"] == "send_unknown" and p["send_not_sent"] is True
    other = next(r["id"] for r in api.get("/reminders?view=list").json() if r["id"] != rid)
    assert "send_not_sent" not in api.get(f"/reminders/{other}/preview").json()


def test_preview_of_real_crash_has_no_marker(api, svc, clock):  # noqa: F811
    rid = _crashed(svc, clock)
    p = api.get(f"/reminders/{rid}/preview").json()
    assert p["status"] == "send_unknown" and "send_not_sent" not in p


def test_marker_survives_owner_done_in_list_and_preview(api, svc, clock):  # noqa: F811
    rid = _refused(svc, clock)
    svc.db.x("UPDATE messages SET needs_owner=0 WHERE message_id=?", (f"sendunk:{rid}",))
    assert next(r for r in api.get("/reminders?view=list").json() if r["id"] == rid)["send_not_sent"] is True
    assert api.get(f"/reminders/{rid}/preview").json()["send_not_sent"] is True


def test_marked_card_does_not_mark_a_reminder_that_is_not_send_unknown(api, svc, clock):  # noqa: F811
    """הסימון נגזר מהמצב + הכרטיס: תזכורת שכבר אינה send_unknown לא מקבלת «לא יצאה» מכרטיס ישן."""
    rid = _refused(svc, clock)
    svc.db.x("UPDATE reminders SET status='cancelled' WHERE id=?", (rid,))
    assert "send_not_sent" not in next(r for r in api.get("/reminders?view=list").json() if r["id"] == rid)
    assert "send_not_sent" not in api.get(f"/reminders/{rid}/preview").json()


def test_no_send_unknown_rows_means_no_marker_query(svc, clock):
    """רשימה בלי send_unknown ⇒ בלי שאילתה נוספת (הרשימה נטענת בכל רענון של /ui)."""
    _approved(svc)
    rows = svc.db.q("SELECT id, status FROM reminders")
    real, calls = svc.db.q, []
    svc.db.q = lambda *a, **k: (calls.append(a), real(*a, **k))[1]
    try:
        assert svc.reminders_cut_refused(rows) == set()
    finally:
        svc.db.q = real
    assert calls == []


def test_ui_preview_heading_uses_marker():
    """הגנת-מקור: הכותרת «תצוגה מקדימה · …» ב-/ui מציגה CUT_NOT_SENT כשהשרת סימן, ושורת התור קוראת את אותו שדה."""
    src = (pathlib.Path(__file__).parents[1] / "app" / "ui.html").read_text(encoding="utf-8")
    head = 'p.status==="send_unknown"&&p.send_not_sent?CUT_NOT_SENT:STATUS[p.status]||p.status'
    assert "תצוגה מקדימה · ${esc(" + head + ")}" in src
    assert 'r.status==="send_unknown"&&r.send_not_sent?CUT_NOT_SENT:STATUS[r.status]' in src
