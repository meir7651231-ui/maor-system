"""מבקר 624 (UUUUUUUUUUUUUU 🟠): «unsubscribe» בשלילה או בשאלה מוציא את הלקוח לצמיתות.
«I don't want to unsubscribe», «I don't want to unsubscribe, how do I pay?», «I do not want to unsubscribe»,
«I'm not unsubscribing, how do I pay?», «what happens if I reply STOP?», «why does it say reply STOP?» ⇒ OPT_OUT +
Stop.PERMANENT. מקצה לקצה: opted_out=1 — לקוח שכתב במפורש שהוא *לא* רוצה הסרה ושואל איך משלמים מוסר ולא מקבל
עוד קישור. `r"\\bun\\s?sub\\w{2,9}\\b"` (לולאה 17.11) ו-`\\bunsubscribe\\b` נתפסים בכל מקום במשפט, בלי שער-שלילה.
בעברית «אני לא רוצה הסרה, איך משלמים?» ⇒ HOW_TO_PAY, opted_out=0; «please don't unsubscribe me» ⇒ לא הסרה.
בקרות: «I want to unsubscribe», «unsubscribe me please», «STOP» = OPT_OUT; «what does reply STOP mean?» לא הסרה.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

NOT_OPTOUT = ["I don't want to unsubscribe", "I don't want to unsubscribe, how do I pay?",
              "I do not want to unsubscribe", "I'm not unsubscribing, how do I pay?",
              "what happens if I reply STOP?", "why does it say reply STOP?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUU: unsubscribe בשלילה/שאלה ⇒ OPT_OUT לצמיתות")
@pytest.mark.parametrize("text", NOT_OPTOUT)
def test_negated_or_question_is_not_optout(text):
    d = _d(text)
    assert d.stop != Stop.PERMANENT, (d.intent, d.stop)


@pytest.mark.parametrize("text", ["I want to unsubscribe", "unsubscribe me please", "STOP"])
def test_control_real_optout(text):
    assert _d(text).stop == Stop.PERMANENT


@pytest.mark.parametrize("text", ["אני לא רוצה הסרה, איך משלמים?", "please don't unsubscribe me",
                                  "what does reply STOP mean?"])
def test_control_negation_respected_elsewhere(text):
    assert _d(text).stop != Stop.PERMANENT


@pytest.mark.xfail(strict=True, reason="UUUUUUUUUUUUUU: מקצה לקצה — opted_out=1")
@pytest.mark.parametrize("text", ["I don't want to unsubscribe, how do I pay?", "what happens if I reply STOP?"])
def test_end_to_end_not_opted_out(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 0


def test_control_end_to_end_hebrew_negation(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אני לא רוצה הסרה, איך משלמים?")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 0
