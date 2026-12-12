"""מבקר סבב 524 · UUUUUUUUUU (תוקף את מנהל 786 / TTTTTTTTTT).

786: בקובץ בלי שורת שמות — אם **שום** שם עמודה לא זוהה בשורה הראשונה (`recognized=bool(idx)` ב-`parse`) ויש בה תא
דמוי-נתון ⇒ «נראה שאין בקובץ שורת שמות עמודות», בלי להציג את הערכים. אבל `_columns` מזהה עמודת «שולם» גם לפי
`_paid_like` (מילת תשלום-שהתקבל בשם). בייצוא חשבוניות בלי כותרות, עמודת הסטטוס היא נתון: «שולם» / «התקבל».
התא הזה נספר כשם עמודה מזוהה ⇒ `recognized=True` ⇒ ההודעה הישנה חוזרת: «העמודות שנמצאו בקובץ: «1001», «דנה כהן»,
«1200», «שולם»» — שם הלקוחה כ«עמודה», בלי לומר שחסרה שורת כותרות. בדיוק הכשל של TTTTTTTTTT.

מצופה: שורה ראשונה שרובה נתונים (מספר מסמך / סכום / טלפון) לא נחשבת שורת שמות רק בגלל תא סטטוס דמוי-«שולם» —
ההודעה אומרת שאין שורת שמות ולא מציגה את שם הלקוחה.
"""
from __future__ import annotations

import pytest

from app.csv_import import parse


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUU: תא «שולם» בשורה בלי כותרות נספר כשם עמודה")
@pytest.mark.parametrize("status", ["שולם", "התקבל"])
def test_headerless_row_with_paid_status_is_still_treated_as_data(status):
    raw = (f"1001,דנה כהן,050-1234567,1200,{status}\n"
           "1002,משה לוי,052-7654321,300,פתוח\n").encode()
    with pytest.raises(ValueError) as ei:
        parse(raw)
    msg = str(ei.value)
    assert "חסרות עמודות חובה" in msg
    assert "דנה כהן" not in msg, msg
