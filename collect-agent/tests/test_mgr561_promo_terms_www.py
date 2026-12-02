"""מנהל 561 · WWW (מבקר 360): חסימת שם-הצעה הותאמה-יתר לסט האימון (1/60 שם, 13/30 בסט מוחזק).

תיקון (`app/compliance.py`): מחלקת **תנאי-הצעה** `_PROMO_TERMS` — ביטוי שמתאר את תנאי העסקה ולא את העסק
(הזדמנות+נדירות · הגבלת-זמן/דדליין · «בלי/ללא»+עלות · החזר כספי · הטבה «לכל קונה»/«בקנייה מעל» · אידיומים באנגלית),
ותואר-מחיר (היכרות/השקה/עלות/חד-פעמי) + «שלא תאמינו» כמגבירים (רק עם מילת מבצע).

מדד הכללה: אחרי סגירת סט 360 נכתב סט **שני** (FRESH_*) שלא שימש לכוונון — לפני שני כללים אחרונים
(«רק עד», «חד פעמי») החטאה 2/30, חסימות-שווא 0/30. הסטים כאן הם רגרסיה, לא מדד — המדד נשאר אצל המבקר.
"""
from __future__ import annotations

import pytest

from app.compliance import business_name_violations

NEIGHBORS_PROMO = [
    "מחיר הכרות", "מחירי השקה", "מחיר עלות", "במחיר עלות", "מחיר שלא יחזור", "מחירים שלא היו", "הזדמנות חד פעמית",
    "הזדמנות נדירה", "ל-48 שעות בלבד", "72 שעות בלבד", "עד מחר", "עד מוצאי שבת", 'ללא מע"מ', "בלי דמי משלוח",
    "ללא עמלות", "כסף בחזרה", "החזר כספי", "מתנה לכל לקוח", "מתנה בכל הזמנה", "בקנייה מעל 200", "Final Sale",
    "Today Only", "Free Delivery", "Free Gift", "Money Back", "While Supplies Last", "Act Fast", "Don't Miss",
    "Flash Deal", "Limited Time", "תשלומים ללא ריבית",
]
NEIGHBORS_LEGIT = [
    'השקה בע"מ', "עלות נמוכה הנדסה", "הזדמנות שנייה עמותה", "חצות קפה", "מתנה של אמא", "Shipping Masters",
    "Last Word Media", "Chance Films", "Final Cut Studio", "Today Media", "Delivery Hero", "Flash Gordon Bikes",
    "Money Talks Consulting", "Act One Theater", "עד הבית שליחויות", "ללא גבולות הפקות", 'ריבית אפס בע"מ',
    "כל קונה יועצים", "מוקד 24 שעות", "Last Call",  # שם בר אמיתי — הוחרג במכוון
]
FRESH_PROMO = [
    "מחיר סוף שנה", "מחירים מטורפים", "הצעה חד פעמית", "מבצע אחרון לעונה", "רק עד יום חמישי", "48 שעות אחרונות",
    "ללא דמי טיפול", "אפס עמלות", "כסף בחזרה מובטח", "שובר לכל לקוח", "בקנייה של 2 מוצרים", "חצי חינם",
    "מחירי היכרות", "מחיר מיוחד לחברים", "מבצעי השקה", "מחירים שלא יחזרו", "הנחה בקנייה מעל", "עד סוף החודש",
    "הזדמנות בלעדית", "בלי מקדמה", "Today Only", "Free Trial", "Limited Stock", "50% Off", "Mega Sale",
    "Hot Deal", "Flash Offer", "No Interest", "Final Sale", "Act Fast",
]
FRESH_LEGIT = [
    "סוף הדרך שיווק", "מחירון השמאים", 'הצעות עבודה בע"מ', "אחרון המוהיקנים קפה", "יום חמישי הפקות",
    "שעות פנאי חוגים", 'עמלה הוגנת בע"מ', 'כסף קטן גמ"ח', "שובר גלים גלישה", "לקוח מרוצה ייעוץ",
    "קנייה חכמה ייעוץ", "חצי חצי מסעדה", "היכרות זוגית מכון", "חברים של רון", "השקה ותחזוקה גינון",
    "יחזור שיקום", "הנחיה ואימון", "החודש הפקות", "בלעדי לנו עיצוב", "מקדמה ייעוץ משכנתאות", "Today Group",
    "Trial Lawyers Ltd", "Stock Photo Studio", "Off Road Tours", "Mega Build", "Hot Bread Bakery",
    "Flash Photography", "Interest Media", "Final Touch Design", "Fast Act Logistics",
]


def _promo(n: str) -> bool:
    return "marketing" in business_name_violations(n)


@pytest.mark.parametrize("name", [n for n in NEIGHBORS_PROMO])
def test_neighbor_promo_blocked(name):
    assert _promo(name), name


@pytest.mark.parametrize("name", NEIGHBORS_LEGIT)
def test_neighbor_legit_allowed(name):
    assert not _promo(name), name


def test_fresh_set_rates():
    missed = [n for n in FRESH_PROMO if not _promo(n)]
    false_block = [n for n in FRESH_LEGIT if _promo(n)]
    assert len(missed) <= 3, missed
    assert false_block == [], false_block


def test_update_settings_rejects_offer_terms(svc):
    for n in ("עד חצות", "Free Shipping", "מתנה לכל קונה"):
        with pytest.raises((ValueError, TypeError)):
            svc.update_settings({"business_name": n}, "owner", True)
    svc.update_settings({"business_name": "חצות הפקות"}, "owner", True)


def test_terms_pattern_not_empty_alternation():
    """מגן מבאג 560: «|» כפול הופך את הביטוי לתופס-הכל — כל שם נחסם."""
    import re

    from app import compliance as c
    assert not re.search(c._PROMO_TERMS, "מוסך הצפון")
    assert "||" not in c._PROMO_TERMS and not c._PROMO_TERMS.startswith("|") and not c._PROMO_TERMS.endswith("|")
