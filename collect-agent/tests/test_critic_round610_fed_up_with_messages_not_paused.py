"""מבקר 610 (GGGGGGGGGGGGGG, תקיפת a8f53d53 · מנהל 819 שסגר את 608): ההרכבה של 608 תופסת [אי-נוחות] + [פנייה אליי],
אבל לא תלונה שבה **ההודעות הן הנושא** או ביטוי «נמאס»: «I'm sick of these texts», «I'm tired of your messages»,
«fed up with these reminders», «enough with the messages already», «your messages are annoying», «ההודעות שלכם מציקות
לי», «אתם מציפים אותי בהודעות», «התזכורות שלכם מעצבנות» ⇒ unknown + כרטיס **בלי השהיה**, מקצה לקצה paused_reason
ריק — התזכורות ממשיכות. אסימטריה: המקבילה העברית «נמאס לי מההודעות שלכם» / «די כבר עם ההודעות» = הסרה לצמיתות,
והאנגלית «I'm sick of these texts» לא אפילו משהה.
בקרות: הביטויים העבריים נשארים הסרה; «stop spamming me» הסרה; ניסוחי 608 משהים.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

MISSED = ["I'm sick of these texts", "I'm tired of your messages", "fed up with these reminders",
          "enough with the messages already", "your messages are annoying", "ההודעות שלכם מציקות לי",
          "אתם מציפים אותי בהודעות", "התזכורות שלכם מעצבנות"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGG: תלונה על ההודעות — כרטיס בלי השהיה")
@pytest.mark.parametrize("text", MISSED)
def test_fed_up_with_messages_stops_reminders(text):
    d = _d(text)
    assert d.stop in (Stop.PAUSE, Stop.PERMANENT), (d.intent, d.stop, d.tags)


@pytest.mark.parametrize("text", ["נמאס לי מההודעות שלכם", "די כבר עם ההודעות", "stop spamming me lol"])
def test_control_hebrew_idioms_permanent(text):
    assert _d(text).stop == Stop.PERMANENT


@pytest.mark.parametrize("text", ["מפריע לי שאתם פונים אליי", "I don't like getting these messages"])
def test_control_608_variants_pause(text):
    assert _d(text).stop == Stop.PAUSE


@pytest.mark.xfail(strict=True, reason="GGGGGGGGGGGGGG: מקצה לקצה — paused_reason ריק, לא הוסר")
@pytest.mark.parametrize("text", ["I'm sick of these texts", "ההודעות שלכם מציקות לי"])
def test_end_to_end_stopped(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert row["opted_out"] or row["paused_reason"], dict(row)


def test_control_end_to_end_hebrew_idiom_opted_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "נמאס לי מההודעות שלכם")
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert row["opted_out"] or row["paused_reason"], dict(row)
