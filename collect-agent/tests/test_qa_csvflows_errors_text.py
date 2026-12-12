"""גבי בדיקות (12.12, סט #30): errors_has / errors_not במריץ זרימות ה-CSV בודקים באמת את טקסט השגיאה.

סט #30 בודק הודעות ייבוא (786–788: קובץ בלי שורת שמות לא מציג את נתוני הלקוחה). בדיקה שלא נכשלת כשצריך
הייתה מעבירה את הסט «ירוק» בלי לבדוק כלום, ולכן כאן היא נבדקת בשני הכיוונים על שגיאת ייבוא אמיתית (סכום לא מספרי).
"""
from __future__ import annotations

from evals.csv_flows import _CHECKED, run_flow

BAD = ["9001,דנה כהן,050-1234567,,abc,2026-10-01"]   # סכום לא מספרי ⇒ שגיאת שורה עם טקסט


def _fails(expect: dict) -> list[str]:
    fails, _notes = run_flow({"id": "t", "steps": [{"csv": BAD, "expect": {"imported": 0, **expect}}]})
    return fails


def test_keys_are_registered():
    assert {"errors_has", "errors_not"} <= _CHECKED   # אחרת המריץ מסמן «ציפייה שלא נבדקת»


def test_errors_has_fails_when_text_missing():
    assert _fails({"errors_has": ["@@לא-קיים@@"]})
    assert _fails({"errors_has": [""]}) == []          # תת-מחרוזת ריקה תמיד קיימת — שגיאה יש


def test_errors_not_fails_when_text_present():
    assert _fails({"errors_not": ["@@לא-קיים@@"]}) == []
    assert _fails({"errors_not": [""]})                # יש טקסט שגיאה ⇒ «» מופיע ⇒ נכשל
