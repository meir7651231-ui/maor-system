"""מנהל 560 · VVV (מבקר 359): fuzz של 60 צירופים פרסומיים — 43 עברו כשם עסק.

התיקון ב-`app/compliance.py` נשאר לפי **מחלקות**, לא רשימת צירופים:
  * פרסומת בפני עצמה: דחיפות («רק היום», «לזמן מוגבל», «עד גמר המלאי», «אל תפספסו»), חינם בעברית,
    «שובר מתנה», חיסול+מלאי/כללי, «מכירת חיסול», נוסחאות מחיר (1+1, «קנה X קבל Y», «2 ב-100», «הכל ב-10»),
    אירועי-מכירה (Black Friday/Cyber Monday), מילת מבצע צועקת באנגלית (SALE/DEAL).
  * מחלקת «מחיר/הצעה» כמילת מבצע — מילה אחת עדיין מותרת; «הצעת מחיר» = צירוף שירות אחד.
  * מגבירים חדשים (רק יחד עם מילת מבצע): אחרון, זול/נמוך/רצפה/חצי, «הכי X», חג/עונה לא-מיודעים, «לחברי מועדון».
"""
from __future__ import annotations

import pytest

from app import compliance

BLOCKED_NEIGHBORS = [
    "רק השבוע", "לזמן מוגבל בלבד", "עד סוף המלאי", "אל תחמיצו", "משלוח בחינם", "שובר הנחה", "חיסול מוחלט",
    "3+1", "קנו 2 קבלו 3", "3 ב-50", "הכל ב-5", "BLACK FRIDAY", "סייבר מאנדיי", "DEALS", "מחיר אחרון",
    "מחירים זולים", "הנחת פסח", "מבצע חנוכה", "סייל קיץ", "הדיל הכי שווה", "מבצע לחברי המועדון",
    "הצעה אחרונה", "Hot Price", "Lowest Price", "תזמינו היום",
]
LEGIT_NEIGHBORS = [
    "חיסול מזיקים", "שליחויות 24 ב-7", "מוסך 2000", 'כהן 1990 בע"מ', "חג שמח קייטרינג", 'הצעות מחיר בע"מ',
    "הצעת מחיר", "מחירון רכב", "הכי טוב שיש", "Sale", "Free", "אלה סוכות", "קני ביתך", "שובר שוויון",
    "מכירות פלוס", "רק טבע", "הכל בשקל", "חצי חצי פלאפל", "מחיר למשתכן יעוץ", "Cyber Shield",
]


@pytest.mark.parametrize("name", BLOCKED_NEIGHBORS)
def test_promo_class_neighbors_blocked(name):
    assert "marketing" in compliance.business_name_violations(name)


@pytest.mark.parametrize("name", LEGIT_NEIGHBORS)
def test_legit_neighbors_allowed(name):
    assert "marketing" not in compliance.business_name_violations(name)


def test_no_empty_alternative_in_promo_regexes():
    """מגן: «||» או «|» בקצה הופכים את הביטוי לתופס-הכל (קרה בפיתוח של 560) — כל שם נחסם."""
    import re
    for pat in (compliance._PROMO_CTA, compliance._PROMO_WORD, compliance._PROMO_INTENS, compliance._PROMO_ALWAYS):
        assert re.search(pat, "") is None
        assert re.search(pat, "סטודיו מאיר") is None


def test_update_settings_rejects(svc):
    with pytest.raises((ValueError, TypeError)):
        svc.update_settings({"business_name": "משלוח חינם"}, "owner", True)
    svc.update_settings({"business_name": 'הצעות מחיר בע"מ'}, "owner", True)
