"""גבי מבקר סבב 378 · WWWW 🟠 — מרוץ «הבעלים האחרון» (תחום: TOCTOU בין בדיקה לכתיבה, 2 משתמשים).

`app/users.py` → `set_role`: בודק «יש בעלים פעיל אחר?» (COUNT) ואז `UPDATE users SET role=?` — בלי טרנזקציה
ובלי תנאי ב-UPDATE. שני בעלים (א׳, ב׳) מורידים זה את זה באותו רגע: כל בדיקה רואה בעלים פעיל נוסף ⇒ שתי
הכתיבות עוברות ⇒ **אפס בעלים פעילים** — אף אחד לא משחרר עצירת שחזור (critic 179), לא מבטל השהיית-בעלים,
לא ממנה בעלים חדש (/team = בעלים בלבד). אותו דפוס ב-`deactivate`. השזירה כאן דטרמיניסטית.
VVVV ✓ (586) — נבדק בנפרד; כאן שמירה: בעלים יחיד עדיין לא מוריד את עצמו.
"""
import contextlib

import pytest

from app.users import Users

PW = "correct-horse-battery-9"


def _two_owners(svc):
    u = Users(svc.db, svc.clock)
    u.create("a@s.example", "א", PW)
    u.create("b@s.example", "ב", PW, role="owner")
    return u


def _owners(svc):
    return svc.db.one("SELECT COUNT(*) c FROM users WHERE role='owner' AND active=1")["c"]


def test_sole_owner_still_protected(svc):
    u = _two_owners(svc)
    u.set_role("b@s.example", "staff")
    with pytest.raises(ValueError):
        u.set_role("a@s.example", "staff")
    assert _owners(svc) == 1


def _interleave(svc, monkeypatch, prefix, other):
    """מנהל 587: השזירה תופסת גם `db.update` (התיקון כותב דרכו) — אחרת הבדיקה הייתה עוברת בלי שהמרוץ קרה."""
    fired = []
    for name in ("x", "update"):
        real = getattr(svc.db, name)

        def w(sql, *a, _real=real, **k):
            if sql.startswith(prefix) and not fired:
                fired.append(1)   # ב׳ פועל/ת אחרי שהבדיקה של א׳ כבר עברה, לפני הכתיבה שלו/ה
                with contextlib.suppress(ValueError):
                    other()
            return _real(sql, *a, **k)
        monkeypatch.setattr(svc.db, name, w)
    return fired


def test_mutual_demotion_leaves_an_owner(svc, monkeypatch):
    u = _two_owners(svc)
    fired = _interleave(svc, monkeypatch, "UPDATE users SET role=", lambda: u.set_role("a@s.example", "staff"))
    with contextlib.suppress(ValueError):
        u.set_role("b@s.example", "staff")   # א׳ מוריד/ה את ב׳
    assert fired and _owners(svc) == 1


def test_mutual_deactivation_leaves_an_owner(svc, monkeypatch):
    """מנהל 587: אותו דפוס ב-`deactivate` (המבקר: «אותו דפוס») — שתי השבתות מקבילות."""
    u = _two_owners(svc)
    fired = _interleave(svc, monkeypatch, "UPDATE users SET active=0", lambda: u.deactivate("a@s.example"))
    with contextlib.suppress(ValueError):
        u.deactivate("b@s.example")
    assert fired and _owners(svc) == 1


def test_demote_and_deactivate_cross_race(svc, monkeypatch):
    u = _two_owners(svc)
    fired = _interleave(svc, monkeypatch, "UPDATE users SET role=", lambda: u.deactivate("a@s.example"))
    with contextlib.suppress(ValueError):
        u.set_role("b@s.example", "staff")
    assert fired and _owners(svc) == 1
