"""מנהל 1012 · מבקר 827 (PPPPPPPPPPPPPPPPPPPPPP 🟠): הבטחה בשני תשלומים עם שני מועדים — מועד היתרה בכרטיס.

היה: «אשלם 300 מחר והשאר ביום שישי» ⇒ «היתרה 900 ₪ נשארת פתוחה» + «לברר מתי תשולם היתרה», אף שהלקוח/ה נקב/ה
מועד ליתרה; «אשלם חצי מחר וחצי ביום שישי» ⇒ «התחייב/ה לשלם עד 9.11» כאילו כל הסכום.
עכשיו: תג rest_promised, «היתרה … הובטחה עד יום שישי 13.11», פעולה «לוודא שהתקבלה». הסיווג, promise_date
(המועד הראשון) וההשהיה — בלי שינוי.
"""
from datetime import date

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,first,rest", [
    ("I'll pay 300 tomorrow and 900 on Friday", 30000, "900 ₪"),
    ("אשלם 300 עכשיו והשאר ביום שישי", 30000, "900 ₪"),
    ("אשלם מחר 300 ועוד 900 ביום שישי", 30000, "900 ₪"),
    ("אשלם 300 מחר ו-900 ביום שישי", 30000, "900 ₪"),
    ("אשלם מחר 300, 900 ב-13.11", 30000, "900 ₪"),
    ("אשלם 300 מחר ואת היתרה ביום שישי", 30000, "900 ₪"),
    ("אשלם חצי מחר וחצי ביום שישי", 60000, "600 ₪"),
    ("I'll pay half tomorrow and the rest Friday", 60000, "600 ₪"),
])
def test_split_promise_rest_date_on_card(text, first, rest):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert "partial_promise" in d.tags and "rest_promised" in d.tags
    assert d.promised_agorot == first
    assert f"היתרה {rest} הובטחה עד יום שישי 13.11" in d.owner_summary
    assert "נשארת פתוחה" not in d.owner_summary
    assert "לברר מתי תשולם היתרה" not in d.owner_actions
    assert any("13.11" in a and "לוודא שהתקבלה" in a for a in d.owner_actions)


@pytest.mark.parametrize("text", ["אשלם 300 מחר והשאר ביום שישי", "אשלם חצי מחר וחצי ביום שישי"])
def test_first_date_and_pause_unchanged(text):
    """ננעל: promise_date וההשהיה נשארים על המועד הראשון (9.11) — המועד השני בכרטיס בלבד."""
    d = _d(text)
    assert d.promise_date == date(2026, 11, 9)
    assert d.pause_until == date(2026, 11, 10)


@pytest.mark.parametrize("text", [
    "אשלם 300 מחר",                                   # בלי מועד שני
    # הוצא: מבקר 843 (גבי מנוע 26.12) — שני חלקים שאינם מכסים ⇒ partial + התשלום השני בכרטיס
    # (נבדק ב-test_engine_843_s19_leftovers)
    "אשלם 300 מחר והשאר ביום שישי אם אקבל משכורת",   # תנאי
    "אשלם 300 מחר והשאר אולי ביום שישי",             # היסוס
    "אשלם 300 מחר והשאר לא ביום שישי",               # שלילה
    "I'll pay 300 tomorrow and maybe 900 on Friday",
    "אשלם 300 ביום שישי והשאר מחר",                   # המועד של היתרה אינו מאוחר מהראשון
])
def test_not_rest_promised_stays_open(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert "rest_promised" not in d.tags and "rest_promise_over_limit" not in d.tags
    assert "partial_promise" in d.tags and "נשארת פתוחה" in d.owner_summary
    assert "לברר מתי תשולם היתרה" in d.owner_actions


# «אשלם חצי מחר» יצא מכאן במנהל 1017 (שארית 1012 (ב)) — עכשיו partial_promise; ראו test_mgr1017_promise_half.py
@pytest.mark.parametrize("text", ["אשלם מחר", "אשלם ביום שישי", "אשלם 1200 מחר"])
def test_no_split_no_change(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert "rest_promised" not in d.tags and "partial_promise" not in d.tags


def test_odd_total_half_not_guessed():
    """חוב שאינו מתחלק לשניים באגורות ⇒ לא מנחשים «חצי» — בלי סכום ובלי תג."""
    d = _d("אשלם חצי מחר וחצי ביום שישי", total=120001)
    assert "partial_promise" not in d.tags and "rest_promised" not in d.tags


def test_paid_then_rest_control():
    d = _d("שילמתי 300 והשאר ביום שישי")
    assert d.intent == Intent.PAID_CLAIM and "rest_promised" in d.tags


def test_qa46_t1_t3_second_date_on_card():
    """סט #46 (בדיקות 25.12): T1 «…600 on Tuesday and the rest on Friday», T3 «אעביר 400 מחר ואת היתר ב-20 לחודש»."""
    d = _d("I'll pay 600 on Tuesday and the rest on Friday")
    assert "rest_promised" in d.tags and "היתרה 600 ₪ הובטחה עד יום שישי 13.11" in d.owner_summary
    assert d.promise_date == date(2026, 11, 10)
    d = _d("אעביר 400 מחר ואת היתר ב-20 לחודש")
    assert "rest_promised" in d.tags and "היתרה 800 ₪ הובטחה עד יום שישי 20.11" in d.owner_summary
    assert d.promise_date == date(2026, 11, 9)
