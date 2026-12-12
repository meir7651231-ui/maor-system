"""מבקר 488 · XXXXXXXXX: ניטור עבודת הבוקר ירוק לנצח אחרי ריצה אחת עם שעון עתידי.

`morning.check` בוחר את השורה האחרונה ב-`ORDER BY at DESC` ומחשב `age = now - at`. ריצה אחת כששעון השרת
קפץ קדימה (NTP שגוי, VM ששוחזר) כותבת `at` בעתיד ⇒ היא תמיד «האחרונה», age שלילי ⇒ `age > max_hours`
לעולם לא מתקיים ⇒ «עבודת הבוקר רצה» גם כשה-cron נעצר לגמרי. אותו דפוס נסגר בגיבויים (מנהל 738,
`backup.FUTURE_SKEW_HOURS`) — כאן הוא פתוח. מצופה: חותמת מעבר לסטייה סבירה ⇒ התראה, לא ירוק.
"""
from datetime import datetime, timedelta

from app import morning
from app.policy import TZ


def test_future_run_does_not_silence_monitor(svc):
    now = datetime(2026, 12, 10, 7, 30, tzinfo=TZ)
    morning.run_morning(svc, now + timedelta(days=31))   # שעון השרת קפץ חודש קדימה, ריצה אחת
    # השעון תוקן, ה-cron נעצר — לא רצה אף עבודת בוקר מאז
    ok, msg = morning.check(svc.db, now=now + timedelta(days=3))
    assert not ok, msg


# --- מנהל 742: הסגירה ---

NOW = datetime(2026, 12, 10, 7, 30, tzinfo=TZ)


def _days(svc):
    return [r["day"] for r in svc.db.q("SELECT day FROM morning_runs ORDER BY day")]


def test_future_alert_names_day_and_last_real_run(svc):
    morning.run_morning(svc, NOW)
    morning.run_morning(svc, NOW + timedelta(days=31))
    ok, msg = morning.check(svc.db, now=NOW + timedelta(hours=5))
    assert not ok
    assert "2027-01-10" in msg and "2026-12-10" in msg and "לפני 5 שעות" in msg
    assert "-" not in msg.replace("2027-01-10", "").replace("2026-12-10", "")   # אין גיל שלילי


def test_only_future_run_says_no_real_run(svc):
    morning.run_morning(svc, NOW + timedelta(days=31))
    ok, msg = morning.check(svc.db, now=NOW)
    assert not ok and "אין אף ריצה שאינה בעתיד" in msg


def test_next_real_run_drops_future_row_and_monitor_recovers(svc):
    morning.run_morning(svc, NOW)
    morning.run_morning(svc, NOW + timedelta(days=31))
    out = morning.run_morning(svc, NOW + timedelta(days=1))    # השעון תוקן, ה-cron רץ למחרת
    assert out["status"] in ("ok", "closed_day") and not out.get("already_ran")
    assert _days(svc) == ["2026-12-10", "2026-12-11"]
    ok, msg = morning.check(svc.db, now=NOW + timedelta(days=1, hours=1))
    assert ok, msg
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='morning_future_rows_dropped'")["n"] == 1


def test_future_day_is_not_skipped_when_it_really_arrives(svc):
    """בלי הניקוי: ביום שהשעון השגוי «כבר הריץ» עבודת הבוקר הייתה מחזירה already_ran ולא מסנכרנת."""
    far = NOW + timedelta(days=31)
    morning.run_morning(svc, far)
    morning.run_morning(svc, NOW + timedelta(days=1))
    out = morning.run_morning(svc, far)
    assert not out.get("already_ran")


def test_small_skew_within_tolerance_is_not_future(svc):
    morning.run_morning(svc, NOW + timedelta(minutes=50))
    ok, msg = morning.check(svc.db, now=NOW)
    assert ok, msg


def test_same_day_future_row_is_kept_by_run(svc):
    """ריצה חוזרת באותו יום לא מוחקת את שורת היום (גם אם החותמת מקדימה בכמה שעות) — אידמפוטנטי ליום."""
    morning.run_morning(svc, NOW + timedelta(hours=5))
    out = morning.run_morning(svc, NOW)
    assert out.get("already_ran") and _days(svc) == ["2026-12-10"]


def test_past_rows_never_dropped(svc):
    for d in (0, 1, 2):
        morning.run_morning(svc, NOW + timedelta(days=d))
    assert _days(svc) == ["2026-12-10", "2026-12-11", "2026-12-12"]
    assert svc.db.one("SELECT COUNT(*) n FROM audit WHERE action='morning_future_rows_dropped'")["n"] == 0


def test_stale_still_alerts_and_fresh_still_ok(svc):
    morning.run_morning(svc, NOW)
    assert morning.check(svc.db, now=NOW + timedelta(hours=25))[0]
    ok, msg = morning.check(svc.db, now=NOW + timedelta(hours=27))
    assert not ok and "ה-cron נעצר" in msg


def test_latest_is_by_time_not_by_string(svc):
    """«08:00+05:00» (= 05:00 ישראל) ממוין כמחרוזת אחרי «07:30+02:00», אבל קדם לו; הטריות לפי זמן אמיתי."""
    morning.run_morning(svc, NOW)
    svc.db.x("INSERT INTO morning_runs(day,at,status,summary) "
             "VALUES('2026-12-09','2026-12-10T08:00:00+05:00','sync_failed','{}')")
    ok, msg = morning.check(svc.db, now=NOW + timedelta(hours=1))
    assert ok and "2026-12-10" in msg


def test_naive_and_corrupt_at_do_not_crash(svc):
    morning._ensure_table(svc.db)
    svc.db.x("INSERT INTO morning_runs(day,at,status,summary) VALUES('2026-12-08','לא תאריך','ok','{}')")
    ok, msg = morning.check(svc.db, now=NOW)
    assert not ok and "פגומה" in msg
    svc.db.x("INSERT INTO morning_runs(day,at,status,summary) VALUES('2026-12-10','2026-12-10T07:00:00','ok','{}')")
    ok, msg = morning.check(svc.db, now=NOW)
    assert ok, msg
    morning.run_morning(svc, NOW + timedelta(days=1))   # שורה פגומה לא מפילה את הריצה ולא נמחקת
    assert "2026-12-08" in _days(svc)
