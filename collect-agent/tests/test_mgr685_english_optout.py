"""מנהל 685 · הסרה באנגלית שלא נתפסה (חוק התקשורת §30א — הסרה-בחסר).

באג: «opt out» / «quit texting me» לבד ⇒ `unknown` (אין הסרה); «ok stop, i'll pay next week» / «fine, stop. I'll pay
friday» / «i paid yesterday, opt out» ⇒ הבטחה / «שילמתי» בלבד ⇒ השהיה, והתזכורות חוזרות למי שביקש להפסיק.
תיקון: `RX[OPT_OUT]` («opt out», «quit <פועל שליחה>») + `_OPTOUT_CLAUSE_EN` (מילת הסרה עם מילוי כפסוקית שלמה).
הכוונה האחרת נשארת משנית; ניסוחים שאינם בקשת הסרה נשארים כמו שהיו.
"""
from datetime import date

import pytest

from app.conversation import Context, Intent, OpenInvoice, Stop, detect, respond


def _ctx():
    return Context(today=date(2026, 12, 8), business="סטודיו דנה", customer_name="יוסי כהן",
                   invoices=(OpenInvoice("1042", 120000),), payment_link="https://pay.example/abc123",
                   channel="sms", footer_len=16)


ALONE = ["opt out", "Opt out", "OPT OUT", "opt-out", "opt me out", "opt us out", "I want to opt out", "opting out",
         "how do i opt out?", "please opt me out", "quit texting", "quit texting me", "quit messaging me",
         "quit calling me", "quit sending me this", "quit bothering me", "quit emailing me", "pls quit spamming"]

MIXED = [("ok stop, i'll pay next week", Intent.PROMISE), ("fine, stop. I'll pay friday", Intent.PROMISE),
         ("alright stop, i will pay monday", Intent.PROMISE), ("ok ok stop, paying tomorrow", Intent.PROMISE),
         ("yes stop, i'll pay tomorrow", Intent.PROMISE), ("i'll pay tomorrow, ok stop now", Intent.PROMISE),
         ("opting out. will pay friday", Intent.PROMISE), ("i'll pay tomorrow, opt out", Intent.PROMISE),
         ("well stop, i paid", Intent.PAID_CLAIM), ("no stop. i paid", Intent.PAID_CLAIM),
         ("i paid yesterday, opt out", Intent.PAID_CLAIM), ("i paid, opt me out", Intent.PAID_CLAIM),
         ("i paid yesterday, quit texting", Intent.PAID_CLAIM), ("i paid, ok unsubscribe", Intent.PAID_CLAIM),
         ("i can't pay right now, ok stop", Intent.CANT_PAY)]

# לא בקשת הסרה — חייב להישאר בלי opt_out
NOT_OPTOUT = ["don't opt me out", "i don't want to opt out, i'll pay tomorrow", "do not opt me out",
              "i'm not opting out, will pay friday", "i want to opt out of the payment plan",
              "can i opt out of the arrangement?", "i quit texting you, i'll call", "i'll pay tomorrow, don't stop",
              "you text me non-stop, i'll pay tomorrow", "i'm at the bus stop, i'll pay tomorrow",
              "ok stop the late fee, i'll pay tomorrow", "ok stop by tomorrow, i'll pay then",
              "ok, stop worrying, i'll pay tomorrow", "i can't stop, paying tomorrow",
              "the payments never stop, i'll pay friday", "i'll stop by tomorrow and pay",
              "if i pay tomorrow will you stop?", "i quit my job, can't pay", "what are my options? i'll pay friday"]

# היה הסרה לפני 685 — נשאר
STILL = ["stop", "ok stop", "STOP. I already paid", "i'll pay tomorrow, stop", "unsubscribe", "please stop",
         "stop texting me", "i'll pay tomorrow, please stop", "אשלם מחר, הסר", "תפסיקו"]


@pytest.mark.parametrize("t", ALONE)
def test_alone_is_optout(t):
    d = respond(t, _ctx())
    assert d.intent is Intent.OPT_OUT, t
    assert d.stop is Stop.PERMANENT


@pytest.mark.parametrize("t,other", MIXED)
def test_mixed_keeps_both(t, other):
    d = respond(t, _ctx())
    assert d.intent is Intent.OPT_OUT, t
    assert d.stop is Stop.PERMANENT
    assert other in d.secondary
    assert d.promise_date is None      # מי שביקש להפסיק לא מקבל מעקב-הבטחה


@pytest.mark.parametrize("t", NOT_OPTOUT)
def test_not_an_optout(t):
    assert Intent.OPT_OUT not in detect(t, _ctx()), t


@pytest.mark.parametrize("t", STILL)
def test_existing_optouts_unchanged(t):
    assert Intent.OPT_OUT in detect(t, _ctx()), t
