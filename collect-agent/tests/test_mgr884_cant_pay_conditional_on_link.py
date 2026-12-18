"""מנהל 884 (מבקר 665 · JJJJJJJJJJJJJJJJ 🟠): «לא יכול לשלם» שמותנה בקישור התשלום = בקשת קישור, לא קושי.
לפני התיקון: «if you don't send me the link I can't pay», «I can't pay without the link», «אני לא יכול לשלם בלי
הקישור» ⇒ CANT_PAY + הצעת פריסה + «סיפר/ה על קושי» לבעל העסק, בלי קישור. הלקוח רוצה לשלם וחסר לו הקישור.
ננעל גם מה שלא משתנה: קושי אמיתי, «even without the link», קושי נוסף באותה הודעה, וכוונה אחרת שגוברת.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


LINK = [
    "if you don't send me the link I can't pay",
    "if you dont send me the link i cant pay",
    "unless you send me the link I can't pay",
    "until you send me the link we cannot pay",
    "without the link I can't pay",
    "I can't pay unless you send me the link",
    "I can't pay if you don't send me the link",
    "I can't pay until you send me the link",
    "i cant pay without the link",
    "we won't be able to pay without the payment link",
    "אני לא יכול לשלם בלי הקישור",
    "בלי הקישור אני לא יכולה לשלם",
    "אם לא תשלחו את הקישור אני לא יכול לשלם",
    "אנחנו לא יכולים לשלם עד שתשלחו את הלינק",
    "אי אפשר לשלם בלי הקישור",
]


@pytest.mark.parametrize("text", LINK)
def test_cant_pay_conditional_on_link_gets_link_not_plan(text):
    d = _d(text)
    r = d.reply or ""
    assert d.intent.value == "how_to_pay", (text, d.intent)
    assert "https://" in r and "לפרוס" not in r, r


HARDSHIP = [
    "I can't pay right now",
    "אני לא יכול לשלם כרגע",
    "send me the link, I can't pay right now",
    "I can't pay, send me the link",
    "אני לא יכול לשלם, תשלחו לי את הקישור",
    "even without the link I can't pay",
    "I can't pay even if you send me the link",
    "גם בלי הקישור אני לא יכול לשלם",
    "אני לא יכול לשלם גם אם תשלחו את הקישור",
    "if you don't send me the link I can't pay, and I have no money anyway",
    "אין לי כסף, בלי הקישור אני לא יכול לשלם",
    "if I lose my job I can't pay, the link doesn't matter",
]


@pytest.mark.parametrize("text", HARDSHIP)
def test_real_hardship_stays_cant_pay(text):
    d = _d(text)
    assert d.intent.value == "cant_pay", (text, d.intent)
    assert "לפרוס" in (d.reply or "")


def test_other_intent_still_wins():
    assert _d("without the link I can't pay, I already paid half").intent.value == "paid_claim"


def test_plan_link_request_stays_plan_request():
    assert _d("I can't pay right now, unless you send me the link to a payment plan").intent.value == "plan_request"


def test_end_to_end_link_demand_is_not_reported_as_hardship(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I can't pay without the link")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "https://" in body and "לפרוס" not in body
