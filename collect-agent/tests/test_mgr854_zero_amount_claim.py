"""מנהל 854 (שארית 851 / 852): «שילמתי 0» / «שילמתי אפס» / «שילמתי כלום» / «paid nothing» — בלי אחוז. חוב 1,200 ₪.
לפני התיקון: טענת תשלום מלאה — «תודה… עצרנו את התזכורות» + השהיה, וכרטיס «טוען/ת ששילם/ה 1,200 ₪».
עכשיו, כמו 0% (851): לא טענת תשלום, בלי תשובה ובלי השהיה; כרטיס לבעל העסק (zero_amount_claim).
רק כשהאפס צמוד לפועל התשלום ואחריו סוף / פיסוק / מילת המשך מוכרת; «0 עמלה», «ב-0 תשלומים», 0%, טלפון — ללא שינוי.
"""
import pytest

from app.conversation import ZERO_AMOUNT_TAG, ZERO_PERCENT_TAG, Intent, Stop, _zero_amount_854, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי 0", "שילמתי אפס", "שילמתי 0 ₪", "שילמתי 0 שקל", "שילמתי אפס שקלים", "שילמתי 0.00", "שילמתי 0,00",
    'שילמתי 0 ש"ח', "שילמתי כלום", "שילמתי שום דבר", "העברתי 0", "שילמתי 0.", "שילמתי לכם אפס!", "שילמתי 0?",
    "שילמתי עד עכשיו 0", "שילמתי בינתיים אפס", "שילמתי 0 מתוך 1200", "שילמתי 0 מהחוב", "שילמתי 0 דולר",
    "paid 0", "I paid zero", "I paid nothing", "paid $0", "I've paid nothing so far", "paid 0 out of 1200",
])
def test_zero_amount_is_not_a_payment_claim(text):
    d = _d(text)
    assert d.intent == Intent.UNKNOWN and Intent.PAID_CLAIM not in d.secondary
    assert d.reply is None and d.stop == Stop.NONE and d.pause_until is None and d.paid_agorot is None
    assert ZERO_AMOUNT_TAG in d.tags and ZERO_PERCENT_TAG not in d.tags and "partial" not in d.tags
    assert "ששילם/ה 0 —" in d.owner_summary and "לא הושהו" in d.owner_summary
    assert "1,200 ₪" not in d.owner_summary


@pytest.mark.parametrize("text,intent", [
    ("שילמתי 0 אבל אשלם מחר", Intent.PROMISE),
    ("שילמתי 0 כי אין לי כסף", Intent.CANT_PAY),
    ("שילמתי אפס, לא מגיע לכם", Intent.DISPUTE),
])
def test_other_intent_in_the_message_is_kept(text, intent):
    d = _d(text)
    assert d.intent == intent and Intent.PAID_CLAIM not in d.secondary and ZERO_AMOUNT_TAG in d.tags
    assert "ששילם/ה 1,200" not in d.owner_summary


def test_zero_with_promise_does_not_thank_for_payment():
    assert "תודה שעדכנתם" not in (_d("שילמתי 0 אבל אשלם מחר").reply or "")


@pytest.mark.parametrize("text", [
    "שילמתי 0 עמלה", "שילמתי אפס עמלות", "שילמתי 0 ריבית", 'שילמתי 0 שקל מע"מ', "שילמתי ב-0 תשלומים",
    "שילמתי לפני 0 ימים", "שילמתי 0501234567", "שילמתי 05/12", "שילמתי 0 ו-1200", "שילמתי 0.5", "שילמתי 0,50",
    "שילמתי אפס מאמץ", "שילמתי אפסי", "paid nothing extra", "שילמתי 0. סתם, שילמתי 1200",
])
def test_zero_of_something_else_is_unchanged(text):
    d = _d(text)
    assert not _zero_amount_854(text) and ZERO_AMOUNT_TAG not in d.tags and d.intent == Intent.PAID_CLAIM


@pytest.mark.parametrize("text", ["שילמתי 0%", "שילמתי 0 אחוז", "שילמתי אפס אחוז", "שילמתי 0.0%", "paid 0%"])
def test_zero_percent_keeps_its_own_tag(text):
    d = _d(text)
    assert ZERO_PERCENT_TAG in d.tags and ZERO_AMOUNT_TAG not in d.tags and "0%" in d.owner_summary


@pytest.mark.parametrize("text,paid,tags", [
    ("שילמתי 1200", 120000, ()),
    ("שילמתי 100", 10000, ("partial",)),
    ("שילמתי 1200 ו-0 עמלה", 120000, ()),
    ("שילמתי", None, ()),
    ("שילמתי הכל", 120000, ()),
    ("שילמתי 50%", None, ("partial", "percent_claim")),
])
def test_unchanged(text, paid, tags):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and (d.paid_agorot, d.tags) == (paid, tags)


def test_not_paid_at_all_was_never_a_claim():
    d = _d("לא שילמתי כלום")
    assert d.intent != Intent.PAID_CLAIM and ZERO_AMOUNT_TAG not in d.tags


@pytest.mark.parametrize("text", ["שילמתי 0", "שילמתי אפס", "I paid nothing"])
def test_end_to_end_zero_amount_does_not_pause(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT COUNT(*) AS n FROM drafts WHERE body LIKE '%עצרנו את התזכורות%'")["n"] == 0
