"""מבקר 732 · YYYYYYYYYYYYYYYYYY 🔴: פטירה של החייב/ת **בשמו/ה** ⇒ לא deceased.

«she passed away», «היא נפטרה», «Sadly Dana has died» ⇒ deceased (ההשהיה deceased, «לא פונים שוב, החוב מול
העיזבון»). אבל כשהשם עומד במקום הכינוי (אותה שארית כמו 727 בהחלפת-מספר):
- «Dana has died», «Dana died last week» ⇒ UNKNOWN — אין השהיה, התזכורות ממשיכות לטלפון של מתה;
- «דנה נפטרה», «דנה כהן נפטרה», «Dana Cohen passed away», «דנה ז"ל», «דנה הלכה לעולמה» ⇒ sensitive בלי deceased —
  הסיכום מציע לבעל העסק «לבדוק שוב סביב 8.12», כלומר לפנות שוב למשפחה האבלה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

NAMED = [
    "Dana has died",
    "Dana died last week",
    "Dana Cohen passed away",
    "דנה נפטרה",
    "דנה כהן נפטרה",
    'דנה ז"ל',
    "דנה הלכה לעולמה",
]
CONTROLS = ["she passed away", "היא נפטרה", "Sadly Dana has died", "He passed away last month"]
NOT_DEATH = ["Dana died laughing at the invoice", "דנה נפטרה מהחוב הזה מזמן"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYYYY: פטירה בשם החייב/ת ⇒ בלי deceased")
@pytest.mark.parametrize("text", NAMED)
def test_named_debtor_death_is_deceased(text):
    d = _d(text)
    assert "deceased" in d.tags, (text, d.intent.name, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_controls_deceased(text):
    assert "deceased" in _d(text).tags


@pytest.mark.parametrize("text", NOT_DEATH)
def test_controls_not_death(text):
    assert "deceased" not in _d(text).tags


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYYYYYY: end-to-end — «Dana has died» לא משהה")
def test_e2e_named_death_pauses(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Dana has died")
    r = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")
    assert r["paused_reason"] == "deceased"


def test_e2e_control_pronoun(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "she passed away")
    r = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")
    assert r["paused_reason"] == "deceased"
