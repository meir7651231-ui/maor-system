"""מנהל 821 · סגירת מבקר 611 (HHHHHHHHHHHHHH): התנצלות שגרתית על השעה / העיכוב / אי-מענה לפני שאלת תשלום היא רעש —
בלי כרטיס לבעל העסק. ההתאמה מלאה בלבד: כל תוכן נוסף בפסוקית (מחלה, אשפוז, טענה) עדיין מגיע לבעל העסק."""
import pytest

from app.conversation import Escalation, Intent, _noise_607, respond
from evals.harness import build_ctx

CLEAN = [
    "סליחה על השעה, כמה אני חייבת?", "סליחה על השעה המאוחרת, איך משלמים?", "מצטערת על האיחור, כמה אני חייבת?",
    "סליחה על העיכוב כמה אני חייבת", "מתנצל על התשובה המאוחרת, איך משלמים?", "סליחה שלא עניתי, כמה אני חייבת?",
    "סליחה שלא חזרתי אליכם קודם, איך משלמים?", "סליחה שרק עכשיו אני עונה, כמה אני חייבת?",
    "סליחה שפספסתי את ההודעה, איך משלמים?", "היי סליחה על השעה, כמה אני חייבת?",
    "שלום, סליחה על האיחור, איך משלמים?", "שלום, רציתי לדעת כמה אני חייבת", "בוקר טוב, רציתי לשאול איך משלמים",
    "sorry for the late reply, how do I pay?", "sorry for the delay how do I pay",
    "Sorry about the late response, how do I pay?",
    "sorry I missed your text, how do I pay?", "I'm so sorry I didn't reply sooner, how do I pay?",
    "Apologies for the delay, how do I pay?", "Hi, sorry for the late reply, how do I pay?",
    "hey sorry for the delay, how do I pay?", "sorry for not replying sooner, how do I pay?",
]

STILL_CARD = [
    "סליחה יש לי לוקמיה כמה אני חייבת?", "Sorry I have leukemia how do I pay?",
    "sorry for the late reply I have leukemia, how do I pay?", "שלום, יש לי לוקמיה, כמה אני חייבת?",
    "סליחה על השעה, יש לי לוקמיה, כמה אני חייבת?", "סליחה שלא עניתי, הייתי באשפוז, כמה אני חייבת?",
    "sorry I didn't reply, I was in hospital, how do I pay?", "סליחה על העיכוב אני בדיאליזה כמה אני חייבת?",
    "sorry for the delay I'm on dialysis how do I pay?", "sorry I missed your text, my husband died, how do I pay?",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", CLEAN)
def test_routine_apology_question_is_clean(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE, (d.escalate, d.tags)
    assert "unread_sentence" not in d.tags


@pytest.mark.parametrize("text", STILL_CARD)
def test_apology_with_content_still_reaches_owner(text):
    assert _d(text).escalate != Escalation.NONE


@pytest.mark.parametrize("text", [
    "סליחה על השעה", "sorry for the late reply", "שלום, רציתי לדעת", "היי סליחה על האיחור", "Hi, sorry for the delay",
])
def test_noise_positive(text):
    assert _noise_607(text)


@pytest.mark.parametrize("text", [
    "סליחה על השעה יש לי לוקמיה", "סליחה שלא עניתי הייתי באשפוז",
    "sorry for the late reply I have leukemia",
    "sorry I missed your text my husband died", "שלום, יש לי לוקמיה", "סליחה על החיוב הכפול",
    "sorry for the mess with the bank",
])
def test_noise_negative(text):
    assert not _noise_607(text)


@pytest.mark.parametrize("text", ["סליחה שלא עניתי, כמה אני חייבת?", "sorry I missed your text, how do I pay?"])
def test_end_to_end_no_card(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 0


def test_end_to_end_disclosure_after_apology_gets_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "סליחה על השעה, יש לי לוקמיה, כמה אני חייבת?")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
