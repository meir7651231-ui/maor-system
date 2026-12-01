"""מנהל 557 · SSS (מבקר 357, רגרסיה מ-556): צירוף פרסומי בשם העסק בלי ספרה/«!» נחסם שוב,
בלי להחזיר את החסימה של שמות לגיטימיים עם מילת מבצע אחת (RRR, 556). + TTT: ה-e2e משווה בלי טוקן ההסרה."""
from __future__ import annotations

from pathlib import Path

import pytest

from app.compliance import business_name_violations

PROMO = ["מבצע הנחה", "מבצע - הנחה", "הנחה מיוחדת", "מבצע מיוחד", "מבצע חדש", "חדש ומבצע", "מבצעי סוף שנה",
         "קנו עכשיו", "הזמינו היום", "Buy Now", "Special Sale", "מבצע בלעדי", "חיסול מבצע"]
LEGIT = ['דור חדש בע"מ', "בית חדש שיפוצים", "סטודיו חדש", "חדש בעיר", "מבצע אריזות", "מבצע שמש", "הנחה פלוס",
         "FREE Spirit", "IKEA ישראל", "האופנה החדשה", "מוסך הדרך החדשה", "Sale Point", "ענק הבנייה", "בית מיוחד",
         "קנה בשכונה", "חדשות הצפון", "סוף שנה הפקות", "ענק השיפוצים"]


@pytest.mark.parametrize("name", PROMO)
def test_promo_phrase_blocked(name):
    assert "marketing" in business_name_violations(name)


@pytest.mark.parametrize("name", LEGIT)
def test_legit_still_accepted(name):
    assert business_name_violations(name) == []


@pytest.mark.parametrize("name", ["מבצע הנחה", "קנו עכשיו"])
def test_settings_rejects(svc, name):
    with pytest.raises((ValueError, TypeError)):
        svc.update_settings({"business_name": name}, "owner", True)


def test_e2e_compares_without_token():
    src = (Path(__file__).resolve().parents[1] / "web" / "e2e" / "ui-messages.mjs").read_text(encoding="utf-8")
    assert "sA.body === edited" not in src
    assert "/u/[redacted]" in src

