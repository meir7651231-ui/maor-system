"""מבקר 606 (CCCCCCCCCCCCCC, תקיפת de8f7996/הכרעת Grok): `_SOFT_NO_CONTACT` עדיין רשימה.
ניסוחים טבעיים של «עדיף שלא תפנו אליי» שמחוץ לרשימה — «לא בא לי שתפנו אליי», «אני לא מעוניינת יותר בהודעות»,
«I'd rather you didn't contact me», «I prefer not to receive these messages», «Rather not hear from you guys»,
«I'm not interested in hearing from you», «I'd appreciate it if you stopped messaging me» — נשארים unknown + כרטיס
**בלי השהיה** (Stop.NONE, paused_reason ריק מקצה לקצה): התזכורות ממשיכות לצאת אחרי שהלקוחה ביקשה שלא יפנו אליה —
בדיוק הבאג שהתיקון נועד לסגור (חוק התקשורת 30א).
בקרות: ניסוחי התיקון עצמו כן משהים; ציווי מפורש נשאר הסרה לצמיתות; «I'd rather pay by card» לא נוגע.
"""
import pytest

from app.conversation import Escalation, Stop, respond
from evals.harness import build_ctx

MISSED = ["לא בא לי שתפנו אליי", "אני לא מעוניינת יותר בהודעות", "I'd rather you didn't contact me",
          "I prefer not to receive these messages", "Rather not hear from you guys",
          "I'm not interested in hearing from you", "I'd appreciate it if you stopped messaging me"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCC: ניסוח מסויג מחוץ לרשימה — כרטיס בלי השהיה")
@pytest.mark.parametrize("text", MISSED)
def test_soft_no_contact_variants_pause(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and "soft_no_contact" in d.tags, (d.intent, d.stop, d.tags)


@pytest.mark.parametrize("text", ["אני מעדיפה שלא תפנו אליי", "I'd rather not be contacted by you at all"])
def test_control_fix_list_pauses(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and "soft_no_contact" in d.tags


@pytest.mark.parametrize("text", ["אל תפנו אליי", "please don't bother me anymore"])
def test_control_explicit_still_permanent(text):
    assert _d(text).stop == Stop.PERMANENT


def test_control_unrelated_preference_untouched():
    d = _d("I'd rather pay by card")
    assert d.stop != Stop.PAUSE or "soft_no_contact" not in d.tags


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCC: מקצה לקצה — כרטיס נפתח אבל paused_reason ריק")
@pytest.mark.parametrize("text", ["לא בא לי שתפנו אליי", "I'd rather you didn't contact me"])
def test_end_to_end_card_but_not_paused(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1
    row = svc.db.one("SELECT opted_out, paused_reason FROM customers WHERE phone='050-1234567'")
    assert not row["opted_out"] and row["paused_reason"], dict(row)


def test_control_escalation_exists():
    assert _d("לא בא לי שתפנו אליי").escalate != Escalation.NONE
