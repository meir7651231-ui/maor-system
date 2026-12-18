"""מנהל 880 (שארית 878 (א) 🟠): «תשלחו שוב את הקישור» / «תשלחו לי את הקישור» / «איבדתי את הקישור» ⇒ «לא ברור».

באג: רק «תשלחו (לי) קישור» (בלי «את», בלי «שוב») ו«קישור לתשלום» זוהו כ«איך משלמים». לקוח שמבקש את קישור
התשלום בניסוח הכי טבעי — «תשלחו לי שוב את הקישור» — לא קיבל אותו; נוצר רק כרטיס «לא זיהיתי» לבעל העסק.
עכשיו: בקשה חיובית לקישור (או הודעה שהקישור אבד), כשאין שום כוונה אחרת בהודעה ⇒ how_to_pay, אותו מענה
כמו «תשלחו קישור». שלילה, נמען אחר וערוץ מבוקש — לא השתנו.
"""
from __future__ import annotations

import pytest

from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


_BASE = "תשלחו קישור"          # הניסוח שזוהה מאז ומעולם — נקודת הייחוס


@pytest.mark.parametrize("text", [
    "תשלחו שוב את הקישור", "תשלחו לי שוב את הקישור", "תשלחו לי את הקישור", "תשלחו את הקישור שוב",
    "שלחו לי שוב את הלינק", "תשלחו עוד פעם את הקישור", "תעבירו לי שוב את הקישור",
    "אפשר לקבל שוב את הקישור", "תוכלו לשלוח לי שוב את הקישור בבקשה", "אשמח לקבל את הקישור שוב",
    "תודה, תשלחו שוב את הקישור",
    "איבדתי את הקישור", "לא מוצא את הקישור", "אין לי את הקישור", "מחקתי את ההודעה עם הקישור",
    "please resend the link", "I lost the link",
])
def test_link_request_gets_the_same_answer_as_the_classic_phrase(text):
    d, base = _d(text), _d(_BASE)
    assert d.intent.value == "how_to_pay"
    assert d.reply == base.reply and "https://" in d.reply
    assert d.stop is Stop.NONE
    assert d.escalate is Escalation.NONE
    assert d.auto_send == base.auto_send


def test_conditional_demand_for_link_is_a_link_request():
    d = _d("אם לא תשלחו את הקישור לא אוכל לשלם")
    assert d.intent.value == "how_to_pay" and "https://" in d.reply
    assert d.stop is Stop.NONE


def test_conditional_with_again_keeps_the_protective_floor():
    # «לא תשלחו שוב» נראה בטקסט הגולמי כהסרה ⇒ רצפת ההגנה נשארת: הקישור הוא טיוטה לאישור + כרטיס + השהיה
    d = _d("אם לא תשלחו שוב את הקישור לא אוכל לשלם")
    assert d.intent.value == "how_to_pay" and "https://" in d.reply
    assert d.auto_send is False
    assert d.escalate is not Escalation.NONE
    assert "protective_floor" in d.tags


@pytest.mark.parametrize("text", [
    "אל תשלחו שוב את הקישור", "אל תשלחו לי את הקישור", "לא צריך לשלוח את הקישור",
    "הקישור אצלי, אל תשלחו אותו שוב", "don't send the link again", "please don't resend the link",
])
def test_negated_request_does_not_get_the_link(text):
    d = _d(text)
    assert d.intent.value != "how_to_pay"
    assert "https://" not in (d.reply or "")
    assert d.escalate is not Escalation.NONE          # בעל העסק רואה כרטיס


@pytest.mark.parametrize("text", [
    "תשלחו שוב את הקישור לבעלי", "תשלחו את הקישור למספר 0501234567", "תשלחו את הקישור לא לי אלא לאשתי",
    "send the link to my husband",                    # נמען אחר — לא שולחים לבד ללקוח הזה
    "תשלחו את הקישור במייל",                           # ערוץ מבוקש
    "תשלחו לי את הקישור של החשבונית",                   # קישור למסמך, לא לתשלום
])
def test_other_recipient_channel_or_document_link_is_unchanged(text):
    d = _d(text)
    assert d.intent.value != "how_to_pay"
    assert "https://" not in (d.reply or "")


@pytest.mark.parametrize("text,intent", [
    ("תשלחו לי את הקישור ואשלם מחר", "promise"),
    ("שילמתי כבר, למה לשלוח את הקישור", "paid_claim"),
    ("אין לי את הקישור ואין לי כסף", "cant_pay"),
    ("לא הזמנתי כלום, תשלחו את הקישור למי שהזמין", "dispute"),
    ("תפסיקו לשלוח את הקישור", "opt_out"),
])
def test_another_intent_in_the_message_still_wins(text, intent):
    assert _d(text).intent.value == intent


def test_link_request_next_to_unread_sentence_is_not_sent_alone():
    d = _d("תשלחו את הקישור, זה נראה לי הונאה")
    assert d.auto_send is False and d.escalate is not Escalation.NONE
