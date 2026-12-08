"""מנהל 668 (נמצא במסע הדפדפן 667): כרטיס «תשובה לא נשלחה» חסום (`resend_blocked`) הציג בגוף «כשהתקלה תיפתר —
🔁 שלח שוב» מעל ההסבר «התשובה הישנה לא תישלח שוב» — סתירה (והכפתור כבר לא מוצג). עכשיו `/owner/inbox` מחזיר לכרטיס
חסום גוף בלי משפט הרמז. תצוגה בלבד: ה-DB לא משתנה, וכרטיס שאינו חסום שומר על הרמז.
"""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from app.inbox import RESEND_HINT, without_resend_hint
from tests.test_mgr660_send_error_resend import _cards, _failed, api  # noqa: F401 — fixture

ROOT = Path(__file__).resolve().parents[1]


def test_unblocked_card_keeps_hint(api, svc, clock):  # noqa: F811
    _failed(api, svc, clock)
    (card,) = _cards(api)
    assert "resend_blocked" not in card
    assert card["body"].endswith(RESEND_HINT) and "🔁 שלח שוב" in card["body"]


def test_blocked_card_body_has_no_resend_promise(api, svc, clock):  # noqa: F811
    did, _ = _failed(api, svc, clock)
    svc.inbound("sms", "050-1234567", "עזבו, הבעל שלי כבר העביר בהעברה בנקאית אתמול")
    card = next(c for c in _cards(api) if c["message_id"] == f"senderr-draft:{did}")
    assert card["resend_blocked"]
    assert "🔁" not in card["body"] and "כשהתקלה תיפתר" not in card["body"]
    # סיבת הכשל עצמה נשארת
    # הכרעת ראש צוות 8.12: הסיבה נשארת («down»), שם הספק לא (owner_safe)
    assert card["body"].startswith("הטיוטה לא נשלחה: ") and "ספק ה-SMS down" in card["body"]
    assert "019" not in card["body"]


def test_stale_block_also_strips(api, svc, clock):  # noqa: F811
    did, _ = _failed(api, svc, clock)
    clock.now = clock.now + timedelta(hours=97)
    card = next(c for c in _cards(api) if c["message_id"] == f"senderr-draft:{did}")
    assert "4 ימים" in card["resend_blocked"] and "🔁" not in card["body"]


def test_display_only_db_body_unchanged(api, svc, clock):  # noqa: F811
    did, _ = _failed(api, svc, clock)
    svc.inbound("sms", "050-1234567", "כבר שילמתי בהעברה")
    _cards(api)
    row = svc.db.one("SELECT body FROM messages WHERE message_id=?", (f"senderr-draft:{did}",))
    assert row["body"].endswith(RESEND_HINT)


def test_helper_edges():
    assert without_resend_hint(None) is None
    assert without_resend_hint("") == ""
    assert without_resend_hint("גוף אחר «🔁 שלח שוב» באמצע") == "גוף אחר «🔁 שלח שוב» באמצע"
    assert without_resend_hint("x" + RESEND_HINT) == "x"
    # שגיאת ספק שמכילה במקרה את הרמז — רק הסיומת יורדת, פעם אחת
    assert without_resend_hint("a" + RESEND_HINT + RESEND_HINT) == "a" + RESEND_HINT


def test_source_guards():
    inbox = (ROOT / "app" / "inbox.py").read_text(encoding="utf-8")
    assert inbox.count("כשהתקלה תיפתר") == 1 and "{RESEND_HINT}" in inbox   # מקור אחד לנוסח
    main = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    assert "without_resend_hint(source_wording(" in main
