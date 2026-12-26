"""מבקר 842 · FFFFFFFFFFFFFFFFFFFFFFF 🟡: הבטחה באחוז מעל 100% ⇒ PROMISE רגיל, בלי אזהרת מעל-היתרה.

«אשלם 1500 מחר» ⇒ ⚠️ promise_over_balance «יותר מיתרת החוב (1,200 ₪)» (תקין, 1015). ו-«אשלם 50% מחר» ⇒ partial 600
(תקין, 1026). אבל «אשלם 150% מחר» / «אשלם 200% מחר» / «I'll pay 150% tomorrow» / «אשלם 120% ביום שישי» / «אשלם 101%
מחר» ⇒ PROMISE בלי תגיות — לבעלים «התחייב/ה לשלם עד 9.11» כאילו הכול בסדר; 1,800 ₪ על חוב של 1,200 ₪ (טעות או חוב
נוסף) נבלע בלי אזהרה.
בקרות: «אשלם 1500 מחר» ⇒ promise_over_balance; «אשלם 100% מחר» בלי promise_over_balance.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם 150% מחר", "אשלם 200% מחר", "I'll pay 150% tomorrow", "אשלם 120% ביום שישי"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFFFFFFFFFFF: «אשלם 150% מחר» בלי promise_over_balance")
@pytest.mark.parametrize("text", CASES)
def test_percent_over_100_warns(text):
    d = _d(text)
    assert "promise_over_balance" in d.tags, (d.intent, d.tags)


def test_control_amount_over_balance():
    assert "promise_over_balance" in _d("אשלם 1500 מחר").tags


def test_control_full_percent():
    assert "promise_over_balance" not in _d("אשלם 100% מחר").tags
