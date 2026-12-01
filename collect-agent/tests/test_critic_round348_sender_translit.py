"""מבקר סבב 348: תקיפת מנהל 544 (KKK/III/JJJ/HHH) + נגישות /app/ (axe בכל המסכים הפנימיים, 320px, כהה).

נבדק [מאומת]:
  ✓ 544 KKK: «ISRACARD»/«IsraCard1»/«Visa1»/«PayPalIL»/«Amex»/«TaxIL»/«Gov»/«BTL»/«Bituach»/
    «BituahLeumi»/«IsraelPost»/«Leumit»
    ⇒ נחסמים;
    שמות רגילים «Max»/«Cal»/«MaxStudio»/«Calcalist»/«Visual»/«Govinda»/«Ido»/«Taxi»/«Clalit»/«StudioMeir» ⇒ מתקבלים.
    ℹ️ חסימות-שווא: «IDFix», «TaxPro», «ASP.NET סטודיו» (כ«דומיין»).
  ✓ 544 III/JJJ: «ת ב י ע ה», «תבי-עה», «ריבית-קבועה», «קפה x.co», «קפה ynet.co.il» ⇒ נדחים; «א.ב. מוסך», «בית-קפה»,
    «סטודיו 2.0», «Node.js סטודיו», «ש.ל.ו.ם» ⇒ מתקבלים. HHH: «050-9999999 התקשרו», «03-5551234», «+972-50-…»,
    «1700-500-500», «054 999 9999» בשם הלקוח ⇒ «שלום,» בלי השם. ℹ️ «דנה *6789» ⇒ «שלום דנה *6789» במייל.
  ✓ נגישות /app/ (DEMO, axe WCAG 2.1 AA, serious/critical, בלי ניגודיות — יש סוויטה נפרדת):
    בית/חשבוניות/תשובות/הגדרות ב-1280px, 320px בהיר ו-320px כהה + מודאל «תצוגה ואישור» ⇒ 0 הפרות;
    לכפתורי המודאל שמות («סגירה», «ביטול», «✓ אשר ושלח»).
    ℹ️ טבלת החשבוניות במובייל צר: ב-360px עמודת הסכום חתוכה חלקית (₪) ועמודת הפעולות 535–739px מחוץ למסך, בגלילה
    אופקית בלי רמז; ב-390px הסכום מלא. (docs/screens: critic-348-invoices-360.png)
  🟡 MMM · app/compliance.py → sender_id_violations (544): תעתיק עברי של רשויות שגובות/אוכפות חוב עובר כשם שולח —
    «Hotzlap» (הוצל"פ), «MasHachnasa» (מס הכנסה), «Arnona», «Iriya», «Bituah», «DoarIsrael», «IEC» (חברת החשמל).
    תזכורת חוב מ-«Hotzlap» = בדיוק ההתחזות ש-KKK בא למנוע.
"""
from __future__ import annotations

import pytest

from app.compliance import sender_id_violations


@pytest.mark.parametrize("sid", ["ISRACARD", "IsraCard1", "PayPalIL", "TaxIL", "BituahLeumi", "IsraelPost"])
def test_544_blocked(sid):
    assert sender_id_violations(sid)


@pytest.mark.parametrize("sid", ["Max", "Cal", "MaxStudio", "Calcalist", "Visual", "Taxi", "StudioMeir"])
def test_544_ordinary_allowed(sid):
    assert not sender_id_violations(sid)


@pytest.mark.xfail(strict=True, reason="MMM: תעתיק עברי של רשות גובה/אוכפת מתקבל כשם שולח")
@pytest.mark.parametrize("sid", ["Hotzlap", "MasHachnasa", "Arnona", "Iriya", "Bituah", "DoarIsrael", "IEC"])
def test_translit_authority_sender_blocked(sid):
    assert sender_id_violations(sid)
