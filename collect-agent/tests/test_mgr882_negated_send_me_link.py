"""מנהל 882 (מבקר 663 · HHHHHHHHHHHHHHHH 🟠): «don't send me the link again» ⇒ היה HOW_TO_PAY + קישור התשלום במענה.

הכלל הישן של 251 («send me the link») תפס גם כשהפועל בשלילה; 880 נעל רק את הצורה בלי «me».
עכשיו: שלילה צמודה לפועל-שליחה + «me / us» + קישור / פרטי תשלום ⇒ לא בקשת קישור (כרטיס לבעל העסק, בלי מענה עם קישור).
מה שבמכוון לא השתנה ננעל כאן: בקשה חיובית, תלונה שהקישור לא הגיע, תנאי / הצעה, העדפת ערוץ, בקשה חיובית לצד השלילה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "don't send me the link again",
    "do not send me the link again",
    "don't send me the payment link",
    "Don’t send me the link again",
    "DONT SEND ME THE LINK",
    "please don't text us a payment link",
    "no need to send me the link",
    "never send me the link",
    "dont give me the link",
    "can you not send me the link",
    "don't send me bank details",
    "please do not resend me the link anymore",
])
def test_negated_send_me_link_gets_no_link(text):
    d = _d(text)
    assert d.intent.value != "how_to_pay", d.intent
    assert "https://" not in (d.reply or "")


@pytest.mark.parametrize("text", [
    "send me the link again",
    "just send me the link",
    "I lost the link",
    # תלונה שהקישור לא הגיע — עבר, לא ציווי בשלילה
    "you didn't send me the link",
    "I did not get it, send me the link",
    "I don't have the link, send me the link",
    "I don't know how to pay, send me the link",
    # הצעה = דרישה לקישור
    "why don't you send me the link",
    # בקשה חיובית לצד השלילה
    "don't send me the link again, I lost the link",
    "don't send me the link again. send me the link by tomorrow",
])
def test_positive_link_request_still_gets_link(text):
    d = _d(text)
    assert d.intent.value == "how_to_pay", d.intent
    assert "https://" in (d.reply or "")


def test_other_intent_wins_over_negated_link():
    assert _d("don't send me the link, I already paid").intent.value == "paid_claim"


def test_channel_preference_unchanged():
    # 605: «לא ב-SMS, במייל» — נשאר כמו קודם (how_to_pay בלי קישור במענה האוטומטי)
    d = _d("don't send me the link by sms, email it")
    assert d.intent.value == "how_to_pay"
    assert "https://" not in (d.reply or "")


def test_condition_is_not_treated_as_refusal():
    # «if you don't send me the link…» = דרישה לקישור. 882 נעל כאן cant_pay בלי לבדוק את התשובה (הצעת פריסה בלי
    # קישור) — מבקר 665 / מנהל 884: זו בקשת קישור, והתשובה נושאת אותו.
    d = _d("if you don't send me the link I can't pay")
    assert d.intent.value == "how_to_pay" and "https://" in (d.reply or "")


def test_end_to_end_no_link_draft(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "do not send me the payment link")
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "https://" not in row["body"]
