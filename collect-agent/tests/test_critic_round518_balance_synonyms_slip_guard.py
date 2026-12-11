"""מבקר סבב 518 · RRRRRRRRRR (תוקף את מנהל 779 / QQQQQQQQQQ).

779 מנרמל שמות עמודות, ומוסיף שומר: עמודה שלא זוהתה ושמה **נראה כמו יתרה** (`_BALANCE_LIKE` = מתחיל ב«יתרה/יתרת»,
או balance / outstanding / amount due) בזמן שהסכום נלקח מעמודת ברוטו ⇒ הקובץ נדחה בהודעה גלויה.

אבל השומר מכיר רק את המילים האלה. תוויות נפוצות לאותה עמודה בדיוק בייצוא הנהלת חשבונות — «סכום פתוח»,
«נותר לתשלום», «חוב פתוח», «Open Amount», «Amount Remaining» — לא מזוהות כ-amount וגם לא נתפסות בשומר ⇒
«סה"כ» (ברוטו) נקלט כחוב בשקט, בדיוק הכשל של QQQQQQQQQQ: חשבונית של 1,000 ₪ שנותרו בה 200 ₪ נקלטת כחוב
של 1,000 ₪.

מצופה: התוויות האלה מזוהות כעמודת היתרה, או לפחות נתפסות בשומר (דחייה גלויה) — לא ברוטו בשקט.
"""
from __future__ import annotations

import pytest

from app.csv_import import parse

HEADERS = ["סכום פתוח", "נותר לתשלום", "חוב פתוח", "Open Amount", "Amount Remaining"]


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRR: תווית יתרה נפוצה עוקפת את שומר 779 ⇒ ברוטו נקלט כחוב בשקט")
@pytest.mark.parametrize("balance_header", HEADERS)
def test_open_amount_synonym_is_not_silently_replaced_by_gross(balance_header):
    raw = ('מספר מסמך,שם לקוח,טלפון,סה"כ,' + balance_header + "\n"
           "1001,דנה כהן,0501234567,1000,200\n").encode()
    try:
        res = parse(raw)
    except ValueError:
        return                                   # דחייה גלויה של הקובץ — מקובל
    got = {i.number: i.amount_agorot for i in res.invoices}
    assert got.get("1001") in (20000, None), got
    if "1001" not in got:
        assert res.errors
