"""מבקר 488 · XXXXXXXXX: ניטור עבודת הבוקר ירוק לנצח אחרי ריצה אחת עם שעון עתידי.

`morning.check` בוחר את השורה האחרונה ב-`ORDER BY at DESC` ומחשב `age = now - at`. ריצה אחת כששעון השרת
קפץ קדימה (NTP שגוי, VM ששוחזר) כותבת `at` בעתיד ⇒ היא תמיד «האחרונה», age שלילי ⇒ `age > max_hours`
לעולם לא מתקיים ⇒ «עבודת הבוקר רצה» גם כשה-cron נעצר לגמרי. אותו דפוס נסגר בגיבויים (מנהל 738,
`backup.FUTURE_SKEW_HOURS`) — כאן הוא פתוח. מצופה: חותמת מעבר לסטייה סבירה ⇒ התראה, לא ירוק.
"""
from datetime import datetime, timedelta

import pytest

from app import morning
from app.policy import TZ


@pytest.mark.xfail(strict=True, reason="XXXXXXXXX: חותמת עתידית ב-morning_runs משתיקה את הניטור")
def test_future_run_does_not_silence_monitor(svc):
    now = datetime(2026, 12, 10, 7, 30, tzinfo=TZ)
    morning.run_morning(svc, now + timedelta(days=31))   # שעון השרת קפץ חודש קדימה, ריצה אחת
    # השעון תוקן, ה-cron נעצר — לא רצה אף עבודת בוקר מאז
    ok, msg = morning.check(svc.db, now=now + timedelta(days=3))
    assert not ok, msg
