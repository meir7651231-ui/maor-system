"""backend · מבקר 432 · RRRRRRR (🟠, 7.12) — השלמות למבחן המבקר.

`audit.at` / `created_at` = מחרוזת בשעון ישראל עם היסט (+03:00 / +02:00). בלילה של המעבר לשעון חורף (25.10.2026,
01:00–02:00 חוזרת) השוואת מחרוזות הפוכה מהזמן. תוקן: «האחרון» לפי id, השוואות זמן ב-julianday (מנרמל ל-UTC).
כאן: (1) כרטיס דחוף **בלי לקוח** (שולח זר) שנבלע ב-throttle באותו לילה ⇒ מייל השלמה; (2) תקרת 8 ביום נספרת לפי
זמן אמיתי גם כשהחלון חוצה את המעבר; (3) בקרה: כרטיס שנוצר **לפני** המייל האחרון לא מפעיל השלמה.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.policy import TZ
from tests.test_urgent_owner_email import _owner_mails

DST = datetime(2026, 10, 24, 22, 55, tzinfo=UTC)   # = 01:55+03:00; +10 דק׳ = 01:05+02:00


def _at(clock, start, minutes):
    clock.now = (start + timedelta(minutes=minutes)).astimezone(TZ)


def test_orphan_card_swallowed_on_dst_night_gets_flush(svc, clock):
    svc.sync()
    _at(clock, DST, 0)
    svc.inbound("sms", "0501234567", "אני רוצה למות")          # מייל מיידי
    _at(clock, DST, 10)
    svc.inbound("sms", "054-9999999", "אני במצוקה")            # שולח זר ⇒ כרטיס בלי לקוח, נבלע ב-throttle
    assert svc.db.one("SELECT created_at FROM messages WHERE intent='unknown_sender_urgent'")["created_at"] \
        .endswith("+02:00")
    _at(clock, DST, 45)
    svc.dispatch()
    assert len(_owner_mails(svc)) == 2


def test_day_cap_counts_real_time_across_dst(svc, clock):
    """תקרה יומית: מיילים לפני המעבר (+03:00) נספרים בחלון 24 השעות גם כשהעכשיו ב-+02:00 — והחלון לא «נמתח» בשעה."""
    svc.sync()
    sent_at = [DST - timedelta(hours=h) for h in (23, 20, 16, 12, 8, 5, 3, 1)]   # 8 מיילים ב-24 השעות לפני הלילה
    for t in sent_at:
        svc.db.x("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                 (t.astimezone(TZ).isoformat(timespec="seconds"), "system", "urgent_owner_email_sent", "{}"))
    _at(clock, DST, 10)                                         # 01:05+02:00 — עדיין בתוך 24 שעות מכולם
    assert svc.email_owner_urgent("distress") == "throttled"
    _at(clock, DST, 23 * 60 + 1)                                # המייל הראשון (‎-23h) יצא מהחלון ⇒ יש מקום
    assert svc.email_owner_urgent("distress") == "sent"


def test_card_older_than_last_mail_no_flush_on_dst_night(svc, clock):
    """בקרה: throttle שנרשם, אבל הכרטיס היחיד נוצר **לפני** המייל האחרון ⇒ אין השלמה (לא ספאם)."""
    svc.sync()
    _at(clock, DST, -5)
    svc.inbound("sms", "054-9999999", "אני במצוקה")             # 01:50+03:00 ⇒ מייל
    _at(clock, DST, 1)
    svc.inbound("sms", "054-8888888", "אני במצוקה")             # 01:56+03:00 ⇒ throttled
    svc.owner_message_done(svc.db.one("SELECT id FROM messages WHERE body='אני במצוקה' ORDER BY id DESC")["id"],
                           "owner")                             # הכרטיס שנבלע טופל
    _at(clock, DST, 45)
    before = len(_owner_mails(svc))
    svc.dispatch()
    assert len(_owner_mails(svc)) == before
