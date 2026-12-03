"""תוסף pytest לסריקת פצצות-זמן (הפעלה 584).

מריץ את כל הסוויטה כשהשעון (datetime/time/date) מוזז קדימה ב-`GABI_TIME_SHIFT_DAYS` ימים. בדיקה שעוברת היום
ונכשלת בעוד חודש/שנה = קוד או בדיקה שקוראים לשעון אמיתי במקום ל-`now`/`clock`/`today` מוזרק.

מגבלה ידועה: mtime של קבצים (מערכת-הקבצים) לא מוזז — בדיקה שמשווה mtime ל-time.time() תיכשל בשקר.
הפעלה: scripts/time_sweep.sh (לא חלק מה-CI — time-machine אינו בקובץ-הנעילה).
"""
import datetime as dt
import os

_traveller = None


def pytest_configure(config):
    global _traveller
    days = int(os.environ.get("GABI_TIME_SHIFT_DAYS", "0") or 0)
    if not days:
        return
    import time_machine

    target = dt.datetime.now(dt.UTC) + dt.timedelta(days=days)
    _traveller = time_machine.travel(target, tick=True)
    _traveller.start()


def pytest_report_header(config):
    days = os.environ.get("GABI_TIME_SHIFT_DAYS")
    if days:
        return f"⏩ סריקת פצצות-זמן: השעון מוזז +{days} ימים ({dt.date.today().isoformat()})"


def pytest_unconfigure(config):
    if _traveller is not None:
        _traveller.stop()
