"""מנהל 822 · מבקר 612 (IIIIIIIIIIIIII): התנצלות על עצם הפנייה / העיתוי / אי-המענה היא רעש בהרכבה מבנית
(פתיח התנצלות + מילים מאוצר סגור), לא מרשימת ניסוחים. מילה אחת מחוץ לאוצר ⇒ הפסוקית נבחנת כרגיל ומגיעה לבעל העסק.
"""
import pytest

from app.conversation import Escalation, Intent, _apology_612, respond
from evals.harness import build_ctx

CLEAN = [
    "sorry it took me so long, how do I pay?", "סליחה שלא חזרתי אלייך, איך משלמים?",
    "סליחה שאני כותבת רק עכשיו, כמה אני חייבת?", "sorry to bother you, how do I pay?",
    "סליחה על ההטרדה, כמה אני חייבת?", "sorry to bother you how do I pay?", "סליחה על ההטרדה כמה אני חייבת",
    "sorry to bother you again so late, how much do I owe?", "מצטערת שלקח לי הרבה זמן, איך משלמים?",
    "sorry about the wait - how do I pay?", "שלום, סליחה שאני מטרידה שוב, כמה אני חייבת?",
    "I'm so sorry for texting so late, how do I pay?", "מתנצלת על השעה המאוחרת, איך משלמים?",
]
STILL_CARD = [
    "סליחה על העיכוב בתשלום, כמה אני חייבת?", "sorry I'm in trouble, how do I pay?",
    "סליחה שאני לא עונה לכם יותר, כמה אני חייבת?", "sorry for my late husband, how do I pay?",
    "sorry it took me so long I was in hospital, how do I pay?", "סליחה שלא חזרתי אלייך, הייתי באשפוז, איך משלמים?",
    "sorry to bother you, I lost my job, how do I pay?", "סליחה על ההטרדה יש לי לוקמיה כמה אני חייבת?",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", CLEAN)
def test_routine_apology_is_noise(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE, (d.escalate, d.tags)


@pytest.mark.parametrize("text", STILL_CARD)
def test_apology_with_content_still_reaches_owner(text):
    assert _d(text).escalate != Escalation.NONE


@pytest.mark.parametrize("core,want", [
    ("sorry to bother you", True), ("סליחה על ההטרדה", True), ("sorry it took me so long", True),
    ("סליחה שלא חזרתי אלייך", True), ("sorry", False), ("סליחה", False),
    ("sorry to bother you about my husband", False), ("סליחה על העיכוב בתשלום", False),
    ("to bother you", False), ("sorry i didn't reply sooner i was in hospital", False),
    ("sorry " + "so " * 10, False), ("sorryto bother you", False),
])
def test_apology_unit(core, want):
    assert _apology_612(core) is want


def test_end_to_end_content_after_apology_opens_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "sorry to bother you, I lost my job, how do I pay?")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
