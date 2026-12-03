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


@pytest.mark.xfail(strict=True, reason="WWWW: COUNT ואז UPDATE בלי תנאי ⇒ שתי הורדות מקבילות ⇒ 0 בעלים")
def test_mutual_demotion_leaves_an_owner(svc, monkeypatch):
    u = _two_owners(svc)
    real_x, fired = svc.db.x, []

    def x(sql, *a, **k):
        if sql.startswith("UPDATE users SET role=") and not fired:
            fired.append(1)   # ב׳ מוריד/ה את א׳ אחרי שהבדיקה של א׳ כבר עברה, לפני הכתיבה שלו/ה
            with contextlib.suppress(ValueError):
                u.set_role("a@s.example", "staff")
        return real_x(sql, *a, **k)
    monkeypatch.setattr(svc.db, "x", x)
    with contextlib.suppress(ValueError):
        u.set_role("b@s.example", "staff")   # א׳ מוריד/ה את ב׳
    assert _owners(svc) >= 1
