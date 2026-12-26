"""מנהל 1020 (מבקר 834 · XXXXXXXXXXXXXXXXXXXXXX 🟠): «חצי עכשיו וחצי ביום שישי» ⇒ הבטחה בשני מועדים, לא טיוטה סותרת.

היה: PLAN_REQUEST עם טיוטה «3 תשלומים חודשיים של 400 ₪» / «600 ב-15.11, 600 ב-15.12» — חודש נוסף שהלקוח/ה לא ביקש/ה.
עכשיו: PROMISE ל-היום (8.11) על חצי + `rest_promised` למועד השני, כמו המקבילה המספרית «אשלם 600 היום ו-600 ביום שישי».
מתקבל רק כשמנהל 1012 מאשר (`rest_promised`); כל השאר נשאר כמו שהיה.
"""
from datetime import date

import pytest

from app.conversation import NOW_SPLIT_TAG_1020, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


FIXED = [
    ("I'll pay half now and half Friday", "13.11"),
    ("I can pay half now and the rest Friday", "13.11"),
    ("אשלם חצי עכשיו וחצי ביום שישי", "13.11"),
    ("חצי עכשיו וחצי ביום שישי", "13.11"),
    ("חצי היום וחצי ביום שישי", "13.11"),
    ("אשלם חצי היום וחצי ביום שישי", "13.11"),
    ("I'll pay half today and half Friday", "13.11"),
    ("half now, half next week", "19.11"),
    ("I'll pay 600 now and 600 on Friday", "13.11"),
    ("We will pay half right now and the rest on Thursday", "12.11"),
    ("אשלם חצי מיד וחצי ביום חמישי.", "12.11"),
    ("נשלם חצי כבר עכשיו ואת השאר ביום רביעי", "11.11"),
]


@pytest.mark.parametrize("text,rest", FIXED)
def test_now_split_is_two_date_promise(text, rest):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.stop is Stop.PAUSE, (d.intent, d.owner_summary)
    assert d.promise_date == date(2026, 11, 8)
    assert d.promised_agorot == 60000
    assert {"partial_promise", "rest_promised"} <= set(d.tags)
    assert "היתרה 600 ₪ הובטחה עד" in d.owner_summary and rest in d.owner_summary
    assert "טיוטת הצעה" not in d.owner_summary and "400 ₪" not in d.owner_summary
    assert text[:20] in d.owner_summary   # ההודעה המקורית בכרטיס, לא הצורה המנורמלת
    assert "פריס" not in (d.reply or "")


def test_tag_only_when_rewritten():
    assert NOW_SPLIT_TAG_1020 in _d("חצי עכשיו וחצי ביום שישי").tags
    assert NOW_SPLIT_TAG_1020 not in _d("אשלם 600 היום ו-600 ביום שישי").tags


UNCHANGED_PLAN = [
    "אשלם חצי עכשיו וחצי בחודש הבא",       # מעל התקרה — פריסה אמיתית
    "חצי עכשיו וחצי אחר כך",               # בלי מועד
    "אפשר חצי עכשיו וחצי ביום שישי?",       # שאלה
    "אשלם חצי עכשיו וחצי אולי ביום שישי",   # היסוס
    "I'll pay half now and half next month",
    "half now and the other half later",
]


@pytest.mark.parametrize("text", UNCHANGED_PLAN)
def test_real_plan_requests_untouched(text):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST and NOW_SPLIT_TAG_1020 not in d.tags


def test_amounts_not_completing_balance_untouched():
    for text in ("אשלם 600 עכשיו ו-500 ביום שישי", "I'll pay 600 today and 500 on Friday"):
        d = _d(text)
        assert d.intent is Intent.PROMISE and "rest_promised" not in d.tags and "נשארת פתוחה" in d.owner_summary


def test_odd_half_not_normalised():
    # 1,205.50 ₪ — חצי אינו בשקלים שלמים ⇒ לא מנרמלים למספר, נשאר כמו קודם
    d = _d("חצי עכשיו וחצי ביום שישי", total=120550)
    assert NOW_SPLIT_TAG_1020 not in d.tags


def test_amount_then_half_untouched():
    assert NOW_SPLIT_TAG_1020 not in _d("600 עכשיו וחצי ביום שישי").tags


def test_canonical_form_no_recursion():
    for text in ("אשלם 600 היום ו-500 ביום שישי", "i'll pay 600 today and 500 on friday."):
        assert _d(text).intent is Intent.PROMISE
