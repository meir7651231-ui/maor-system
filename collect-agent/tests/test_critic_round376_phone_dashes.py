"""גבי מבקר סבב 376 · TTTT 🟡 — תקיפת 583 (`_phone_candidates`).

583 מזהה טלפון זר בגוף לפי קבוצות ספרות עם מפרידים ``[ .\\-]`` ⇒ רווח/מקף-ASCII/נקודה/סוגריים ✓.
אבל מקף-en «–» (המרה אוטומטית באייפון/וורד), מקף-em «—», קו תחתון, לוכסן ומקף לא-שביר (U+2011)
לא נחשבים מפרידים ⇒ «054–7777777» = שתי קבוצות נפרדות, אף אחת לא טלפון ⇒ ההודעה של הזר עם הטלפון
של צד שלישי נמסרת לעיון הלקוחה בלי הסתרה ובלי `review_before_handover`.
שמירה: הפורמטים ש-583 סגר נשארים מזוהים.
"""
import pytest

from app.service import CollectService as C

OWN: set[str] = set()


@pytest.mark.parametrize("body", ["054-777-7777", "(054) 777.7777", "+972 54 777 7777"])
def test_583_formats_still_detected(body):
    assert C._has_foreign_contact(body, OWN)


@pytest.mark.xfail(strict=True, reason="TTTT: מקף-en/em, קו תחתון, לוכסן, מקף לא-שביר לא נחשבים מפריד")
def test_unicode_dash_separators_detected():
    missed = [b for b in ("054–7777777", "054—777—7777", "054_7777777",
                          "054/7777777", "054‑7777777")
              if not C._has_foreign_contact(f"תתקשרו לרונית {b}", OWN)]
    assert missed == []
