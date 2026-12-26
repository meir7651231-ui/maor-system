"""מנהל 1032 · מבקר 844 (HHHHHHHHHHHHHHHHHHHHHHH): הבטחה במכפיל ⇒ ⚠️ מעל-היתרה, כמו «אשלם 150% מחר» / «אשלם 2400 מחר».

הבאג: «אשלם כפול מחר» / «אשלם פי 2 מחר» / «I'll pay double tomorrow» / «I'll pay twice the amount tomorrow» ⇒ PROMISE
בלי תגים — 2,400 ₪ על חוב של 1,200 נבלע בכרטיס «התחייב/ה לשלם עד 9.11». וגם «שילמתי פי 2» ⇒ PAID_CLAIM בלי
overpaid_claim (מול «שילמתי כפול»). עוד: «אשלם 300 מחר ופי 2 ביום שישי» ⇒ הכרטיס אמר «ועוד 2 ₪ עד יום שישי».
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,label,amount", [
    ("אשלם כפול מחר", "כפול מהחוב", "2,400 ₪"),
    ("אשלם מחר כפול", "כפול מהחוב", "2,400 ₪"),
    ("אשלם פי 2 מחר", "פי 2 מהחוב", "2,400 ₪"),
    ("אשלם פי שניים מחר", "פי 2 מהחוב", "2,400 ₪"),
    ("אשלם פי 1.5 מחר", "פי 1.5 מהחוב", "1,800 ₪"),
    ("אשלם כפול מהחוב ביום שישי", "כפול מהחוב", "2,400 ₪"),
    ("נעביר לכם פי שלוש מחר", "פי 3 מהחוב", "3,600 ₪"),
    ("I'll pay double tomorrow", "כפול מהחוב", "2,400 ₪"),
    ("I'll pay twice the amount tomorrow", "כפול מהחוב", "2,400 ₪"),
    ("I will pay triple on Friday", "פי 3 מהחוב", "3,600 ₪"),
    ("I'll pay 2 times the amount tomorrow", "פי 2 מהחוב", "2,400 ₪"),
])
def test_multiplier_promise_warns(text, label, amount):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert "promise_over_balance" in d.tags, d.tags
    assert "partial_promise" not in d.tags
    assert d.promised_agorot is None          # לא קובעים סכום
    assert d.owner_summary.startswith("⚠️ ")
    assert label in d.owner_summary and amount in d.owner_summary and "1,200 ₪" in d.owner_summary
    assert any("המכפיל שננקב גבוה מיתרת החוב" in a for a in d.owner_actions)


def test_classification_date_and_reply_unchanged():
    a, b = _d("אשלם כפול מחר"), _d("אשלם מחר")
    assert (a.intent, a.promise_date, a.stop, a.pause_until, a.reply, a.escalate) == (
        b.intent, b.promise_date, b.stop, b.pause_until, b.reply, b.escalate)


def test_no_date_still_warns():
    d = _d("אשלם כפול")
    assert "promise_over_balance" in d.tags and d.promise_date is None


@pytest.mark.parametrize("text", [
    "אשלם מחר",
    "אולי אשלם כפול מחר",              # היסוס
    "אשלם כפול מחר?",                  # שאלה
    "אשלם כפול אם תורידו את הריבית",   # תנאי
    "אשלם כפול מהריבית מחר",           # מכפיל של דבר אחר
    "אשלם כפול 3 מחר",                 # כמות, לא מכפיל של החוב
    "אשלם פי 1 מחר",                   # לא מעל היתרה
    "אשלם כפול מחר והשאר ביום שישי",   # «השאר» ⇒ בעל העסק מכריע
    "I'll pay twice a month",          # תדירות
    "I'll pay 2 times",                # בלי «the amount»
    "I'll pay double tomorrow, maybe",
    "אשלם פי 2 מהר יותר",              # מהירות, לא סכום
    "אשלם כפול ממה ששילמתי בחודש שעבר",  # מכפיל של סכום אחר
    "I'll pay double the minimum",     # מכפיל של דבר אחר
])
def test_not_flagged(text):
    assert "promise_over_balance" not in _d(text).tags


def test_installments_not_a_multiplier():
    d = _d("אשלם פי 2 תשלומים")
    assert d.intent != Intent.PROMISE or "promise_over_balance" not in d.tags


@pytest.mark.parametrize("text", ["שילמתי פי 2", "שילמתי פי שניים מהחוב", "העברתי לכם פי 2"])
def test_paid_multiplier_is_overpaid_claim(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "overpaid_claim" in d.tags, (d.intent, d.tags)


def test_paid_controls():
    assert "overpaid_claim" in _d("שילמתי כפול").tags
    assert "overpaid_claim" not in _d("שילמתי").tags
    assert "partial" in _d("שילמתי פי 2 פחות").tags
    assert "overpaid_claim" not in _d("שילמתי פי 2 מהר").tags


def test_second_clause_multiplier_not_read_as_two_shekels():
    d = _d("אשלם 300 מחר ופי 2 ביום שישי")
    assert "ועוד 2 ₪" not in d.owner_summary
    assert "second_partial_promised" not in d.tags
    assert "partial_promise" in d.tags and d.promised_agorot == 30000


def test_second_partial_still_works():
    d = _d("אשלם 300 מחר ו-300 ביום שישי")
    assert "second_partial_promised" in d.tags
