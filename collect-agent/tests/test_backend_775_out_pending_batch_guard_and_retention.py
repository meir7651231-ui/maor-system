"""BACKLOG מנהל 775 ℹ️ — שני הסעיפים שנשארו פתוחים בשורת ה«בדרך» (`direction='out_pending'`).

(ב) שליחה מתוך `db.batch()`: ה-INSERT של שורת ה«בדרך» לא נכתב ל-commit עד סוף הבלוק ⇒ נפילה באמצע הקריאה לספק =
    הודעה שאולי יצאה בלי זכר — בדיוק מה ש-775 סגר. היום אין כזאת; עכשיו זו שגיאה **לפני** הקריאה לספק (שום הודעה לא
    יוצאת). מחוץ ל-batch — בלי שינוי.
(ג) «שורות בדרך ישנות לא נמחקות לעולם — האם צריך תקרה?» — נבדק: תוכן השורה (גוף + payload) מתרוקן בהתממה של ר-10
    יחד עם שאר הודעות הלקוח, כמו שורות 'out'. השורה עצמה (מטא-דאטה בלי תוכן) נשארת כראיה, כמו שורות 'out'. אין צורך
    בתקרה נפרדת: מחיקת ראיה לשליחה שאולי יצאה הייתה גרועה יותר.
"""
from __future__ import annotations

import re
from datetime import timedelta

import pytest

from app.service import _iso
from tests.test_mgr775_out_pending_before_provider_call import PENDING, _approved, _rows, _swap_send


def test_send_inside_batch_fails_before_provider_and_nothing_is_written(svc):
    _approved(svc)
    calls = []
    real = _swap_send(svc, lambda r, msg: calls.append(msg) or r(msg))
    try:
        with pytest.raises(RuntimeError, match="db.batch"), svc.db.batch():
            svc.dispatch()
    finally:
        svc.sender.send = real
    assert calls == [], "הספק נקרא מתוך batch"
    assert _rows(svc, PENDING) == [] and _rows(svc, "out") == []


def test_send_outside_batch_unchanged(svc):
    _approved(svc)
    svc.dispatch()
    assert _rows(svc, "out") and _rows(svc, PENDING) == []
    assert not svc.db.in_batch


def test_in_batch_flag_tracks_nesting(svc):
    assert not svc.db.in_batch
    with svc.db.batch():
        assert svc.db.in_batch
        with svc.db.batch():
            assert svc.db.in_batch
        assert svc.db.in_batch
    assert not svc.db.in_batch


def test_guard_sits_before_the_provider_call_in_source():
    src = open("app/service.py", encoding="utf-8").read()
    body = re.search(r"def _log_out_begin\(.*?\n(?=    def )", src, re.S).group(0)
    assert body.index("self.db.in_batch") < body.index("INSERT INTO messages")


def test_stale_out_pending_content_is_emptied_by_retention_purge(svc):
    _approved(svc)

    class _Crash(BaseException):
        pass

    def crash(real, msg):
        raise _Crash
    real = _swap_send(svc, crash)
    try:
        with pytest.raises(_Crash):
            svc.dispatch()
    finally:
        svc.sender.send = real
    pend = _rows(svc, PENDING)
    assert pend and pend[0]["body"], "לא נוצרה שורת «בדרך» לבדיקה"
    cid = pend[0]["customer_id"]
    old = _iso(svc.clock() - timedelta(days=200))
    svc.db.x("UPDATE invoices SET status='closed', closed_at=? WHERE customer_id=?", (old, cid))
    svc.db.x("UPDATE messages SET created_at=? WHERE customer_id=?", (old, cid))
    svc.purge_closed()
    after = _rows(svc, PENDING)
    assert after and all(r["body"] == "" and r["payload"] is None for r in after), after
    assert svc.db.one("SELECT purged_at FROM customers WHERE id=?", (cid,))["purged_at"]
