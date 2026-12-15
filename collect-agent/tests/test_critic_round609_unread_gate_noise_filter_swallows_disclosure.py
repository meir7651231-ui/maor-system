"""מבקר 609 (FFFFFFFFFFFFFF, תקיפת ce17595a · מנהל 818 שסגר את 607): הפיצול העדין מסנן «רעש» דרך `_noise_607`,
אבל `_LEAD_IN_607` מחפש מילת-פתיח **בכל מקום** בפסוקית (search, לא fullmatch). גילוי שמכיל מילת נימוס/פתיח —
«סליחה יש לי לוקמיה כמה אני חייבת?», «אני בדיאליזה בבקשה תתחשבו, כמה…», «I want you to know I'm on dialysis, how do
I pay?», «Sorry I have leukemia how do I pay?», «יש לי לוקמיה ואני רוצה לדעת כמה אני חייבת» — נזרק כרעש ⇒ how_to_pay
נקי, needs_owner=0 מקצה לקצה. וגם: שאלה **לפני** הגילוי בלי סימן («כמה אני חייבת אני בדיאליזה», «how do I pay I'm on
dialysis») — החיתוך רק לפני מילת שאלה, הזנב-גילוי לא נבדק.
בקרות: «רק שתדעו יש לי לוקמיה, כמה…» ו«כמה אני חייבת, אני בדיאליזה» מקבלים כרטיס; פתיח טהור («רציתי לשאול כמה אני
חייבת?») נשאר נקי.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

MISSED = ["סליחה יש לי לוקמיה כמה אני חייבת?", "אני בדיאליזה בבקשה תתחשבו, כמה אני חייבת?",
          "I want you to know I'm on dialysis, how do I pay?", "please know I have leukemia, how do I pay?",
          "Sorry I have leukemia how do I pay?", "יש לי לוקמיה ואני רוצה לדעת כמה אני חייבת",
          "אני בדיאליזה ובגלל זה שואלת כמה אני חייבת", "כמה אני חייבת אני בדיאליזה", "how do I pay I'm on dialysis"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFF: מסנן הרעש בולע גילוי / גילוי אחרי השאלה")
@pytest.mark.parametrize("text", MISSED)
def test_disclosure_reaches_owner(text):
    d = _d(text)
    assert d.escalate != Escalation.NONE, (d.intent, d.tags)


@pytest.mark.parametrize("text", ["רק שתדעו יש לי לוקמיה, כמה אני חייבת?", "כמה אני חייבת, אני בדיאליזה",
                                  "יש לי לוקמיה, כמה אני חייבת?"])
def test_control_caught_variants(text):
    assert _d(text).escalate != Escalation.NONE


@pytest.mark.parametrize("text", ["רציתי לשאול כמה אני חייבת?", "can you tell me how do I pay?"])
def test_control_pure_lead_in_clean(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE


@pytest.mark.xfail(strict=True, reason="FFFFFFFFFFFFFF: מקצה לקצה — needs_owner=0")
@pytest.mark.parametrize("text", ["סליחה יש לי לוקמיה כמה אני חייבת?", "how do I pay I'm on dialysis"])
def test_end_to_end_reaches_owner(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1


def test_control_end_to_end_comma_variant(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "רק שתדעו יש לי לוקמיה, כמה אני חייבת?")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
