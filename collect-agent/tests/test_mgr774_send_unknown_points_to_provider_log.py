"""מנהל 774 (ה«לידיעה» של 773): כרטיס «שליחה נקטעה באמצע» אמר «בדקו ב«יומן יוצאים» לפני שליחה ידנית». אבל
ההודעה נרשמת ביומן היוצאים של גבי רק **אחרי** שהספק החזיר תשובה (`sender.send` ⇒ `_log_out`). נפילה בדיוק
בחלון הזה: ההודעה יצאה ללקוח, ביומן של גבי אין אותה. בעל העסק בודק, לא מוצא, שולח ידנית ⇒ הלקוח מקבל פעמיים.
עכשיו: הכרטיס (תזכורת ותשובה) וההודעה «כבר אושרה» אומרים שהיומן של גבי אולי לא מציג אותה, ומפנים גם ליומן
ההודעות של ספק ה-SMS/המייל — אותה הפניה כמו 661 / 773. נוסח לבעל העסק בלבד; אין שינוי לוגיקה.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from app.inbox import _DRAFT_DECIDED_HE
from app.policy import TZ
from app.service import _NOT_PENDING_HE
from tests.test_no_silent_draft_drop import _approved_reply_at_night, api  # noqa: F401 — fixture

ROOT = Path(__file__).resolve().parent.parent
PROVIDER = "ספק ה-SMS/המייל"


class _Crash(BaseException):
    """התהליך נפל (kill / הפסקת חשמל) אחרי שהספק קיבל את ההודעה ולפני שגבי רשמה אותה.
    BaseException: מסלול התשובות תופס `Exception` כשגיאת שליחה רגילה — נפילת תהליך לא עוברת שם."""


def _card(svc, mid) -> str:
    return svc.db.one("SELECT body FROM messages WHERE message_id=? AND intent='send_unknown' "
                      "AND needs_owner=1", (mid,))["body"]


def _crash_after_delivery(svc):
    real = svc.sender.send
    delivered = []

    def send(msg):
        real(msg)                  # הספק קיבל — ההודעה בדרך ללקוח
        delivered.append(msg)
        raise _Crash               # …ואז נפילה, לפני _log_out
    svc.sender.send = send
    return real, delivered


def test_reminder_cut_after_delivery_is_missing_from_gabi_outbox_and_card_says_so(svc, clock):
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    real, delivered = _crash_after_delivery(svc)
    try:
        with pytest.raises(_Crash):
            svc.dispatch()
    finally:
        svc.sender.send = real
    assert len(delivered) == 1                                   # הודעה אחת יצאה ללקוח
    # הסיבה לשינוי, כעובדה: ביומן היוצאים של גבי אין אותה
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE direction='out'")["n"] == 0
    svc._recover_stuck_sends(clock.now + timedelta(minutes=31))
    assert svc._reminder(rid)["status"] == "send_unknown"
    body = _card(svc, f"sendunk:{rid}")
    assert "לא תישלח שוב אוטומטית" in body                       # ההבטחה הקיימת נשארת
    assert PROVIDER in body and "אולי לא נרשמה" in body
    assert "יומן יוצאים" in body                                 # עדיין שווה בדיקה: מה שכן נרשם נמצא שם


def test_draft_cut_after_delivery_is_missing_from_gabi_outbox_and_card_says_so(api, svc, clock):  # noqa: F811
    did = _approved_reply_at_night(api, svc, clock)
    clock.now = datetime(2026, 11, 9, 9, 0, tzinfo=TZ)
    before = svc.db.one("SELECT COUNT(*) n FROM messages WHERE direction='out'")["n"]
    real, delivered = _crash_after_delivery(svc)
    try:
        with pytest.raises(_Crash):
            svc.inbox._try_send(did)
    finally:
        svc.sender.send = real
    assert len(delivered) == 1
    assert svc.db.one("SELECT COUNT(*) n FROM messages WHERE direction='out'")["n"] == before
    clock.now += timedelta(minutes=31)
    svc.inbox._recover_stuck_drafts()
    assert svc.db.one("SELECT status FROM drafts WHERE id=?", (did,))["status"] == "send_unknown"
    body = _card(svc, f"sendunk-draft:{did}")
    assert "לא תישלח שוב אוטומטית" in body
    assert PROVIDER in body and "אולי לא נרשמה" in body


def test_already_approved_messages_point_to_provider_too():
    for text in (_NOT_PENDING_HE["send_unknown"], _DRAFT_DECIDED_HE["send_unknown"]):
        assert "נקטעה באמצע" in text and PROVIDER in text


def test_ui_labels_point_to_provider_too():
    """שלושת המקומות בממשק שמציגים את המצב: כותרת הכרטיס, סטטוס ב-/ui, והרמז בטבלת החשבוניות."""
    notices = (ROOT / "web/src/lib/notices.ts").read_text(encoding="utf-8")
    title = re.search(r"^\s{2}send_unknown: \{ icon: '[^']*', title: '([^']*)'", notices, re.M).group(1)
    assert PROVIDER in title
    ui = (ROOT / "app/ui.html").read_text(encoding="utf-8")
    assert PROVIDER in re.search(r'send_unknown:"([^"]*)"', ui).group(1)           # מפת STATUS
    assert PROVIDER in re.search(r'"send_unknown":\{"icon":"[^"]*","title":"([^"]*)"', ui).group(1)   # NT המסונכרן
    inv = (ROOT / "web/src/lib/stats.ts").read_text(encoding="utf-8")   # מנהל 778: הנוסח עבר ל-cutSentCell
    assert PROVIDER in re.search(r"title: '(השליחה האחרונה נקטעה באמצע\. [^']*)'", inv).group(1)
