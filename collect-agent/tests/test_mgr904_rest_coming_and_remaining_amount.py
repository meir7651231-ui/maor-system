"""מנהל 904 (שארית 899 (א) + (ב)).
(א) היתרה כנושא של פועל עתידי בלי גוף ראשון — «I paid but the rest is coming next week», «the balance will follow
tomorrow», «שילמתי, היתרה תגיע בשבוע הבא» — נרשם חלקי בלי מועד ליתרה (847 דרש «אשלם» / «I'll pay»), וההשהיה יכלה
להיגמר לפני המועד שהלקוח נקב. התיקון: `_rest_coming_date_904`.
(ב) «I paid the remaining 300» / «שילמתי את היתרה של 300» / «שילמתי את ה-300 שנשארו» — הסכום לא נקרא (מספר אחרי
«remaining / יתרה» נחשב שארית) ⇒ «ששילם/ה 1,200 ₪». התיקון: `_PAID_REMAINING_904_RX` ב-`extract_paid_amount`.
"""
from datetime import timedelta

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


REST_COMING = [
    "I paid but the rest is coming next week", "I paid, the balance will follow tomorrow",
    "I paid but the remainder will come on Sunday", "I paid part, the rest will be paid on Sunday",
    "I paid 500, the rest is coming next week", "I paid, the remaining amount will be transferred tomorrow",
    "שילמתי, היתרה תגיע בשבוע הבא", "שילמתי, השאר יועבר מחר", "שילמתי חלק, היתרה תשולם ביום ראשון",
    "שילמתי 500, היתרה תגיע מחר",
]

NO_DATE = [
    "I paid, the rest is coming soon",                               # מועד עמום
    "I paid, the rest is not coming next week",                      # שלילה
    "I paid, the rest won't come next week",
    "I paid, the rest will come next week if you fix the invoice",   # תנאי
    "שילמתי, היתרה לא תגיע מחר", "שילמתי, היתרה תגיע מחר אם תתקנו את החשבונית", "שילמתי, היתרה אולי תגיע מחר",
]


@pytest.mark.parametrize("text", REST_COMING)
def test_rest_coming_records_date(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "partial" in d.tags and "rest_promised" in d.tags, (text, d.tags)
    assert "התחייב/ה לשלם את היתרה עד" in _pre(d), _pre(d)
    assert d.promise_date is not None and d.pause_until >= d.promise_date + timedelta(days=1)


@pytest.mark.parametrize("text", NO_DATE)
def test_negated_conditional_or_vague_records_no_date(text):
    d = _d(text)
    assert "rest_promised" not in d.tags and d.promise_date is None, (text, d.tags, d.promise_date)
    assert "partial" in d.tags


def test_full_payment_never_gets_rest_date():
    for text in ("I paid everything, the receipt is coming tomorrow?", "שילמתי הכל", "I paid the rest"):
        d = _d(text)
        assert "rest_promised" not in d.tags, (text, d.tags)


REMAINING_AMOUNT = [
    "I paid the remaining 300", "I paid the remaining 300 yesterday", "I already paid the remaining 300 nis",
    "I paid the rest, 300", "I paid the balance of 300", "I paid the rest of the 300",
    "שילמתי את היתרה של 300", "שילמתי את ה-300 שנשארו", "שילמתי את היתרה בסך 300 ש\"ח", "העברתי את השאר, 300",
]


@pytest.mark.parametrize("text", REMAINING_AMOUNT)
def test_paid_the_remaining_amount_is_read(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "partial" in d.tags, (text, d.intent, d.tags)
    assert "חלק (300 ₪) מתוך 1,200 ₪" in _pre(d) and "ששילם/ה 1,200 ₪" not in _pre(d), _pre(d)


@pytest.mark.parametrize("text", [
    "I paid the rest", "I paid the balance", "שילמתי את היתרה", "שילמתי את כל היתרה",   # בלי סכום ⇒ מלא (899)
    "I paid the remaining 1200", "שילמתי את היתרה של 1200",                             # הסכום = החוב ⇒ מלא
    "I paid the rest, 3 days ago", "I paid the remaining 2 invoices",                    # מספר שאינו סכום
])
def test_stays_full(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "partial" not in d.tags, (text, d.tags)
    assert "ששילם/ה 1,200 ₪" in _pre(d), _pre(d)


@pytest.mark.parametrize("text", ["שילמתי אבל נשאר עוד 300", "I paid but there's still 300 left",
                                  "I paid, the rest, 300, is still outstanding"])
def test_remainder_amount_is_not_the_paid_amount(text):
    """899 נשאר: סכום השארית אינו הסכום ששולם."""
    d = _d(text)
    assert "partial" in d.tags and "חלק מתוך 1,200 ₪" in _pre(d) and "(300 ₪)" not in _pre(d), _pre(d)


def test_foreign_currency_remaining_not_converted():
    d = _d("I paid the remaining 300 dollars")
    assert "paid_foreign_currency" in d.tags and "(300 ₪)" not in _pre(d)


@pytest.mark.parametrize("text", ["I paid but the rest is coming next week", "I paid the remaining 300"])
def test_end_to_end(svc, text):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", text)
    pre = (out.get("owner_summary") or "").split("ההודעה:")[0]
    assert "חלק" in pre and "ששילם/ה 1,200 ₪" not in pre, pre
