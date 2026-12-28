"""מנהל 1045 · מבקר 856: «אשלם בעוד 3 ימים 300 ש"ח» / «תוך 48 שעות 300 שקל» / «I'll pay in 3 days 300» ⇒ היו הבטחה
בלי partial_promise («התחייב/ה לשלם עד 11.11» כאילו כל 1,200 ₪). עכשיו: סכום שבא אחרי משך נקרא כסכום חלקי — 3 ספרות
ומעלה, או מטבע מפורש. המועד לא משתנה."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,amount,day", [
    ('אשלם בעוד 3 ימים 300 ש"ח', 30000, "2026-11-11"),
    ("אשלם בעוד יומיים 300", 30000, "2026-11-10"),
    ("אשלם תוך 48 שעות 300 שקל", 30000, "2026-11-10"),
    ("אשלם 48 שעות מהיום 300", 30000, "2026-11-10"),
    ("אעביר לכם תוך שבוע רק 400", 40000, "2026-11-15"),
    ('אשלם בעוד 3 ימים, 300 ש"ח', 30000, "2026-11-11"),
    ("אשלם בעוד 3 ימים 15 שקל", 1500, "2026-11-11"),
    ("I'll pay in 3 days 300", 30000, "2026-11-11"),
    ("I'll pay within 48 hours just 250 nis", 25000, "2026-11-10"),
    ("we will send it in a week 500", 50000, "2026-11-15"),
])
def test_amount_after_duration_is_partial(text, amount, day):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "partial_promise" in d.tags, (d.intent, d.tags)
    assert d.promised_agorot == amount and str(d.promise_date) == day, (d.promised_agorot, d.promise_date)
    assert "נשארת פתוחה" in d.owner_summary


@pytest.mark.parametrize("text", [
    "אשלם בעוד 3 ימים",              # בלי סכום
    "אשלם בעוד 3 ימים 15",           # שתי ספרות בלי מטבע — אולי תאריך / שעה
    "אשלם בעוד שבוע 1200",           # כל היתרה
    "אשלם בעוד 3 ימים 50%",          # אחוז
    "אשלם בעוד 3 ימים 300 דולר",     # מטבע זר ⇒ 💱, לא partial
    "I'll pay in 3 days 300 dollars",
    "אשלם בעוד 3 ימים 300 בחודש",    # פריסה
    "אשלם בעוד 3 ימים 300 שקל בחודש",
    "אשלם בעוד 3 ימים ב-300 תשלומים",
    "לא אשלם בעוד 3 ימים 300",       # שלילה
])
def test_not_partial(text):
    d = _d(text)
    assert "partial_promise" not in d.tags and d.promised_agorot is None, (d.tags, d.promised_agorot)


def test_over_balance_after_duration_still_flagged():
    assert "promise_over_balance" in _d("אשלם בעוד יומיים 3000").tags


@pytest.mark.parametrize("text", ["אשלם 300 בעוד 3 ימים", "אשלם מחר 300", "אשלם 500 תוך 48 שעות"])
def test_amount_before_duration_unchanged(text):
    assert "partial_promise" in _d(text).tags


@pytest.mark.parametrize("text", ["אשלם 48 שעות אחרי המשכורת", "אשלם 48 שעות מהיום", "אשלם בעוד 30 דקות"])
def test_duration_alone_is_not_amount(text):
    assert "partial_promise" not in _d(text).tags      # 1041 / 1042 נשארים
