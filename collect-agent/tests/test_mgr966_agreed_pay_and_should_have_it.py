"""מנהל 966 · מבקר 785 + 786.

785: «סיכמנו / סגרנו / הסכמנו / דיברנו שאשלם ביום שישי» נקרא כמחלוקת («🔴 חולק/ת על החוב») — ההבטחה והתאריך אבדו.
     עכשיו: «ש» + פועל תשלום בגוף ראשון בלי סימן ניגוד ⇒ הדפוס של המחלוקת לא חל, וההודעה היא הבטחה.
786: «it's settled, you should have it already / by now», «settled, you should have received it» ⇒ היו UNKNOWN
     (התזכורות ממשיכות). עכשיו טענת תשלום — רק עם מילת סגירה / תשלום לפני, בלי שלילה / שאלה / מועד עתידי.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "date"), [
    ("סגרנו שאשלם ביום שישי", "2026-11-13"), ("סיכמנו שאשלם ביום שישי", "2026-11-13"),
    ("סגרנו שאשלם מחר", "2026-11-09"), ("סיכמנו שאעביר מחר", "2026-11-09"),
    ("סגרנו שאני משלמת בשישי", "2026-11-13"), ("סגרנו שאעביר מחר בבוקר", "2026-11-09"),
])
def test_agreed_that_i_pay_is_promise_with_date(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)


@pytest.mark.parametrize(("text", "bare"), [
    ("דיברנו שאשלם בסוף החודש", "אשלם בסוף החודש"), ("הסכמנו שאשלם ב-15 לחודש", "אשלם ב-15 לחודש"),
    ("הסכמנו שנשלם בסוף החודש", "נשלם בסוף החודש"), ("סיכמנו שאשלם בשני תשלומים", "אשלם בשני תשלומים"),
])
def test_agreed_prefix_reads_like_the_bare_sentence(text, bare):
    a, b = _d(text), _d(bare)
    assert a.intent is not Intent.DISPUTE
    assert (a.intent, a.promise_date) == (b.intent, b.promise_date)


def test_agreed_day_of_month_is_promise_with_date():
    # שארית 966 (ב) נסגרה במנהל 967: «ב-15» אחרי הפתיח מפוענח כמועד (ראו test_mgr967_agreed_day_and_end_of_week).
    d = _d("הסכמנו שאשלם ב-15")
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-15"


@pytest.mark.parametrize("text", [
    "סיכמנו שאשלם 800", "סיכמנו שאשלם רק 800", "סיכמנו שאשלם 800 ולא 1200", "סיכמנו שאשלם אחרי שתתקנו",
    "סיכמנו שלא אשלם", "סיכמנו שאשלם פחות", "סיכמנו שהמחיר 800", "סיכמנו שאני משלם רק חצי",
    "סיכמנו שאשלם ביום שישי אבל הסכום לא נכון", "סגרנו על 800 לא 1200", "לא סגרנו על הסכום הזה",
    "סיכמנו אחרת", "סיכמנו על מחיר אחר", "סיכמנו שתחכו עד החודש הבא",
])
def test_real_dispute_stays_dispute(text):
    assert _d(text).intent is Intent.DISPUTE


@pytest.mark.parametrize("text", [
    "it's settled, you should have it already", "it's settled, you should have it by now",
    "settled, you should have received it", "paid, you should have it by now",
    "transferred it this morning, you should have it by now",
    "sent the money yesterday, you should have received it",
    "it's settled, you should have it already, check your account",
])
def test_should_have_it_is_paid_claim(text):
    assert _d(text).intent is Intent.PAID_CLAIM


@pytest.mark.parametrize("text", [
    "you should have it already", "you should have told me", "it's settled, you should have told me",
    "it's settled, you should check", "it's settled, you should have it by Friday",
    "it's settled, you should have it tomorrow", "it's settled, you should have it by now?",
    "it's not settled, you should have it by now", "it's settled, you should have it in writing",
    "settled, you should have received the receipt", "I sent the form, you should have it",
    "sent it yesterday, you should have it", "I transferred the file, you should have it",
])
def test_should_without_money_already_there_is_not_paid_claim(text):
    assert _d(text).intent is not Intent.PAID_CLAIM
