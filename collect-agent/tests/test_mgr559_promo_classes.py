"""מנהל 559 · UUU (מבקר 358, שארית SSS): צירוף פרסומי בשם העסק נחסם לפי **מחלקות** (תואר-הייפ בכל הנטיות,
מילת-זמן מבצעית, ציווי-קנייה, «סייל/ספיישל/דיל») ולא לפי רשימת צירופים — כולל השכנים של דוגמאות המבקר.
הכלל נשאר מבני: מחלקת-הייפ/זמן חוסמת רק יחד עם מילת מבצע; שמות לגיטימיים (RRR/SSS) ממשיכים לעבור."""
from __future__ import annotations

import pytest

from app.compliance import business_name_violations

CRITIC = ["מבצע מטורף", "הנחה ענקית", "מבצע השבוע", "קנו מהר", "חסלו מלאי", "סייל ענק"]
NEIGHBORS = ["מבצע משוגע", "מבצעים מטורפים", "הנחות ענקיות", "הנחה מדהימה", "מבצע לוהט", "הנחה שווה",
             "מבצע החודש", "מבצע היום", "הנחת הקיץ מבצע", "דיל השבוע", "ספיישל היום", "סייל מטורף",
             "רוצו לקנות", "נצלו את ההזדמנות", "הזדרזו", "קנו בזול", "מבצע לזמן מוגבל", "הנחה עד גמר המלאי",
             "מבצע סוף השבוע", "Crazy Sale", "Deal of the Day", "Sale This Week", "Hurry Up", "Weekend Sale"]
LEGIT = ['דור חדש בע"מ', "בית חדש שיפוצים", "סטודיו חדש", "חדש בעיר", "מבצע אריזות", "מבצע שמש", "הנחה פלוס",
         "FREE Spirit", "IKEA ישראל", "האופנה החדשה", "מוסך הדרך החדשה", "Sale Point", "ענק הבנייה", "בית מיוחד",
         "קנה בשכונה", "חדשות הצפון", "סוף שנה הפקות", "ענק השיפוצים", "מבצעים הנדסה", "המבצע הגדול הפקות",
         'קנו בע"מ', "יום חדש בע\"מ", "סופר חדש", "New Day", "לחם חדש", "חם חם מאפייה", "השבוע הפקות",
         "מטורף על ספורט", "דילן אדריכלים", "רוצ'סטר יבוא"]


@pytest.mark.parametrize("name", CRITIC + NEIGHBORS)
def test_promo_classes_blocked(name):
    assert "marketing" in business_name_violations(name)


@pytest.mark.parametrize("name", LEGIT)
def test_legit_still_accepted(name):
    assert business_name_violations(name) == []


def test_settings_rejects_neighbor(svc):
    with pytest.raises((ValueError, TypeError)):
        svc.update_settings({"business_name": "הנחה מדהימה"}, "owner", True)


def test_legit_name_not_blocked_in_reminder():
    """שם לגיטימי עם מילת-זמן («השבוע הפקות») לא הופך תזכורת לחסומה."""
    from app import compliance
    r = compliance.Rules(business="השבוע הפקות")
    assert compliance.violations("השבוע הפקות: שלום, תזכורת לתשלום", r) == []
