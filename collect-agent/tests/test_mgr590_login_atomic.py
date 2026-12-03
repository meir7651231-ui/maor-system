"""מנהל 590 · סריקת check-then-write ב-`Users.login` (המשך 587–589).

1. קוד TOTP חד-פעמי גם במקביל: שתי התחברויות עם אותו קוד קראו totp_last ישן ושתיהן קיבלו סשן.
2. מונה כשלונות לחשבון ול-(חשבון, IP): שני כשלונות מקבילים שקראו fails=N כתבו N+1 — ניחוש נספר חלקית.
המקביליות מדומה בשזירה: הבקשה השנייה רצה במלואה מתוך totp.verify של הראשונה (אחרי שהראשונה קראה).
"""
from app import totp
from app import users as users_mod
from app.users import MAX_FAILS, Users, _lock_key

PW = "correct-horse-battery-9"
EMAIL = "a@s.example"


def _setup(svc):
    u = Users(svc.db, svc.clock)
    reg = u.create(EMAIL, "א", PW)
    return u, reg


def _code(svc, reg):
    return totp.code_at(reg["totp_secret"], svc.clock().timestamp())


def _nest_once(monkeypatch, inner):
    real = users_mod.totp.verify
    state = {"done": False}

    def hooked(*a, **kw):
        if not state["done"]:
            state["done"] = True
            inner()
        return real(*a, **kw)
    monkeypatch.setattr(users_mod.totp, "verify", hooked)


def _sessions(svc):
    return svc.db.one("SELECT COUNT(*) c FROM sessions")["c"]


def test_same_totp_code_concurrent_only_one_session(svc, monkeypatch):
    u, reg = _setup(svc)
    code = _code(svc, reg)
    got = {}
    _nest_once(monkeypatch, lambda: got.setdefault("inner", u.login(EMAIL, PW, code, "1.1.1.1")))
    outer = u.login(EMAIL, PW, code, "2.2.2.2")
    assert got["inner"] is not None
    assert outer is None, "אותו קוד TOTP נוצל פעמיים במקביל"
    assert _sessions(svc) == 1


def test_sequential_login_unchanged(svc):
    u, reg = _setup(svc)
    code = _code(svc, reg)
    assert u.login(EMAIL, PW, code, "1.1.1.1") is not None
    assert u.login(EMAIL, PW, code, "1.1.1.1") is None  # שימוש חוזר רגיל — עדיין נדחה
    row = svc.db.one("SELECT fails, locked_until FROM users WHERE email=?", (EMAIL,))
    assert (row["fails"], row["locked_until"]) == (1, None)


def test_concurrent_failures_all_counted(svc, monkeypatch):
    u, reg = _setup(svc)
    _nest_once(monkeypatch, lambda: u.login(EMAIL, PW, "000000", "9.9.9.9"))
    u.login(EMAIL, PW, "000000", "9.9.9.9")
    assert svc.db.one("SELECT fails FROM users WHERE email=?", (EMAIL,))["fails"] == 2
    ll = svc.db.one("SELECT fails FROM login_locks WHERE email=? AND ip=?", (_lock_key(EMAIL), "9.9.9.9"))
    assert ll["fails"] == 2


def test_ip_lock_after_max_fails_then_reset(svc):
    u, reg = _setup(svc)
    for _ in range(MAX_FAILS):
        assert u.login(EMAIL, "wrong-password-xx", "000000", "5.5.5.5") is None
    assert u.ip_locked_for(EMAIL, "5.5.5.5") > 0
    ll = svc.db.one("SELECT fails FROM login_locks WHERE email=? AND ip=?", (_lock_key(EMAIL), "5.5.5.5"))
    assert ll["fails"] == 0
    # IP אחר לא נעול, והתחברות תקינה ממנו עוברת ומאפסת את מונה החשבון
    assert u.login(EMAIL, PW, _code(svc, reg), "6.6.6.6") is not None
    assert svc.db.one("SELECT fails FROM users WHERE email=?", (EMAIL,))["fails"] == 0


def test_global_lock_at_max(svc, monkeypatch):
    monkeypatch.setattr(users_mod, "MAX_FAILS_GLOBAL", 3)
    u, reg = _setup(svc)
    for i in range(3):
        u.login(EMAIL, "wrong-password-xx", "000000", f"7.7.7.{i}")
    row = svc.db.one("SELECT fails, locked_until FROM users WHERE email=?", (EMAIL,))
    assert row["fails"] == 0 and row["locked_until"] is not None
    assert u.login(EMAIL, PW, _code(svc, reg), "8.8.8.8") is None


def test_deactivated_between_read_and_write_no_session(svc, monkeypatch):
    u, reg = _setup(svc)
    u.create("b@s.example", "ב", PW)  # בעלים נוסף — ההשבתה של a מותרת
    u.set_role("b@s.example", "owner")
    _nest_once(monkeypatch, lambda: svc.db.x("UPDATE users SET active=0 WHERE email=?", (EMAIL,)))
    assert u.login(EMAIL, PW, _code(svc, reg), "1.1.1.1") is None
    assert _sessions(svc) == 0
