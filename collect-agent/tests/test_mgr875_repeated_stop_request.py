"""מנהל 875 (מבקר 658 🔴 CCCCCCCCCCCCCCCC): בקשת הפסקה חוזרת לא נקלטה, ואחת קיבלה הצעת פריסה.

באג: «כבר ביקשתי שתפסיקו», «אמרתי לכם להפסיק», «ביקשתי הסרה» ⇒ «לא ברור» בלי עצירה; «כמה פעמים אני צריך לבקש
שתפסיקו?» ⇒ PLAN_REQUEST עם «הצעה לפריסת…» («כמה פעמים» נקרא כמספר תשלומים). עכשיו: פועל-בקשה + «שתפסיקו» / «להפסיק»
/ «הסרה» בלי מושא ⇒ הסרה לצמיתות, בלי הצעת פריסה.
"""
from __future__ import annotations

import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "כבר ביקשתי שתפסיקו", "אמרתי לכם להפסיק", "אמרתי לכם כבר להפסיק", "ביקשתי שתפסיקו", "ביקשנו שתפסיקו",
    "ביקשתי מכם להפסיק", "אמרתי לכם שתפסיקו", "מאות פעמים ביקשתי שתפסיקו", "ביקשתי הסרה", "כבר ביקשתי הסרה",
    "אני מבקש להפסיק", "כמה פעמים אני צריך לבקש שתפסיקו?", "כמה פעמים צריך להגיד לכם להפסיק",
    "ביקשתי שתפסיקו ואתם ממשיכים", "ביקשתי שתפסיקו ואתם ממשיכים לשלוח", "ביקשתי שתפסיקו, אשלם מחר",
    "ביקשתי שתפסיקו ואשלם מחר",
])
def test_repeated_stop_is_permanent_opt_out(text):
    d = _d(text)
    assert d.intent.value == "opt_out"
    assert d.stop is Stop.PERMANENT
    assert "פריס" not in (d.reply or "")


@pytest.mark.parametrize("text", [
    "לא ביקשתי שתפסיקו", "אף פעם לא ביקשתי שתפסיקו",                                   # שלילה
    "ביקשתי שתפסיקו לחייב אותי", "אמרתי לכם להפסיק את השירות", "ביקשתי להפסיק את המנוי",   # יש מושא
    "ביקשתי שתפסיקו את החוג", "ביקשתי הסרה של העמלה",
    "ביקשתי להפסיק והמשכתם לחייב",                                                    # הפסקת שירות / חיוב
    "אמרתי לבן שלי להפסיק",                                                           # נמען אחר
    "כמה תשלומים אפשר?",
])
def test_controls_are_not_opt_out(text):
    d = _d(text)
    assert d.intent.value != "opt_out"
    assert d.stop is not Stop.PERMANENT


def test_stop_with_dispute_is_removed_and_escalated():
    """בקשת הפסקה + טענה נגד החוב ⇒ הסרה לצמיתות והסלמה דחופה (כמו «לא הזמנתי כלום, תפסיקו לשלוח»)."""
    d = _d("אמרתי לכם להפסיק, ביטלתי את המנוי")
    assert d.stop is Stop.PERMANENT
    assert d.escalate.name == "URGENT"
