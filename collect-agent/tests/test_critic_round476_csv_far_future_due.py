"""מבקר 476 · LLLLLLLLL — מועד-תשלום בעוד עשרות שנים (2062 במקום 2026) נקלט בשקט מ-CSV.

`_parse_date` דוחה שנה מחוץ ל-2000–2099 (הפעלה 112: «0226»), אבל היפוך-ספרות נפוץ
«01/12/2062» (במקום 2026) או «2036» עובר בלי שגיאה ובלי אזהרה ⇒ החשבונית «עוד לא הגיע מועדה»
ל-36 שנה ⇒ אף תזכורת לא תצא, ובעל העסק בטוח שגבי גובה אותה.
הצפוי: מועד רחוק מהיום מעבר לטווח סביר (למשל > שנתיים) ⇒ שגיאת שורה / אזהרה, לא קליטה שקטה.
"""

from datetime import date

import pytest

from app.csv_import import parse

HEAD = "שם לקוח,טלפון,מספר חשבונית,סכום,תאריך לתשלום\n"


@pytest.mark.xfail(strict=True, reason="מבקר 476 LLLLLLLLL — מועד רחוק נקלט בשקט")
@pytest.mark.parametrize("due", ["01/12/2062", "01/12/2036", "2062-12-01"])
def test_far_future_due_not_silently_imported(due):
    raw = (HEAD + f"דנה לוי,0501234567,1010,1200,{due}\n").encode()
    r = parse(raw, today=date(2026, 12, 9))
    assert r.errors or not r.invoices
