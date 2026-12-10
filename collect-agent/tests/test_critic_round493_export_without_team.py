"""מבקר 493 · CCCCCCCCCC: הייצוא העסקי המלא (/export, תנאי השימוש §9 / DPA 4.3) בלי טבלת הצוות ⇒ יומן ביקורת חסר-משמעות.

`service.business_export` עובר רק על `_BUSINESS_EXPORT_TABLES`, ו-`users` לא ברשימה. רשימת ההחרגות שבקובץ (`note`)
מונה סודות, טוקנים, גיבובי הסרה ופרטי «מספר שגוי» — לא את הצוות. יומן הביקורת שמיוצא «מלא» מלא ב-`actor`
מסוג «user:N» (מי אישר תזכורת, מי סימן «שולם», מי פתח/סגר בקשת עיון), אבל אין בייצוא שום מיפוי ממזהה לאדם —
בסיום התקשרות העסק לא יכול לדעת מי מהצוות עשה מה. מצופה: הצוות (מזהה, מייל, שם, תפקיד, פעיל, נוצר) בייצוא, בלי
`pw_hash` / `totp_secret`; או החרגה מתועדת ב-`note`.
"""
from __future__ import annotations

import pytest

from app.users import Users

PW = "correct-horse-battery-9"


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCC: /export בלי הצוות — user:N ביומן הביקורת לא ניתן למיפוי")
def test_business_export_maps_audit_actors_to_team(svc):
    u = Users(svc.db, svc.clock)
    u.create("owner@biz.example", "בעל העסק", PW)
    u.create("staff@biz.example", "דנה", PW)
    staff_id = next(r["id"] for r in u.listing() if r["email"] == "staff@biz.example")
    svc.sync()
    svc.audit(f"user:{staff_id}", "invoice_mark_paid", {"invoice": 1})   # פעולה של עובדת שנרשמה ביומן
    out = svc.business_export()
    assert any(a["actor"] == f"user:{staff_id}" for a in out["audit"])
    team = out.get("users") or []
    assert any(r.get("id") == staff_id and r.get("email") == "staff@biz.example" for r in team), sorted(out)
    assert all("pw_hash" not in r and "totp_secret" not in r for r in team)
