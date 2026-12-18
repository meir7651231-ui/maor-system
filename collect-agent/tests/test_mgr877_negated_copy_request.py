"""מנהל 877 (שארית 876 (ו)): «אל תשלחו חשבונית» קיבל מענה «בטח. נשלח לכם שוב את החשבונית».

באג: פועל-שליחה בשלילה + מסמך («ביקשתי שלא תשלחו לי חשבונית נוספת», «אל תשלחו לי פירוט», «don't send me the invoice
again», «קיבלתי את החשבונית, לא צריך לשלוח שוב») סווג «בקשת העתק» ⇒ מענה אוטומטי הפוך מהבקשה, ובעל העסק קיבל משימה
לשלוח שוב. עכשיו: לא בקשת העתק — «לא ברור» בלי מענה אוטומטי, עם הסלמה לבעל העסק (או הכוונה האחרת שבהודעה).
לא הסרה לצמיתות: «אל תשלחו חשבונית» אינו «אל תשלחו הודעות» — זו הכרעת מוצר.
"""
from __future__ import annotations

import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "ביקשתי שלא תשלחו לי חשבונית נוספת", "ביקשתי שלא תשלחו לי חשבונית", "אל תשלחו חשבונית", "אל תשלחו לי פירוט",
    "אין צורך לשלוח חשבונית נוספת", "קיבלתי את החשבונית, לא צריך לשלוח שוב", "קיבלתי את החשבונית, אין צורך לשלוח שוב",
    "לא צריך לשלוח לי את החשבונית שוב, יש לי",
    "don't send me the invoice again", "please do not resend the invoice", "no need to send the invoice again, got it",
])
def test_negated_send_is_not_a_copy_request(text):
    d = _d(text)
    assert d.intent.value == "unknown"
    assert d.reply is None                     # בלי «נשלח לכם שוב»
    assert d.stop is Stop.NONE                 # לא הסרה ולא השהיה — רק כרטיס לבעל העסק
    assert d.escalate.name == "NORMAL"


def test_negated_send_with_other_intent_keeps_the_other_intent():
    d = _d("אל תשלחו לי חשבונית, אני רוצה לדעת איך משלמים")
    assert d.intent.value == "how_to_pay"
    assert "נשלח לכם שוב" not in (d.reply or "")


@pytest.mark.parametrize("text", [
    "תשלחו לי שוב את החשבונית", "לא קיבלתי חשבונית, תשלחו", "אפשר לקבל העתק של החשבונית?",       # בקשה חיובית
    "אם לא תשלחו לי חשבונית אני לא משלם", "למה שלא תשלחו לי את החשבונית?",   # תנאי / הצעה
    "why don't you send me the invoice", "send me the invoice again",
    "לא ראיתי את החשבונית, אל תשלחו תזכורות עד שתשלחו אותה",                                  # בקשה חיובית לצד השלילה
])
def test_positive_copy_requests_unchanged(text):
    d = _d(text)
    assert d.intent.value == "copy_request"
    assert "נשלח לכם שוב" in (d.reply or "")


@pytest.mark.parametrize("text", [
    "אל תשלחו לי את החשבונית במייל, שלחו בוואטסאפ", "אל תשלחו חשבונית למייל הזה",   # העדפת ערוץ (605)
])
def test_channel_preference_unchanged(text):
    d = _d(text)
    assert d.intent.value == "copy_request"
    assert d.stop is Stop.PAUSE
    assert d.reply is None
