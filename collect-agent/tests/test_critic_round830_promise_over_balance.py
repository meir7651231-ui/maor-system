"""מבקר 830 · TTTTTTTTTTTTTTTTTTTTTT 🟡: הבטחה לסכום גבוה מהיתרה ⇒ PROMISE רגיל, בלי אזהרה (סכום שגוי / חוב אחר?).

«אשלם 2000 מחר» / «I'll pay 2000 tomorrow» / «אשלם 1500 ביום שישי» / «אעביר לך מחר 5000» / «אשלם 12000 מחר» (יתרה
1,200 ₪) ⇒ PROMISE בלי תג — לבעלים «התחייב/ה לשלם עד 9.11» כאילו הכול בסדר, אף שהסכום לא תואם (טעות הקלדה, חוב אחר,
או חשבונית שלא אצלנו). המקבילה בתשלום שבוצע תקינה: «שילמתי 2000» ⇒ PAID_CLAIM overpaid_claim («⚠️ … יותר מהחוב»).
בקרות: «שילמתי 2000» ⇒ overpaid_claim; «אשלם 1200 מחר» / «אשלם 300 מחר» בלי אזהרת מעל-היתרה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אשלם 2000 מחר", "I'll pay 2000 tomorrow", "אשלם 1500 ביום שישי", "אעביר לך מחר 5000"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _flagged(d):
    return any("over" in t for t in d.tags if t != "promise_over_limit") or "⚠️" in d.owner_summary


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTTTTTTTT: «אשלם 2000 מחר» בלי אזהרת מעל-היתרה")
@pytest.mark.parametrize("text", CASES)
def test_promise_over_balance_flagged(text):
    d = _d(text)
    assert _flagged(d), (d.intent, d.tags)


def test_control_paid_over():
    assert "overpaid_claim" in _d("שילמתי 2000").tags


@pytest.mark.parametrize("text", ["אשלם 1200 מחר", "אשלם 300 מחר"])
def test_control_not_flagged(text):
    assert not _flagged(_d(text))
