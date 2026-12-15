"""מבקר 608 (EEEEEEEEEEEEEE, תקיפת 3ae87587 · מנהל 817 שסגר את 606): ההרכבה המבנית `_SOFT_NO_CONTACT_606_HE`
דורשת פועל-פנייה **בעתיד** (תפנו/תכתבו/תשלחו) אחרי «ש», ו-`_SOFT_NO_CONTACT_606` דורש מילת-רצון (rather/prefer/like...)
לפני שלילה. ניסוחים טבעיים בהווה או בתלונה — «זה לא נוח לי שאתם פונים אליי», «מפריע לי שאתם פונים אליי», «אני לא
אוהבת שאתם שולחים לי הודעות», «I don't like getting these messages», «Could you not text me anymore?», «I'm not
comfortable being contacted» — נשארים unknown + כרטיס **בלי השהיה**: מקצה לקצה paused_reason ריק, התזכורות ממשיכות.
בקרות: ניסוחי 606 שנסגרו משהים; «לא רוצה שתתקשרו לבעלי» (צד שלישי) לא נוגע; ציווי מפורש נשאר הסרה.
"""
import pytest

from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx

MISSED = ["זה לא נוח לי שאתם פונים אליי", "לא נעים לי שאתם כותבים לי כל הזמן", "אני לא אוהבת שאתם שולחים לי הודעות",
          "מפריע לי שאתם פונים אליי", "היה עדיף אם לא הייתם פונים אליי", "I don't like getting these messages",
          "I'd be happier without these messages", "I'm not comfortable being contacted",
          "Could you not text me anymore?", "I don't appreciate these messages"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEE: הווה/תלונה מחוץ להרכבה — כרטיס בלי השהיה")
@pytest.mark.parametrize("text", MISSED)
def test_present_tense_soft_no_contact_pauses(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and "soft_no_contact" in d.tags, (d.intent, d.stop, d.tags)


@pytest.mark.parametrize("text", ["לא בא לי שתפנו אליי", "I'd rather you didn't contact me",
                                  "I'd prefer if you stopped texting me"])
def test_control_606_closed_variants_pause(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and "soft_no_contact" in d.tags


def test_control_third_party_untouched():
    assert "soft_no_contact" not in _d("לא רוצה שתתקשרו לבעלי").tags


def test_control_explicit_still_permanent():
    assert _d("אל תפנו אליי").stop == Stop.PERMANENT


@pytest.mark.parametrize("text", MISSED[:2])
def test_control_card_exists(text):
    assert _d(text).escalate != Escalation.NONE


@pytest.mark.xfail(strict=True, reason="EEEEEEEEEEEEEE: מקצה לקצה — paused_reason ריק")
@pytest.mark.parametrize("text", ["מפריע לי שאתם פונים אליי", "I don't like getting these messages"])
def test_end_to_end_not_paused(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert not row["opted_out"] and row["paused_reason"], dict(row)
