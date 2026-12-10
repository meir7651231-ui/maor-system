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

from app.backup import check_fresh

NOW = datetime(2026, 12, 10, 5, 0, tzinfo=UTC)


def _dir(tmp_path, *names):
    for n in names:
        (tmp_path / n).write_bytes(b"x")
    return tmp_path


def test_fresh_backup_is_fresh(tmp_path):
    assert check_fresh(_dir(tmp_path, "gabi-20261210T020000Z.gbk"), now=NOW)[0] is True


def test_stale_backup_is_stale(tmp_path):
    assert check_fresh(_dir(tmp_path, "gabi-20261001T020000Z.gbk"), now=NOW)[0] is False


@pytest.mark.xfail(strict=True, reason="מבקר 484 TTTTTTTTT — גיבוי בחותמת עתידית ⇒ check_fresh טרי לנצח")
@pytest.mark.parametrize("future", ["gabi-20991231T020000Z.gbk", "gabi-20270610T020000Z.gbk"])
def test_future_stamp_not_fresh(tmp_path, future):
    ok, _msg = check_fresh(_dir(tmp_path, "gabi-20261001T020000Z.gbk", future), now=NOW)
    assert ok is False
