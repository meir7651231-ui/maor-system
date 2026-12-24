"""מנהל 798 — שני ממצאי מבקר 533.

CCCCCCCCCCC: «do not contact me before Sunday» (בקשה זמנית, במילים מלאות או בקיצור) הוסרה לצמיתות. עכשיו: לא הסרה;
רצפת ההגנה משהה ומעלה כרטיס לבעל העסק — לא ממשיכים לשלוח בתוך החלון, ולא מאבדים את הלקוח לתמיד.
BBBBBBBBBBB: «Payment completed / done / made / sent», «check sent», «I sent a check» היו «לא ברור» ⇒ התזכורות המשיכו
למי שכתב ששילם.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect

WINDOW = [
    "do not contact me before Sunday", "don't contact me before Sunday", "Do not contact me until next week",
    "don't text me until next week", "Never text me on Shabbat", "don't text me on saturdays",
    "do not contact me today", "do not text me this week", "do not send me messages this week",
    "do not email me until January", "do not contact me till the 15th", "Do not contact me again until tomorrow",
    "please do not message me for now", "don't text me for the next few days", "do not contact us before 1/1",
    "do not text this number until Monday", "don't send me any more reminders this month",
    # גבי מנוע 24.12 (משפט 21.12 §23): «at night» — חלון חוזר ⇒ השהיה + כרטיס (היה הסרה)
    "do not text me at night",
]
PERMANENT = [
    "Do not contact me", "Never contact me again", "Do not send me messages",
    "Stop. Do not text me before Sunday", "unsubscribe, don't text me on saturdays",
    "do not contact me before you fix the invoice", "do not contact me until you fix the invoice",
    "don't text me", "do not contact me anymore", "Do not contact me. Until when will this go on",
]


@pytest.mark.parametrize("text", WINDOW)
def test_time_window_is_not_permanent_optout(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", PERMANENT)
def test_no_window_or_extra_stop_is_still_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text", ["do not contact me before Sunday", "don't text me until next week",
                                  "Never text me on Shabbat"])
def test_window_request_pauses_and_reaches_owner_not_removed(svc, text):
    """מקצה לקצה ב-SMS: לא opted_out, אבל מושהה (לא ממשיכים לשלוח בתוך החלון) ויש כרטיס לבעל העסק."""
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert not row["opted_out"]
    assert (row["paused_reason"] or "") != ""


def test_permanent_request_still_removes(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Do not contact me")
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"]


PAID = [
    "Payment completed", "Payment done", "Payment made", "payment sent", "check sent", "I sent a check",
    "payment sent yesterday", "payment made by bit", "my payment completed", "Hi, payment sent",
    "Hi Dana, the full payment was made yesterday", "payment is done", "We mailed the check",
    "did you get it? payment sent", "Cheque deposited", "Payment went through", "I've already sent you the check",
]
NOT_PAID = [
    "payment done tomorrow", "payment done by friday", "is the payment done?", "Payment made?",
    "payment not completed", "payment was not sent", "payment isn't done", "payment never sent", "Payment failed",
    "let me know when payment is completed", "if payment is done why do you text", "when is the payment done",
    "how do I check sent messages", "payment request sent", "did you get the check sent last week?",
]


@pytest.mark.parametrize("text", PAID)
def test_noun_past_tense_payment_is_paid_claim(text):
    assert Intent.PAID_CLAIM in detect(text)


@pytest.mark.parametrize("text", NOT_PAID)
def test_lookalikes_are_not_paid_claim(text):
    assert Intent.PAID_CLAIM not in detect(text)


def test_i_will_send_a_check_is_promise_not_claim():
    got = detect("I'll send a check")
    assert Intent.PROMISE in got and Intent.PAID_CLAIM not in got


def test_payment_completed_pauses_reminders(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Payment completed")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE phone='050-1234567'")["paused_reason"] == "paid_claim"
