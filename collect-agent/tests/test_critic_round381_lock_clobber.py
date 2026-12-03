"""גבי מבקר סבב 381 · YYYY 🟠 — תקיפת 590: ניסיון מקביל מוחק נעילה שזה עתה נקבעה.

590 העביר את ספירת הכשלונות לתוך ה-UPDATE (`fails+1`) ⇒ ניסיונות מקבילים נספרים כולם ✓. אבל
`app/users.py` → `login` כותב `locked_until = CASE WHEN fails+1>=50 THEN ? ELSE NULL END`: ניסיון שעבר את
בדיקת הנעילה (שורה «u['locked_until'] > now») **לפני** שניסיון אחר נעל, מגיע ל-UPDATE אחרי הנעילה ⇒
`fails` כבר 0 ⇒ ELSE ⇒ `locked_until=NULL` ⇒ הנעילה הגלובלית (התקפה מבוזרת, critic 16) נמחקת מיד.
בהתקפה מקבילה (bcrypt/scrypt איטי ⇒ תמיד יש ניסיונות בדרך) הנעילה לא מחזיקה. אותו דפוס ב-`_fail_ip`
(`login_locks`, ELSE NULL). הצעה: `ELSE locked_until` (לא לנקות נעילה בכשלון).
"""
import contextlib

import pytest

from app.users import MAX_FAILS_GLOBAL, Users

PW = "correct-horse-battery-9"


def _setup(svc):
    u = Users(svc.db, svc.clock)
    u.create("a@s.example", "א", PW)
    svc.db.x("UPDATE users SET fails=? WHERE email='a@s.example'", (MAX_FAILS_GLOBAL - 1,))
    return u


def _locked(svc):
    return svc.db.one("SELECT locked_until FROM users WHERE email='a@s.example'")["locked_until"]


def test_590_sequential_global_lock(svc):
    u = _setup(svc)
    assert u.login("a@s.example", "wrong", "000000", ip="10.0.0.1") is None
    assert _locked(svc) is not None


@pytest.mark.xfail(strict=True, reason="YYYY: ELSE NULL בכשלון מנקה נעילה שניסיון מקביל קבע")
def test_inflight_failure_keeps_fresh_lock(svc, monkeypatch):
    u = _setup(svc)
    real_x, fired = svc.db.x, []

    def x(sql, *a, **k):
        if sql.startswith("UPDATE users SET fails=CASE") and not fired:
            fired.append(1)   # ניסיון ב׳ (IP אחר) מסתיים ונועל לפני שהכתיבה של א׳ מגיעה
            with contextlib.suppress(Exception):
                u.login("a@s.example", "wrong", "000000", ip="10.0.0.2")
        return real_x(sql, *a, **k)
    monkeypatch.setattr(svc.db, "x", x)
    assert u.login("a@s.example", "wrong", "000000", ip="10.0.0.1") is None
    assert _locked(svc) is not None
