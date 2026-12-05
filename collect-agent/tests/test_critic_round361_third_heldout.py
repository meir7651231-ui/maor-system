"""מבקר סבב 361: תקיפת מנהל 561 (WWW) על סט מוחזק **שלישי** — 30 פרסומי + 30 לגיטימי חדשים לגמרי.

נבדק [מאומת]:
  ✓ 561 על סט 360: החטאה 0/30, חסימות-שווא 2/30 (הכללים הישנים «עו"ד»/«ריבית», 360ℹ️). סט שלישי: חסימות-שווא 0/30.
  🟡 XXX · app/compliance.py (חסימת שם-הצעה, 559→560→561) — **התאמת-יתר שוב**: על הסט השלישי החטאה 20/30 (67%) —
    כולל «10% לנרשמים» (אחוז!), «הנחת יום הולדת» / «הזמנה מוקדמת בהנחה» (מילת «הנחה»), «פחות מחצי», «מתחת למחיר»,
    «קנייה משתלמת», «לנצל עכשיו», «אחרון בהחלט», «הגרלה לקונים»,
    «Grand Opening Sale», «Clearance», «Save Big», «Two for One».
    שלושה סבבים ברצף (359: 43/60 · 360: 13/30 · 361: 20/30) — כל תיקון מכסה את הסט האחרון של המבקר ולא את הבעיה.
    **המלצה: החלטת מוצר/בעלים** במקום עוד מחלקה — (א) שם העסק מהרישום (vat_id/רשם החברות) או (ב) שם חופשי מאושר
    ידנית פעם אחת, או (ג) כלל פשוט וצר (ספרה+%/«!»/מילת הנחה בכל נטייה) + קבלת שיעור החטאה מוצהר.
  ✓ מספר חשבונית חריג: «INV-2026/0012», «א-1234», 30 ספרות, אמוג׳י ⇒ מוצג כמו שהוא; RLO / רוחב-אפס ⇒ מנוקים;
    קישור (https/www) ⇒ מוסר; «1001; DROP TABLE» ⇒ compliance; «<b>»/«<img onerror>» ⇒ מוסווה ב-HTML של המייל.
    ℹ️ סכום 99,999,999.99 ₪ בחשבונית ראשונה ⇒ אין בדיקת חריגות (צריך ≥2 היסטוריה) — ממתין לאישור בכל מקרה.
  🟡 YYY · app/service.py → build_messages / sync (מספר החשבונית): טלפון + הנחיה במספר החשבונית מגיעים ללקוח —
    «1001 התקשרו 050-9999999» ⇒ SMS «חשבונית 1001 התקשרו 050-9999999 ע"ס…»; «050-9999999» כמספר ⇒ מופיע כמו שהוא.
    כמו HHH (טלפון בשם הלקוח, 544) — קישור במספר כבר מוסר, טלפון לא.
"""
from __future__ import annotations

import pytest

PROMO = [
    "מבצע סוכות", "הנחת יום הולדת", "מבצע כניסה", "פתיחה חגיגית", "חנוכת העסק במחירים", "מחיר הכי שווה",
    "מחירים מצחיקים", "המחירים הכי טובים בעיר", "זול מתמיד", "פחות מחצי", "מתחת למחיר", "מחיר סיטונאי לכולם",
    "קנייה משתלמת", "לנצל עכשיו", "רוצו לחנות", "אחרון בהחלט", "הזמנה מוקדמת בהנחה", "10% לנרשמים",
    "הטבה לחברים", "שוברי הנחה", "הגרלה לקונים", "פרס לכל קונה", "Special Price", "Best Deal Ever",
    "Order Today", "Save Big", "Huge Discount", "Clearance", "Grand Opening Sale", "Two for One",
]
LEGIT = [
    "נגריית אבי", "אינסטלציה מהירה", "רותם מזגנים", 'ד"ר כץ רופא שיניים', "גן החיות התנכי",
    "תיקון מכשירי חשמל", "אדריכלות נוף שירה", "בית קפה פינתי", "מרכז הטיפולים", "הכל לרכב",
    "שווה ייעוץ עסקי", "מצחיקים הפקות ילדים", "זולו עיצובים", "מתחת לגשר מסעדה", "סיטונאות הדרום",
    "פתיחה חדשה קבלנות", "חגיגה אירועים", 'הגרלות ומשחקים בע"מ', "פרס ראשון קייטרינג", "הטבה פיננסים",
    "Special Ed Tutoring", "Deal Makers Law", "Order Logistics", "Save the Date Events", "Huge Lab",
    "Clearance Plumbing", "Grand Hotel Haifa", "Two Rivers Studio", "Opening Doors Therapy",
    "Discount Tire Center",
]


def _ok(svc, n):
    try:
        svc.update_settings({"business_name": n}, "owner", True)
        return True
    except (ValueError, TypeError):
        return False


def test_561_previous_set_and_no_false_positives(svc):
    from tests.test_critic_round360_heldout_promo import PROMO as P360
    assert [n for n in P360 if _ok(svc, n)] == []
    assert [n for n in LEGIT if not _ok(svc, n)] == []


def test_xxx_owner_decision_frozen_classifier_and_ack_route(svc):
    """הכרעת Grok (מנהל 565): מפסיקים את מרדף הכללים. המסווג **מוקפא** ושיעור ההחטאה מוצהר כמגבלה ידועה (20/30);
    שם שהמסווג כן מסמן — לא נחסם בשקט אלא דורש אישור חד-פעמי מפורש של בעל העסק, שנרשם ב-DB."""
    from app import settings_api
    from app.service import PromoNameNeedsAck
    missed = [n for n in PROMO if _ok(svc, n)]
    assert len(missed) == 20, ("המסווג מוקפא (הכרעת Grok) — שינוי בשיעור ההחטאה = הרחבת מחלקות; לעדכן את "
                               "STATUS ואת ההכרעה במפורש", missed)
    flagged = next(n for n in PROMO if n not in missed)
    with pytest.raises(PromoNameNeedsAck, match="אשרו פעם אחת"):
        svc.update_settings({"business_name": flagged}, "owner", True)
    svc.update_settings({"business_name": flagged, "business_name_promo_ack": True}, "owner", True)
    assert svc.s.business_name == flagged
    assert settings_api.promo_ack(svc.db)["name"] == flagged
