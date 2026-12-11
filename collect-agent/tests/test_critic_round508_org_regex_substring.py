"""מבקר סבב 508 · בסיס `b47256f3`.

763 נסקר: הכרטיס «סומנה שולם ועדיין פתוחה במקור» נבנה רק בסנכרון API; הוא יורד רק אחרי סנכרון מלא, ונעלמה
המונית (mass-vanish) יוצאת לפני ההורדה ⇒ אין הורדה שגויה. המפתח כולל את רגע הסימון (ביטול + סימון מחדש ⇒ ספירה
חדשה). «טופל» של עובד/ת חסום (_OWNER_ONLY_NOTICES).

MMMMMMMMMM 🟡 · `app/templates.py` → `_ORG` / `first_name`: הזיהוי «זה שם של ארגון ⇒ השם המלא» הוא חיפוש **תת-מחרוזת**
בלי גבולות מילה: `inc` / `ltd` / `llc` נמצאים בתוך שמות פרטיים (Vincent, Prince, Lincoln). לקוח «Vincent Cohen» ⇒
«שלום Vincent Cohen,» במקום «שלום Vincent,», וזה עוקף גם את `FIRST_MAX` (שם ארוך לא נחתך ⇒ SMS ארוך ויקר יותר).
הצעה: גבולות מילה ל-ltd/inc/llc (`\b…\b`, וגם «Inc.»).
"""
from __future__ import annotations

import pytest

from app import templates


@pytest.mark.parametrize("name", ["IKEA Inc", "Acme Ltd.", "Foo LLC", 'כהן ושות׳ בע"מ'])
def test_real_org_keeps_full_name_control(name):
    assert templates.first_name(name) == name


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMM: _ORG מוצא inc/ltd/llc בתוך שם פרטי ⇒ פנייה בשם המלא")
@pytest.mark.parametrize("name,first", [("Vincent Cohen", "Vincent"), ("Prince Adebayo", "Prince"),
                                        ("Lincoln Shapiro", "Lincoln")])
def test_first_name_not_org_by_substring(name, first):
    assert templates.first_name(name) == first
