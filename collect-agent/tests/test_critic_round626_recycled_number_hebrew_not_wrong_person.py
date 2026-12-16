"""מבקר 626 (WWWWWWWWWWWWWW 🟠, פרטיות): מספר ממוחזר בעברית — בלי השם ובלי «לא המספר של…» — לא מזוהה.
«קיבלתי את המספר הזה לפני חודש», «קיבלתי את המספר לפני חודש», «המספר הזה שלי כבר שנתיים», «המספר שלי כבר שנה»,
«יש לי את המספר הזה רק חצי שנה», «I've had this number for 2 years», «this number is new to me» ⇒ UNKNOWN, Stop.NONE.
מקצה לקצה: opted_out=0, paused_reason=None — תזכורות על החוב של דנה ממשיכות לאדם זר שמחזיק עכשיו במספר.
מנהל 259 כיסה «המספר הזה שלי רק מהחודש» / «…שייך לי כבר שנתיים, אין פה דנה»; מנהל 260 — רק עם «זה לא המספר של דנה».
בקרות: «I got this number recently», «המספר הזה חדש אצלי», «המספר הזה שלי רק מהחודש» = WRONG_PERSON + PERMANENT.
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

RECYCLED = ["קיבלתי את המספר הזה לפני חודש", "קיבלתי את המספר לפני חודש", "המספר הזה שלי כבר שנתיים",
            "המספר שלי כבר שנה", "יש לי את המספר הזה רק חצי שנה", "I've had this number for 2 years",
            "this number is new to me"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWW: מספר ממוחזר ⇒ UNKNOWN בלי עצירה")
@pytest.mark.parametrize("text", RECYCLED)
def test_recycled_number_is_wrong_person(text):
    d = _d(text)
    assert d.intent == Intent.WRONG_PERSON and d.stop == Stop.PERMANENT, (d.intent, d.stop)


@pytest.mark.parametrize("text", ["I got this number recently", "המספר הזה חדש אצלי", "המספר הזה שלי רק מהחודש"])
def test_control_recycled_phrasings_caught(text):
    d = _d(text)
    assert d.intent == Intent.WRONG_PERSON and d.stop == Stop.PERMANENT


@pytest.mark.xfail(strict=True, reason="WWWWWWWWWWWWWW: מקצה לקצה — opted_out=0, התזכורות ממשיכות לזר")
def test_end_to_end_recycled_number_stops(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "קיבלתי את המספר הזה לפני חודש")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 1


def test_control_end_to_end_english_stops(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I got this number recently")
    assert svc.db.one("SELECT opted_out FROM customers LIMIT 1")["opted_out"] == 1
