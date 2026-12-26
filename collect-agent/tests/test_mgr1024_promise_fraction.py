"""מנהל 1024 (מבקר 838 · BBBBBBBBBBBBBBBBBBBBBBB): שבר שאינו «חצי» בהבטחה ⇒ partial_promise עם הסכום המחושב.

היה: «אשלם רבע מחר» ⇒ PROMISE בלי partial_promise — בעל העסק קרא «התחייב/ה לשלם עד 9.11» כאילו כל ה-1,200 ₪.
עכשיו: רבע / שליש / שני שלישים / שלושה רבעים (עברית ואנגלית), וסדר הפוך «אשלם עכשיו חצי» / «pay tomorrow half».
"""
from datetime import date

import pytest

from app.conversation import Intent, _promised_fraction_1024, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,agorot,label", [
    ("אשלם רבע מחר", 30000, "רבע"),
    ("אשלם שליש מחר", 40000, "שליש"),
    ("אשלם מחר את הרבע", 30000, "רבע"),
    ("אשלם רבע מהסכום מחר", 30000, "רבע"),
    ("אשלם שני שליש מחר", 80000, "שני שלישים"),
    ("אשלם שני שלישים מחר", 80000, "שני שלישים"),
    ("אשלם שלושה רבעים מחר", 90000, "שלושה רבעים"),
    ("אעביר לך מחר שליש", 40000, "שליש"),
    ("I'll pay a quarter tomorrow", 30000, "רבע"),
    ("I'll pay a third tomorrow", 40000, "שליש"),
    ("I'll pay one third tomorrow", 40000, "שליש"),
    ("I'll pay two thirds tomorrow", 80000, "שני שלישים"),
    ("I'll pay three quarters tomorrow", 90000, "שלושה רבעים"),
    ("I'll pay a quarter of it tomorrow", 30000, "רבע"),
    ("אשלם עכשיו חצי", 60000, "חצי"),
    ("אשלם מיד חצי", 60000, "חצי"),
    ("I'll pay tomorrow half", 60000, "חצי"),
])
def test_fraction_promise_is_partial(text, agorot, label):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert "partial_promise" in d.tags, d.tags
    assert d.promised_agorot == agorot
    assert f"({label} מתוך 1,200 ₪" in d.owner_summary, d.owner_summary
    assert "נשארת פתוחה" in d.owner_summary
    assert "לברר מתי תשולם היתרה" in d.owner_actions


def test_date_and_pause_unchanged():
    d = _d("אשלם רבע מחר")
    assert d.promise_date == date(2026, 11, 9)
    assert "עד יום שני 9.11" in d.owner_summary


def test_rounds_down_to_agora():
    d = _d("אשלם שליש מחר", total=100000)
    assert d.promised_agorot == 33333


@pytest.mark.parametrize("text", [
    "אשלם רבע עכשיו והשאר ביום שישי",
    "אשלם שליש מחר והשאר ביום שישי",
    "I'll pay a quarter tomorrow and the rest on Friday",
])
def test_fraction_then_rest_with_date(text):
    d = _d(text)
    assert {"partial_promise", "rest_promised"} <= set(d.tags), d.tags
    assert "הובטחה עד יום שישי 13.11" in d.owner_summary
    assert "נשארת פתוחה" not in d.owner_summary


@pytest.mark.parametrize("text", [
    "אשלם בעוד רבע שעה",            # משך זמן
    "אשלם ברבע לשש",                # שעה
    "אולי אשלם רבע מחר",            # היסוס
    "לא אשלם רבע מחר",              # שלילה
    # הוצא: מבקר 843 (גבי מנוע 26.12) — שני חלקים שאינם מכסים ⇒ partial + התשלום השני בכרטיס
    # (נבדק ב-test_engine_843_s19_leftovers)
    "אשלם רבע מחר והשאר אולי ביום שישי",
    "אשלם רבע או שליש מחר",
    "I'll pay on the third",        # מועד
    "I'll pay next quarter",        # מועד
    "I'll pay the third installment tomorrow",
    "I'll pay in a quarter of an hour",
    "אשלם מחר",
    "אפשר לשלם רבע מחר?",
])
def test_not_a_fraction_promise(text):
    assert _promised_fraction_1024(text.translate(str.maketrans("ךםןףץ", "כמנפצ")).lower()) is None
    d = _d(text)
    assert not (d.promised_agorot in (30000, 40000) and "partial_promise" in d.tags), (d.tags, d.owner_summary)


def test_quarter_thousand_stays_amount():
    d = _d("אשלם רבע אלף מחר")
    assert d.promised_agorot == 25000


@pytest.mark.parametrize("text,want", [
    ("אשלם חצי מחר", 60000), ("אשלם מחר חצי", 60000), ("I'll pay half tomorrow", 60000), ("אשלם 300 מחר", 30000),
])
def test_existing_behaviour_locked(text, want):
    d = _d(text)
    assert "partial_promise" in d.tags and d.promised_agorot == want


def test_paid_quarter_unchanged():
    d = _d("שילמתי רבע")
    assert d.intent == Intent.PAID_CLAIM and "partial" in d.tags
