"""מבקר סבב 394 (HHHHH 🟡): השרת מסמן הסדר פגום ב-`corrupt: true` (מנהל 599), אבל אף ממשק לא קורא את הדגל.

הוכח בדפדפן (שתי שורות /plans בצורת-הפגום של main.py, דסקטופ + 390px):
- הצעה פגומה (`proposed`) ב-/app מוצגת «0 תשלומים ללא ריבית · סה״כ 0 ₪» עם «✓ אישור ההצעה» פעיל
  (השרת דוחה רק אחרי לחיצה).
- הסדר מאושר פגום (`progress: null`) נעלם בשקט מכרטיס «הסדרי תשלומים» ב-/app וב-/ui (plansVisible מסנן progress).
צפוי: שורה מסומנת «נתוני ההסדר פגומים» וכפתור אישור כבוי."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLANS_TS = (ROOT / "web/src/lib/plans.ts").read_text(encoding="utf-8")
DASH = (ROOT / "web/src/pages/Dashboard.tsx").read_text(encoding="utf-8")
UI = (ROOT / "app/ui.html").read_text(encoding="utf-8")


def test_control_server_marks_corrupt_plan():
    """בקרה: השרת כבר מחזיר את הדגל (599) — הפער בצד הממשק בלבד."""
    assert '"corrupt": True' in (ROOT / "app/main.py").read_text(encoding="utf-8")


@pytest.mark.xfail(strict=True, reason="HHHHH: plansVisible מסנן progress ⇒ הסדר פגום נעלם מ-/app")
def test_app_plans_card_keeps_corrupt_rows():
    assert "corrupt" in PLANS_TS


@pytest.mark.xfail(strict=True, reason="HHHHH: הצעה פגומה ⇒ «0 תשלומים · ₪0» ואישור פעיל")
def test_app_corrupt_offer_approve_disabled():
    i = DASH.index("proposed.map(")
    block = DASH[i:i + 3000]
    assert re.search(r"disabled=\{[^}]*corrupt", block)


@pytest.mark.xfail(strict=True, reason="HHHHH: plVisible ב-/ui מסנן progress ⇒ הסדר פגום נעלם")
def test_ui_plans_keeps_corrupt_rows():
    i = UI.index("function plVisible")
    assert "corrupt" in UI[i:i + 1500]
