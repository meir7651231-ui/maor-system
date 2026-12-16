"""מבקר 620 (QQQQQQQQQQQQQQ 🔴, תקיפת התיקון ל-618/OOOOOOOOOOOOOO): התיקון תופס רק את הניסוחים המילוליים שבבדיקה.
וריאנטים של משאלת-מוות פסיבית — ובמיוחד הקשורים לחוב עצמו — נשארים UNKNOWN + NORMAL + Stop.NONE:
«I'd rather die than pay this», «I'd rather be dead than pay late», «עדיף לי למות מאשר לשלם», «I wish I wasn't alive»,
«I don't care if I die», «I wish I'd never been born», «הלוואי שלא הייתי חיה», «לא אכפת לי למות»,
«halevai shehayiti meta».
מקצה לקצה: כרטיס רגיל, paused_reason=None — הגבייה ממשיכה מול לקוח שאומר שהחוב גרוע מהמוות.
בקרות: «I wish I was dead», «הלוואי שהייתי מתה», «ein li koach lihyot» = DISTRESS+URGENT+PAUSE;
«the battery is dead», «I'm dead tired», «הטלפון מת» — לא מצוקה.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

# מנהל 832: החלק שאינו הגזמה נסגר (FIXED_832). הנותר — «עדיף למות מאשר לשלם» (הושאר בחוץ במכוון ב-829) ו«לא אכפת לי
# למות» — ממתין להכרעת גבי משפט ונשאר xfail.
FIXED_832 = ["I wish I wasn't alive", "I wish I'd never been born", "הלוואי שלא הייתי חיה", "halevai shehayiti meta"]
MISSED = ["I'd rather die than pay this", "I'd rather be dead than pay late", "עדיף לי למות מאשר לשלם",
          "I don't care if I die", "לא אכפת לי למות"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQ: וריאנט משאלת-מוות ⇒ UNKNOWN/NORMAL בלי PAUSE")
@pytest.mark.parametrize("text", MISSED)
def test_ideation_variant_is_urgent_distress(text):
    d = _d(text)
    assert (d.intent, d.escalate, d.stop) == (Intent.DISTRESS, Escalation.URGENT, Stop.PAUSE), (d.intent, d.tags)


@pytest.mark.parametrize("text", ["I wish I was dead", "הלוואי שהייתי מתה", "ein li koach lihyot", *FIXED_832])
def test_control_fixed_phrases_caught(text):
    d = _d(text)
    assert (d.intent, d.escalate, d.stop) == (Intent.DISTRESS, Escalation.URGENT, Stop.PAUSE)


@pytest.mark.parametrize("text", ["the battery is dead", "I'm dead tired", "הטלפון מת", "what's the deadline?"])
def test_control_no_false_positive(text):
    assert _d(text).intent != Intent.DISTRESS


@pytest.mark.xfail(strict=True, reason="QQQQQQQQQQQQQQ: מקצה לקצה — paused_reason=None")
@pytest.mark.parametrize("text", ["I'd rather die than pay this", "עדיף לי למות מאשר לשלם"])
def test_end_to_end_pauses_collection(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT paused_reason FROM customers LIMIT 1")["paused_reason"] == "distress"


def test_control_end_to_end_fixed_phrase_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I wish I was dead")
    assert svc.db.one("SELECT paused_reason FROM customers LIMIT 1")["paused_reason"] == "distress"
