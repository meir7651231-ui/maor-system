"""מבקר סבב 484: SSSSSSSSS עדיין פתוח + שאר נקודות `compare_digest` + גיבוי עם חותמת עתידית.

נבדק [מאומת]:
  ✗ SSSSSSSSS (483) עדיין פתוח — אין commit תיקון; ה-xfail עדיין נכשל ב-`assert 500 == 401`.
  ℹ️ אותה משפחה, משטח נוסף: `app/security.py` → `verify_webhook` / `verify_twilio` — `hmac.compare_digest` על str מול
    כותרת חתימה לא-ASCII («sha256=é», «\xff») זורק TypeError ⇒ POST /inbound ו-/conversation/inbound
    (`owner_or_signed`) ⇒ 500 במקום 401. בלי אורקל-סוד (נבדק לפני הסוד) — להכניס לאותו תיקון של SSSSSSSSS.
    שאר הנקודות תקינות: webhooks בפרמטר `k` משווים bytes (utf-8) ✓; orbit_connect / orbit_entitlement מסננים
    `^[A-Za-z0-9_-]+$` לפני `encode("ascii")` ✓; users.py משווה hex ✓.
  🟡 TTTTTTTTT · app/backup.py → check_fresh (ו-rotate_backups):
    גיבוי שחותמת השם שלו בעתיד (שעון מערכת שקפץ פעם אחת, NTP שגוי — «gabi-20991231T020000Z.gbk») ⇒
    `check_fresh` מחזיר (True, «הגיבוי האחרון בן -640413 שעות») לנצח — גם כשה-cron נעצר והגיבויים האמיתיים הפסיקו.
    זו בדיוק הבדיקה שנועדה לתפוס cron שנעצר (critic 11.2). בנוסף `rotate_backups` מחשיב אותו «החדש ביותר»:
    הוא לעולם לא נמחק (מדיניות 30 יום / PRIVACY §10) ותופס מקום ב-keep. צפוי: חותמת עתידית (מעבר לסטייה סבירה)
    ⇒ לא נחשבת טרייה (`check_fresh` ⇒ False עם הסבר), והטריות נמדדת מהגיבוי האחרון שאינו בעתיד.
"""
from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.backup import check_fresh, rotate_backups

NOW = datetime(2026, 12, 10, 5, 0, tzinfo=UTC)


def _dir(tmp_path, *names):
    for n in names:
        (tmp_path / n).write_bytes(b"x")
    return tmp_path


def test_fresh_backup_is_fresh(tmp_path):
    assert check_fresh(_dir(tmp_path, "gabi-20261210T020000Z.gbk"), now=NOW)[0] is True


def test_stale_backup_is_stale(tmp_path):
    assert check_fresh(_dir(tmp_path, "gabi-20261001T020000Z.gbk"), now=NOW)[0] is False


@pytest.mark.parametrize("future", ["gabi-20991231T020000Z.gbk", "gabi-20270610T020000Z.gbk"])
def test_future_stamp_not_fresh(tmp_path, future):
    ok, _msg = check_fresh(_dir(tmp_path, "gabi-20261001T020000Z.gbk", future), now=NOW)
    assert ok is False


# ---- מנהל 738: סגירת TTTTTTTTT ----

def test_future_stamp_message_names_file_and_real_age(tmp_path):
    ok, msg = check_fresh(_dir(tmp_path, "gabi-20261210T020000Z.gbk", "gabi-20991231T020000Z.gbk"), now=NOW)
    assert ok is False                                   # גם כשיש גיבוי טרי אמיתי: הקובץ העתידי דורש טיפול
    assert "gabi-20991231T020000Z.gbk" in msg and "בן 3 שעות" in msg


def test_only_future_stamp_not_fresh(tmp_path):
    ok, msg = check_fresh(_dir(tmp_path, "gabi-20991231T020000Z.gbk"), now=NOW)
    assert ok is False and "אין אף גיבוי שאינו בעתיד" in msg


def test_small_clock_skew_is_still_fresh(tmp_path):
    ok, msg = check_fresh(_dir(tmp_path, "gabi-20261210T053000Z.gbk"), now=NOW)   # 30 דקות קדימה
    assert ok is True and "-" not in msg


def test_rotate_ignores_future_stamp(tmp_path):
    """הקובץ העתידי לא תופס מקום ב-keep, לא מגן על עצמו כ«חדש ביותר», ולא נמחק אוטומטית."""
    d = _dir(tmp_path, "gabi-20261001T020000Z.gbk", "gabi-20261209T020000Z.gbk",
             "gabi-20261210T020000Z.gbk", "gabi-20991231T020000Z.gbk")
    gone = rotate_backups(d, keep=2, now=NOW)
    assert [p.name for p in gone] == ["gabi-20261001T020000Z.gbk"]
    assert sorted(p.name for p in d.iterdir()) == [
        "gabi-20261209T020000Z.gbk", "gabi-20261210T020000Z.gbk", "gabi-20991231T020000Z.gbk"]


def test_rotate_keeps_newest_real_backup_despite_future_one(tmp_path):
    """היה: העתידי היה «החדש ביותר» ⇒ הגיבוי האמיתי היחיד (בן 70 יום) נמחק לפי גיל."""
    d = _dir(tmp_path, "gabi-20261001T020000Z.gbk", "gabi-20991231T020000Z.gbk")
    assert rotate_backups(d, keep=14, now=NOW) == []
    assert (d / "gabi-20261001T020000Z.gbk").exists()
