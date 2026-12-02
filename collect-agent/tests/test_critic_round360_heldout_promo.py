"""מבקר סבב 360 (אבן דרך): תקיפת מנהל 560 (VVV) על סט **חדש** — 30 פרסומי + 30 לגיטימי שלא היו ב-fuzz של 359.

נבדק [מאומת]:
  ✓ 560 על סט 359 (סט האימון): החטאה 1/60 («סוף עונה»), חסימות-שווא 0/60.
  🟡 WWW · app/compliance.py (חסימת שם-הצעה, 560) — **התאמת-יתר לסט האימון**: על סט חדש החטאה 13/30 (43%) —
    «מחיר היכרות», «מחיר השקה», «הכל במחיר עלות», «מחירים שלא תאמינו», «הזדמנות אחרונה», «מוגבל ל-24 שעות», «עד חצות»,
    «בלי מע"מ», «החזר כספי מלא», «מתנה לכל קונה», «Flash Sale», «Last Chance», «Free Shipping».
    המשפחה (346→360) מראה שרשימות/מחלקות נלמדות מהדוגמאות של המבקר; מומלץ מדד על סט מוחזק (held-out) קבוע.
  ℹ️ חסימות-שווא בסט החדש 2/30, שתיהן מכללים ישנים (לא 560): «קיץ ושות' עו"ד» (lawyer — משרד עו"ד לא יכול להשתמש
    בשמו), «ריבית ייעוץ פיננסי» (fees).
  ✓ עקביות BACKLOG 340–359: כל `- [ ]` פתוח של המבקר = ZZ בלבד (xfail קיים ב-round340); כל השאר `[x]` בלי xfail.
"""
from __future__ import annotations

import pytest

PROMO = [
    "מבצע פסח", "הנחת קיץ", "סייל אביב", "מחירי סוף עונה", "מחיר היכרות", "מחיר השקה", "הכל במחיר עלות",
    "מחירים שלא תאמינו", "הזדמנות אחרונה", "רק השבוע", "מוגבל ל-24 שעות", "עד חצות", 'בלי מע"מ',
    "תשלומים ללא ריבית", "החזר כספי מלא", "מתנה לכל קונה", "דוגמית חינם", "ייעוץ חינם", "התקנה חינם",
    "3 במחיר 2", "קנה 2 קבל 3", "20% הנחה", "הנחה של 20", "40 אחוז הנחה", "Flash Sale", "Last Chance",
    "Limited Offer", "Free Shipping", "Buy Now", "Big Sale",
]
LEGIT = [
    "מוסך הצפון", "רפאל שיפוצים", "גני ילדים אורנים", "מכון הכושר של רון", "מספרת שירן", "קבלן שלום אבוטבול",
    "דפוס המרכז", "אופטיקה הלפרין", "פסח ובניו הובלות", "אביב טכנולוגיות", 'קיץ ושות\' עו"ד', "השקה מערכות",
    "עלות פלוס ייעוץ", "חצות הפקות", "מתנה ראשונה גני אירועים", "ייעוץ זוגי מיכל", "התקנות פרו",
    "שלושה במחיר הפקות", "ריבית ייעוץ פיננסי", "החזר מס יועצים", "Flash Studio", "Last Mile Logistics",
    "Limited Edition Art", "Shipping Pro", "Buy Smart Consulting", "Big Apple Bakery", "Free Lancers Hub",
    "First Chance Coaching", "Prime Time Media", "Super Sonic Audio",
]


def _ok(svc, n):
    try:
        svc.update_settings({"business_name": n}, "owner", True)
        return True
    except (ValueError, TypeError):
        return False


def test_560_training_set_and_new_legit(svc):
    from tests.test_critic_round359_promo_fuzz import LEGIT as OLD_LEGIT
    from tests.test_critic_round359_promo_fuzz import PROMO as OLD_PROMO
    assert len([n for n in OLD_PROMO if _ok(svc, n)]) <= 6 and [n for n in OLD_LEGIT if not _ok(svc, n)] == []
    assert len([n for n in LEGIT if not _ok(svc, n)]) <= 2


@pytest.mark.xfail(strict=True, reason="WWW: על סט מוחזק 13/30 צירופים פרסומיים עוברים")
def test_heldout_promo_miss_rate_under_10pct(svc):
    missed = [n for n in PROMO if _ok(svc, n)]
    assert len(missed) <= 3, missed
