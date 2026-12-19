"""מנהל 898 (סוגר מבקר 647 · RRRRRRRRRRRRRRR 🟠): שאלה «שילמתי?» עם פתיח שגרתי או המשך-ספק חזרה להיות טענת
תשלום — «היי, שילמתי?» ⇒ השהיה + «תודה שעדכנתם… עצרנו את התזכורות» ללקוח ששואל אם שילם.
השורש: `_PAID_Q_BARE` היה מעוגן ^…$ על השאלה החשופה בלבד. התיקון: פתיח* + ליבה + «?» + המשך-ספק* (`_PAID_Q_LEAD`
/ `_PAID_Q_TAIL`), מורכבים עם כל ניסוחי הליבה בעברית ובאנגלית.
הצד הבטוח נשמר: בלי סימן שאלה, עם סימן קריאה, עם סכום / מועד, או עם המשך שאינו ספק ⇒ טענת תשלום.
"""
import itertools

import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


LEADS_HE = ["", "היי, ", "היי ", "שלום, ", "רגע, ", "תגידו, ", "סליחה, ", "שאלה: ", "בוקר טוב, ", "אז "]
CORES_HE = ["שילמתי?", "כבר שילמתי?", "שילמתי כבר?", "שילמתי או לא?", "שילמתי או שלא?", "זה שולם?",
            "שילמתי את החשבונית?", "סיימתי לשלם?"]
TAILS_HE = ["", " בטוח?", " כי אני לא בטוח", " לא נראה לי", " אני לא זוכר", " אני לא חושב", "? בטוח?"]

LEADS_EN = ["", "hi, ", "hey ", "wait, ", "sorry, ", "quick question: ", "so "]
CORES_EN = ["I paid?", "I already paid?", "is it paid?", "was the invoice paid?", "already paid?", "I paid or not?"]
TAILS_EN = ["", " not sure", " are you sure?", " I don't remember", " because I don't know"]


@pytest.mark.parametrize("text", [a + b + c for a, b, c in itertools.product(LEADS_HE, CORES_HE, TAILS_HE)])
def test_hebrew_question_is_not_a_claim(text):
    d = _d(text)
    assert d.intent != Intent.PAID_CLAIM and d.pause_until is None, (text, d.intent, d.pause_until)


@pytest.mark.parametrize("text", [a + b + c for a, b, c in itertools.product(LEADS_EN, CORES_EN, TAILS_EN)])
def test_english_question_is_not_a_claim(text):
    d = _d(text)
    assert d.intent != Intent.PAID_CLAIM and d.pause_until is None, (text, d.intent, d.pause_until)


@pytest.mark.parametrize("text", [
    "שילמתי", "שילמתי!", "היי, שילמתי", "היי, שילמתי!", "אז שילמתי", "רגע, שילמתי כבר",
    "שילמתי, למה אתם שולחים לי?", "שילמתי? למה אתם שולחים לי?", "היי, שילמתי אתמול?", "רגע, שילמתי 1200?",
    "שילמתי? בטוח ששילמתי", "שילמתי? בטוח! יש לי אסמכתא",
    "hi, I paid", "I paid!", "I paid? I have the receipt", "wait, I paid yesterday?", "I paid, why are you texting me?",
])
def test_claim_stays_claim(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and d.pause_until is not None, (text, d.intent, d.pause_until)


@pytest.mark.parametrize("text", ["היי, שילמתי?", "שילמתי? לא נראה לי", "hi, I paid? not sure"])
def test_end_to_end_no_reminders_stopped_reply(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    row = svc.db.one("SELECT body FROM drafts LIMIT 1")
    assert row is None or "עצרנו את התזכורות" not in (row["body"] or "")
    assert svc.db.one("SELECT paused_reason FROM customers WHERE paused_reason IS NOT NULL LIMIT 1") is None
