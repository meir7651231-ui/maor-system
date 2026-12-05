"""מנהל 591 · סגירת YYYY (מבקר 381): כשלון לא מנקה נעילה — גם בנעילת (מייל, IP) של `_fail_ip`.

ניסיון שעבר את בדיקת הנעילה לפני שניסיון מקביל מאותו IP נעל, כתב `ELSE NULL` ⇒ הנעילה נמחקה מיד.
"""
import contextlib
from datetime import timedelta

from app.users import MAX_FAILS, Users, _lock_key

PW = "correct-horse-battery-9"
EMAIL = "a@s.example"
IP = "10.0.0.9"


def _ip_lock(svc):
    r = svc.db.one("SELECT locked_until FROM login_locks WHERE email=? AND ip=?", (_lock_key(EMAIL), IP))
    return r and r["locked_until"]


def test_inflight_failure_keeps_fresh_ip_lock(svc, monkeypatch):
    u = Users(svc.db, svc.clock)
    u.create(EMAIL, "א", PW)
    for _ in range(MAX_FAILS - 1):
        assert u.login(EMAIL, "wrong", "000000", ip=IP) is None
    assert not _ip_lock(svc)
    real_x, fired = svc.db.x, []

    def x(sql, *a, **k):
        if sql.startswith("INSERT INTO login_locks") and not fired:
            fired.append(1)   # ניסיון מקביל מאותו IP מסיים ונועל לפני הכתיבה של הראשון
            with contextlib.suppress(Exception):
                u.login(EMAIL, "wrong", "000000", ip=IP)
        return real_x(sql, *a, **k)
    monkeypatch.setattr(svc.db, "x", x)
    assert u.login(EMAIL, "wrong", "000000", ip=IP) is None
    assert fired and _ip_lock(svc), "ניסיון שבדרך מחק את נעילת ה-IP"
    assert u.ip_locked_for(EMAIL, IP) > 0


def test_expired_lock_then_success_clears_and_counts_restart(svc):
    u = Users(svc.db, svc.clock)
    u.create(EMAIL, "א", PW)
    for _ in range(MAX_FAILS):
        u.login(EMAIL, "wrong", "000000", ip=IP)
    assert u.ip_locked_for(EMAIL, IP) > 0
    svc.clock.now += timedelta(hours=2)
    assert u.ip_locked_for(EMAIL, IP) == 0          # חותמת עבר = לא נעול
    assert u.login(EMAIL, "wrong", "000000", ip=IP) is None
    assert u.ip_locked_for(EMAIL, IP) == 0          # כשלון בודד אחרי פקיעה — לא נועל מחדש
