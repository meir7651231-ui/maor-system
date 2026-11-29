"""מנהל 506 (עיצוב, פתוח מאז 492): ספירת החשבוניות שיושפעו ממעבר מקור — מוצגת לפני השמירה.
הספירה חייבת להתאים למה שהמעבר עושה בפועל (492 אימוץ ל-CSV)."""
from __future__ import annotations

from app.service import source_switch_preview


def test_pure_counts():
    rows = [("1001", "greeninvoice", "1001"),        # GI פתוחה
            ("1002", "greeninvoice", "1002"),        # GI עם תאום CSV ⇒ לא תאומץ
            ("csv:1002", "csv", "1002"),
            ("icount:7", "icount", "7"),
            ("1003", "greeninvoice", "")]            # בלי מספר ⇒ לא מאומצת לקובץ
    p = source_switch_preview(rows, "greeninvoice")
    assert "greeninvoice" not in p
    assert p["csv"] == 2                              # 1001 + icount:7
    assert p["icount"] == 4                           # כל מה שלא של iCount (כולל ה-CSV)
    assert p["rivhit"] == 5


def test_empty_and_current_excluded():
    assert source_switch_preview([], "csv") == {"greeninvoice": 0, "icount": 0, "rivhit": 0, "ezcount": 0}


def test_preview_matches_actual_adoption(svc):
    """הספירה ל-CSV = מספר החשבוניות שהמעבר באמת מאמץ."""
    svc.sync()
    before = svc.design_settings()["source"]
    assert before["system"] == "greeninvoice"
    want = before["switch_preview"]["csv"]
    assert want > 0
    assert "greeninvoice" not in before["switch_preview"]
    n = svc._adopt_for_csv()
    assert n == want
    after = svc.design_settings()["source"]["switch_preview"]
    assert "csv" in after  # עדיין GI ⇒ אחרי האימוץ אין עוד מה לאמץ
    assert after["csv"] == 0
