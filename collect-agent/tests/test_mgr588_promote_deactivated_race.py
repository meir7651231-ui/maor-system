"""גבי מנהל 588 · תקיפה עצמית של 586–587 (מה שהמבקר הבא היה תוקף): קידום לבעלים × השבתה של **אותו** משתמש.

`set_role_id` בודק «פעיל/ה?» ואז `set_role` כותב `UPDATE users SET role='owner'` — בלי תנאי active ב-UPDATE.
בעלים א׳ מקדם/ת את דנה בזמן שבעלים ב׳ משבית/ה אותה: הבדיקה רואה «פעילה», ההשבתה נכתבת, הקידום נכתב ⇒
**«בעלת עסק מושבתת»** ברשימת הצוות — בניגוד לחוזה («עובד מושבת לא יכול להיות בעל העסק»), עם audit «קודמה
לבעלים» ושורת user_promote ביומן אחרי user_off. וגם ב-CLI (`role <email> owner`) אפשר היה לקדם מושבת/ת ישירות.
תוקן: active=1 בתוך אותו UPDATE (אטומי) + אותה בדיקה ב-set_role (CLI), לא רק ב-set_role_id.
"""
import contextlib

import pytest

from app.users import Users

PW = "correct-horse-battery-9"


def _team(svc):
    u = Users(svc.db, svc.clock)
    u.create("a@s.example", "א", PW)            # בעלים
    u.create("b@s.example", "ב", PW, role="owner")
    u.create("d@s.example", "דנה", PW)          # עובדת
    return u


def _row(svc, email):
    r = svc.db.one("SELECT id, role, active FROM users WHERE email=?", (email,))
    return {"role": r["role"], "active": r["active"]}


def _interleave(svc, monkeypatch, prefix, other):
    fired = []
    for name in ("x", "update"):
        real = getattr(svc.db, name)

        def w(sql, *a, _real=real, **k):
            if sql.startswith(prefix) and not fired:
                fired.append(1)
                with contextlib.suppress(ValueError):
                    other()
            return _real(sql, *a, **k)
        monkeypatch.setattr(svc.db, name, w)
    return fired


def test_promote_vs_deactivate_same_user_no_inactive_owner(svc, monkeypatch):
    u = _team(svc)
    uid = svc.db.one("SELECT id FROM users WHERE email='d@s.example'")["id"]
    fired = _interleave(svc, monkeypatch, "UPDATE users SET role=", lambda: u.deactivate("d@s.example", actor="owner"))
    with pytest.raises(ValueError, match="מושבת"):
        u.set_role_id(uid, "owner", actor="owner")
    assert fired
    assert _row(svc, "d@s.example") == {"role": "staff", "active": 0}
    # אין audit «קודמה» ואין שורת user_promote שלא קרתה
    assert svc.db.one("SELECT 1 FROM audit WHERE action='team_role_changed'") is None


def test_cli_cannot_promote_inactive_user(svc):
    u = _team(svc)
    u.deactivate("d@s.example")
    with pytest.raises(ValueError, match="מושבת"):
        u.set_role("d@s.example", "owner")
    assert _row(svc, "d@s.example") == {"role": "staff", "active": 0}


def test_reactivate_then_promote_still_works(svc):
    u = _team(svc)
    u.deactivate("d@s.example")
    uid = svc.db.one("SELECT id FROM users WHERE email='d@s.example'")["id"]
    u.reactivate_id(uid)
    u.set_role("d@s.example", "owner")
    assert _row(svc, "d@s.example") == {"role": "owner", "active": 1}


def test_demote_inactive_owner_legacy_row_allowed(svc):
    """שורה ישנה של «בעלים מושבת/ת» (מלפני 588) — הורדה לעובד/ת עדיין אפשרית (מנקה, לא מזיקה)."""
    u = _team(svc)
    svc.db.x("UPDATE users SET active=0 WHERE email='b@s.example'")
    u.set_role("b@s.example", "staff")
    assert _row(svc, "b@s.example") == {"role": "staff", "active": 0}


def test_last_owner_guards_unchanged(svc):
    u = _team(svc)
    u.set_role("b@s.example", "staff")
    with pytest.raises(ValueError, match="היחיד"):
        u.set_role("a@s.example", "staff")
    u.set_role("d@s.example", "owner")
    assert _row(svc, "d@s.example") == {"role": "owner", "active": 1}
