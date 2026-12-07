"""הדף המודפס לביקור בעסק (sales/print/leave-behind.html, ערוץ C1 ב-cold-outreach.md, נוסח D15):

- כל שורה ברשימת היתרונות מסומנת data-claim, והטענה רשומה בחבילה (sales/PACKAGE.md). שם
  tests/test_sales_package.py מוודא שהבדיקה קיימת ורצה. שורה בלי גיבוי ⇒ נכשל.
- באנר «טיוטה – לבדיקת עו״ד», מחיר מלא, placeholder לפרטי החברה (S5), ומשפט «לא תקבל פנייה נוספת».
- בלי משאבים חיצוניים ובלי סקריפט: נפתח ומודפס בלי רשת, בלי כתובת אתר ובלי QR עד שיש דומיין.
- בלי הבטחה, WhatsApp או «כל קובץ». עמוד A5 אחד.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "sales/print/leave-behind.html").read_text(encoding="utf-8")
PKG = (ROOT / "sales/PACKAGE.md").read_text(encoding="utf-8")


def test_every_benefit_line_is_a_backed_claim():
    items = re.findall(r"<li([^>]*)>", PAGE)
    assert len(items) >= 4, items
    refs = []
    for attrs in items:
        m = re.search(r'data-claim="([^"]+)"', attrs)
        assert m, f"שורה בלי data-claim: {attrs}"
        refs.append(m.group(1))
    missing = [r for r in refs if f"`{r}`" not in PKG]
    assert not missing, f"טענות בדף שאין בחבילה: {missing}"


def test_draft_banner_price_company_placeholder_and_no_follow_up():
    text = re.sub(r"<[^>]+>", " ", PAGE)
    assert "טיוטה – לבדיקת עו״ד" in text
    assert "₪119 לחודש או ₪1,190 לשנה" in text and "כולל מע״מ ככל שחל" in text
    assert '[שם החברה בע"מ]' in text and "ח.פ. [________]" in text
    assert "לא תקבל מאיתנו פנייה נוספת" in text


def test_offline_no_external_resources_no_script():
    assert "<script" not in PAGE.lower()
    assert not re.search(r'(src|href)="(https?:)?//', PAGE), "משאב חיצוני"
    assert "@import" not in PAGE and "fonts.googleapis" not in PAGE
    assert "@page { size: A5" in PAGE


def test_no_forbidden_wording():
    text = re.sub(r"<!--.*?-->", "", PAGE, flags=re.S)
    for bad in ("מובטח", "WhatsApp", "וואטסאפ", "כל קובץ", "נגבה בשבילך", "הוצל״פ"):
        assert bad not in text, bad
