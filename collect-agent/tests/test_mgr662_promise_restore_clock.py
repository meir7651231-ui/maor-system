"""מנהל 662 · מבקר 423 GGGGGGG 🟡 — השהיית הבטחה אוטומטית ושחזור מגיבוי.

הבאג: «אשלם ב-20 לחודש» ⇒ paused_reason='promise:until=…' נרשם ביומן, אבל `holds_apply` זרק אותו אם המועד עבר
**לפי שעון-הקיר** (datetime.now) — לא לפי שעון השירות. כשהשעונים לא זהים (שעון מוזרק/סטייה/שחזור לתאריך אחר)
הבטחה בתוקף נעלמה ⇒ תזכורת נבנתה ללקוחה לפני המועד שהבטיחה. עכשיו holds_apply מחיל תמיד, ו-release_expired_pauses
(שעון השירות) משחרר הבטחה שפגה בסבב התכנון הבא. כרטיס «בדקו» להבטחה אומר שהיא משתחררת לבד.
"""
from __future__ import annotations

from datetime import timedelta

from app import restore_guard
from tests.test_critic_round423_restore_mid_conversation import _reminders_to_1, _restored_after


def test_promise_kept_after_restore(svc, clock, tmp_path):
    s2 = _restored_after(svc, clock, tmp_path, "אשלם ב-20 לחודש")
    assert (s2.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"] or "").startswith(
        "promise:until=")
    assert not _reminders_to_1(s2)


def test_expired_promise_released_by_service_clock(svc, clock, tmp_path):
    s2 = _restored_after(svc, clock, tmp_path, "אשלם ב-20 לחודש")
    until = s2.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"].split(":until=", 1)[1]
    while clock().date().isoformat() < until:
        clock.now += timedelta(days=1)
    assert s2.inbox.release_expired_pauses() == 1   # מה ש-plan() מריץ (אחרי שער הניסיון)
    assert s2.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"] is None
    assert s2.db.one("SELECT 1 FROM audit WHERE action='pause_expired'") is not None


def test_holds_apply_has_no_wall_clock_drop():
    import inspect
    src = inspect.getsource(restore_guard.holds_apply)
    assert "datetime.now().date()" not in src and "<= today" not in src


def test_promise_card_says_auto_release(svc, clock, tmp_path):
    s2 = _restored_after(svc, clock, tmp_path, "אשלם ב-20 לחודש")
    body = s2.db.one("SELECT body FROM messages WHERE intent=?", (restore_guard.RESTORED_HOLD_CARD,))["body"]
    assert "הבטחת תשלום" in body and "חוזרות לבד" in body and "עד שתשחררו" not in body


def test_sensitive_card_wording_unchanged(svc, clock, tmp_path):
    s2 = _restored_after(svc, clock, tmp_path, "אני במצוקה")
    body = s2.db.one("SELECT body FROM messages WHERE intent=?", (restore_guard.RESTORED_HOLD_CARD,))["body"]
    assert "עד שתשחררו את ההשהיה" in body
