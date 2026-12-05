"""מנהל 556 · RRR (מבקר 356): שם עסק לגיטימי עם «מבצע»/«חדש»/«הנחה»/אותיות גדולות — מתקבל, וגם התזכורת
עצמה (שם העסק פותח כל SMS) עוברת את המסנן. ההגנה נשמרת ממוקדת: שם שהוא הצעה/קריאה לפעולה/לחץ — נחסם,
ומילה כזו **בגוף** ההודעה (מחוץ לשם המדויק) — עדיין נחסמת."""
from __future__ import annotations

import pytest

from app import compliance


def _ok(svc, name):
    try:
        svc.update_settings({"business_name": name}, "owner", True)
        return True
    except (ValueError, TypeError):
        return False


@pytest.mark.parametrize("name", ["חדש בעיר", "סטודיו חדש", "מבצע שמש", "FREE Spirit", "IKEA Style"])
def test_more_legit_names_accepted(svc, name):
    assert _ok(svc, name)


@pytest.mark.parametrize("name", [
    "מבצע 50%", "הנחה ₪100", "מבצע!", "קופון שמש", "הצטרפו עכשיו", "סטודיו חדש חינם",
    "FREE 2 months", "Sale 30% off", "דחוף בע\"מ", "URGENT Plumbing", "Final Notice Ltd",
    "PayNow Studio", "PAY-TODAY", "!!שמש",
    "בנק לאומי גבייה",
])
def test_promo_or_pressure_names_still_blocked(svc, name):
    assert not _ok(svc, name)


def test_name_exempt_only_exactly_in_message():
    r = compliance.Rules(business="מבצע אריזות")
    assert compliance.violations("מבצע אריזות: שלום, תזכורת לתשלום", r) == []
    # המילה מחוץ לשם המדויק — עדיין פרסומת
    assert "marketing" in compliance.violations("מבצע אריזות: שלום, מבצע מיוחד השבוע", r)
    assert "discount" in compliance.violations("מבצע אריזות: שלום, הנחה למשלמים היום", r)


def test_caps_exempt_only_inside_exact_name():
    r = compliance.Rules(business="FREE Spirit")
    assert compliance.violations("FREE Spirit: שלום, תזכורת", r) == []
    assert "pressure" in compliance.violations("FREE Spirit: שלום, PLEASE PAY", r)
    assert "pressure" in compliance.violations("FREE Spirit: שלום, דחוף", r)
    # בלי שם עסק — אותה התנהגות כמו קודם
    assert "pressure" in compliance.violations("שלום FREE", compliance.Rules(business=""))


def test_reminder_with_legit_name_is_sent(svc, fake_gi):
    assert _ok(svc, "מבצע אריזות")
    svc.sync()
    svc.plan()
    rows = svc.db.q("SELECT status, block_reason FROM reminders") if _has_col(svc) else svc.db.q(
        "SELECT status FROM reminders")
    assert rows and all(r["status"] != "blocked" for r in rows)


def _has_col(svc):
    return any(c["name"] == "block_reason" for c in svc.db.q("PRAGMA table_info(reminders)"))
