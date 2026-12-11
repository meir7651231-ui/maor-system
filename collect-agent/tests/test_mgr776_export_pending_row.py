"""מנהל 776 (שורת BACKLOG של 775, סעיף א): קורא של `messages` שלא מסנן לפי direction — ייצוא המידע לבקשת עיון.

שורת ה«בדרך» (`direction='out_pending'`, מנהל 775) נשארת במאגר אחרי נפילה באמצע הקריאה לספק. בייצוא העיון:
  · תשובה שנשלחה לכתובת שסומנה אחר כך «מספר שגוי» — שורת ה-'out' שלה לא נמסרת (critic 164/165: התכתבות עם צד
    שלישי). הסינון היה לפי `drafts.message_id` + `direction == 'out'`; לשורת «בדרך» יש `sendref:d<id>` וכיוון
    אחר ⇒ **גוף התשובה לזר נמסר ללקוחה**. עכשיו שורת «בדרך» של טיוטה כזאת לא נמסרת, כמו שורת ה-'out'.
  · שורת «בדרך» של הלקוח עצמו נמסרת (מידע עליו) עם הסבר בעברית שלא התקבל אישור שיצאה, ונכנסת ל«לבדוק לפני
    מסירה» — בעל העסק יודע שהשורה אינה הודעה שנשלחה בוודאות.
"""
from __future__ import annotations

from datetime import datetime

import pytest

from app.policy import TZ
from tests.test_mgr775_out_pending_before_provider_call import PENDING, _approved, _Crash, _rows, _swap_send
from tests.test_no_silent_draft_drop import _approved_reply_at_night, api  # noqa: F401 — fixture


def _crash_draft(svc, did, *, crash=True):
    def send(real, msg):
        real(msg)
        if crash:
            raise _Crash
        return None
    if not crash:
        assert svc.inbox._try_send(did) is True
        return
    real = _swap_send(svc, send)
    try:
        with pytest.raises(_Crash):
            svc.inbox._try_send(did)
    finally:
        svc.sender.send = real


@pytest.mark.parametrize("crash", [True, False])
def test_reply_to_address_later_marked_wrong_number_is_not_exported(api, svc, clock, crash):  # noqa: F811
    did = _approved_reply_at_night(api, svc, clock)
    clock.now = datetime(2026, 11, 9, 9, 0, tzinfo=TZ)
    _crash_draft(svc, did, crash=crash)
    body = svc.db.one("SELECT body FROM drafts WHERE id=?", (did,))["body"]
    assert len(_rows(svc, PENDING)) == (1 if crash else 0)
    svc.inbound("sms", "0501234567", "טעות במספר, אני לא מכיר את דנה")
    assert svc.db.one("SELECT phone FROM customers WHERE id=1")["phone"] is None
    exp = svc.customer_data_export(1)
    assert all(d["id"] != did for d in exp["drafts"])                  # הטיוטה לזר לא נמסרת (קיים)
    assert all(m["body"] != body for m in exp["messages"]), "תשובה שנשלחה לזר נמסרה בעיון של הלקוחה"
    assert all(m["direction"] != PENDING for m in exp["messages"])


def test_own_pending_row_is_exported_with_a_hebrew_note_and_flagged_for_review(svc):
    rid = _approved(svc)

    def send(real, msg):
        real(msg)
        raise _Crash
    real = _swap_send(svc, send)
    try:
        with pytest.raises(_Crash):
            svc.dispatch()
    finally:
        svc.sender.send = real
    row = _rows(svc, PENDING)[0]
    exp = svc.customer_data_export(row["customer_id"])
    m = next(m for m in exp["messages"] if m["id"] == row["id"])
    assert m["direction"] == PENDING and m["body"] == row["body"]      # מידע על הלקוח — נמסר
    assert "לא התקבל אישור" in m["note"]
    rev = [r for r in exp["review_before_handover"] if r["message_id"] == row["id"]]
    assert len(rev) == 1 and "לא התקבל אישור" in rev[0]["note"]
    assert not rev[0].get("hidden") and rev[0]["pending"] is True
    assert f"sendref:r{rid}" not in str(exp)                           # המזהה הפנימי לא נמסר


def test_normal_out_rows_carry_no_note(svc):
    _approved(svc)
    svc.dispatch()
    cid = _rows(svc, "out")[0]["customer_id"]
    exp = svc.customer_data_export(cid)
    assert exp["messages"] and all("note" not in m for m in exp["messages"])
    assert exp["review_before_handover"] == []
