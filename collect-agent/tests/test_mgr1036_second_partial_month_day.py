"""מנהל 1036 · מבקר 848 (🟠): חלק שני של פיצול שהמועד שלו יום-בחודש / תאריך מפורש אבד.

«אשלם 300 מחר ו-300 ב-20 לחודש» ⇒ בפסוקית השנייה שני מספרים (300 וה-20), ו-843 דרש מספר אחד ⇒ הכרטיס אמר
«היתרה 900 ₪ נשארת פתוחה» וה-300 של ה-20 נעלם. התיקון (`_day_number_1036`): מספר 1–31 אחרי מילת מועד ולפני
«לחודש» / סיומת סודרת / חודש במספר הוא המועד, לא סכום. כאן ננעלים גם השכנים שלא אמורים להשתנות.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TAG = "second_partial_promised"


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "second", "day"), [
    ("אשלם 300 מחר ו-300 ב-20 לחודש", "ועוד 300 ₪", "20.11"),
    ("אשלם 300 מחר ו-300 ב-20.11", "ועוד 300 ₪", "20.11"),
    ("אשלם 300 מחר ו-300 עד ה-20 לחודש", "ועוד 300 ₪", "20.11"),
    ("אשלם 300 היום ו-300 ב-15 לחודש", "ועוד 300 ₪", "15.11"),
    ("I'll pay 300 tomorrow and 300 on the 20th", "ועוד 300 ₪", "20.11"),
    ("אשלם 300 מחר ו-20 ב-20 לחודש", "ועוד 20 ₪", "20.11"),
    ("אשלם 300 מחר ו-300 ב-5 לחודש", "ועוד 300 ₪", "5.12"),
])
def test_second_part_on_month_day_is_kept(text, second, day):
    d = _d(text)
    assert d.intent == Intent.PROMISE and TAG in d.tags, d.tags
    assert second in d.owner_summary and day in d.owner_summary, d.owner_summary
    assert "היתרה 900 ₪ נשארת פתוחה" not in d.owner_summary


def test_first_date_and_pause_stay_on_first_payment():
    d = _d("אשלם 300 מחר ו-300 ב-20 לחודש")
    assert d.promise_date.isoformat() == "2026-11-09"
    assert "היתרה 600 ₪ נשארת פתוחה" in d.owner_summary


def test_far_second_date_is_not_self_approved():
    assert "לא אישרתי" in _d("אשלם 300 מחר ו-300 ב-5 לחודש").owner_summary


@pytest.mark.parametrize("text", [
    "אשלם 300 מחר ו-300 ב-20 שקל",          # 20 אינו מועד
    "אשלם 300 מחר ו-300 ב-20.11?",          # שאלה
    "אשלם 300 מחר ו-300 ב-9.11",            # המועד השני אינו מאוחר מהראשון
    "אולי אשלם 300 מחר ו-300 ב-20 לחודש",   # היסוס
])
def test_neighbours_without_second_part(text):
    assert TAG not in _d(text).tags


def test_installments_count_is_not_a_day():
    d = _d("אשלם 300 מחר ו-300 ב-2 תשלומים")
    assert d.intent == Intent.PLAN_REQUEST and TAG not in d.tags


def test_exact_completion_stays_rest_promised():
    d = _d("אשלם 300 מחר ו-900 ב-20 לחודש")
    assert "rest_promised" in d.tags and TAG not in d.tags


def test_past_payment_plus_promise_unchanged():
    d = _d("שילמתי 300 ו-300 אשלם ב-20 לחודש")
    assert d.intent == Intent.PAID_CLAIM and TAG not in d.tags


# שארית 1036 (שלושה חלקים) נסגרה ע״י גבי מנוע 26.12 — `_second_partial_843` הוכלל ל-2–4 חלקים (היה xfail)
@pytest.mark.parametrize("text", ["אשלם 300 מחר, 300 ביום שישי ו-300 בשבוע הבא",
                                  "אשלם 100 היום, 100 מחר ו-100 מחרתיים"])
def test_three_parts_open(text):
    assert TAG in _d(text).tags
