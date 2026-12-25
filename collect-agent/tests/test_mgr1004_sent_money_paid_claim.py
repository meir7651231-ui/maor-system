"""מנהל 1004 · מבקר 820 (IIIIIIIIIIIIIIIIIIIIII 🟠): «שלחתי» + כסף ⇒ טענת תשלום (היה UNKNOWN, התזכורות ממשיכות).

הפועל «שלחתי / שלחנו» זוהה רק עם אמצעי («שלחתי בביט») או «שלחתי את הכסף» בלי «לך». עכשיו גם עם סכום
(2–6 ספרות או עם סימן מטבע) ועם «לך / לכם את הכסף / התשלום»; באנגלית «sent …» בלי נושא בתחילת משפט, ו-«I sent $N».
ננעל: ספירה של דברים שאינם כסף, טלפון, תאריך, שלילה, תנאי ושאלה — לא טענת תשלום.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שלחתי לך 1200 אתמול", "שלחתי 1200 בביט", "שלחתי לך אתמול 1200", "שלחתי לך 1200 אתמול ולא קיבלתי קבלה",
    "sent you 1200 this morning", "ok, sent 1200", "sent 1,200 yesterday",
])
def test_sent_money_full_amount_is_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM, (d.intent, d.tags)
    assert d.paid_agorot == 120000
    assert "partial" not in d.tags


# בלי סכום בהודעה ⇒ טענת תשלום בלי סכום (כמו «העברתי לך את הכסף»). «שלחנו לכם 1,200 ש"ח» — הכוונה מזוהה, הסכום
# עדיין לא נגזר (שארית 1004 ב-BACKLOG; «העברנו לכם 1,200 ש"ח» ⇒ 1,200 ₪).
@pytest.mark.parametrize("text", ["שלחתי לך את הכסף אתמול", "שלחתי לכם את התשלום", "sent the money this morning",
                                  "שלחנו לכם 1,200 ש\"ח"])
def test_sent_money_without_amount_is_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and "partial" not in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text,agorot", [("שלחתי לך 300 בביט", 30000), ("שלחתי 600", 60000)])
def test_sent_partial_amount(text, agorot):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and "partial" in d.tags and d.paid_agorot == agorot, (d.intent, d.tags)


def test_sent_partial_with_rest_promised_keeps_the_date():
    d = _d("שלחתי לך 300, את השאר אשלם מחר")
    assert d.intent is Intent.PAID_CLAIM, (d.intent, d.tags)
    assert {"partial", "rest_promised"} <= set(d.tags) and d.paid_agorot == 30000 and d.promise_date is not None


@pytest.mark.parametrize("text", ["I sent $1,200 yesterday", "I sent $300 yesterday"])
def test_sent_dollars_is_foreign_currency_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM and "paid_foreign_currency" in d.tags, (d.intent, d.tags)
    assert d.paid_agorot is None            # סכום בדולר לא נרשם כשקלים


@pytest.mark.parametrize("text", [
    "שלחתי לך הודעה אתמול", "שלחתי לך 12 הודעות", "שלחתי לך 1200 הודעות", "שלחתי לך 3 מיילים", "שלחתי לך 20 תזכורות",
    "שלחתי 2024 חשבוניות", "שלחתי לך 100 אחוז", "שלחתי 0501234567", "שלחתי לך ל-0501234567", "שלחתי לך מייל ב-12.11",
    "שלחתי 12/11 מייל", "לא שלחתי לך 1200", "עוד לא שלחתי את הכסף", "אשלח לך 1200 מחר",
    "אם שלחתי 1200 למה אתם שולחים", "האם שלחתי לך 1200?",
    "sent you 20 emails", "sent 1200 messages", "sent 2024 invoices", "sent you an email yesterday",
    "I sent you 3 messages",
    "not sent the money yet", "haven't sent 1200 yet", "you sent 1200 reminders", "you sent the money request twice",
    "sent the payment link to my wife", "sent 2024 report", "שלחתי הזמנה 4512",
    "will be sent 1200 tomorrow", "if I sent 1200 why the reminders", "who sent this",
])
def test_not_a_payment_claim(text):
    d = _d(text)
    assert d.intent is not Intent.PAID_CLAIM, (d.intent, d.tags)


def test_sent_but_refuses_more_stays_dispute():
    assert _d("שלחתי לך 1200 אבל לא אשלם יותר").intent is Intent.DISPUTE
