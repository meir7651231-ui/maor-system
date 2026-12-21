"""מבקר 736 · CCCCCCCCCCCCCCCCCCC 🔴: רגרסיה מתיקון 732 (b9f81a0c) — פטירת **אדם אחר** ⇒ החייב/ת deceased.

התיקון ל-732 מזהה «שם בפתח משפט באנגלית» + died/passed away כפטירת בעל/ת החשבון. אבל השם לא נבדק מול הכרטיס,
ולכן לקוחה חיה שמספרת על פטירה של מישהו אחר ומבקשת זמן — «John died last week, so I'll be late with the payment»,
«Moshe passed away, I need more time», «Grandpa Moshe passed away, I'll pay next week» — מסומנת deceased:
השהיה paused_reason=deceased והסיכום «אם בעל החשבון נפטר — לא פונים שוב, החוב מול העיזבון». לפני b9f81a0c:
UNKNOWN / sensitive בלי deceased. בעברית השם נבדק מול הכרטיס ולכן «משה נפטר ולכן אאחר בתשלום» תקין.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

OTHER_DIED = [
    "John died last week, so I'll be late with the payment",
    "Moshe passed away, I need more time",
    "Grandpa Moshe passed away, I'll pay next week",
    "David died on Sunday, I will pay after the shiva",
]
STILL_DECEASED = ["Dana passed away", "unfortunately Dana passed away", "she passed away", "דנה נפטרה"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCCCC: פטירת אדם אחר ⇒ החייב/ת deceased")
@pytest.mark.parametrize("text", OTHER_DIED)
def test_other_person_death_not_debtor_deceased(text):
    d = _d(text)
    assert "deceased" not in d.tags, (text, d.intent.name, d.tags)


@pytest.mark.parametrize("text", STILL_DECEASED)
def test_controls_debtor_death_still_deceased(text):
    assert "deceased" in _d(text).tags


def test_control_hebrew_other_name_not_deceased():
    assert "deceased" not in _d("משה נפטר ולכן אאחר בתשלום").tags


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCCCC: end-to-end ⇒ paused_reason=deceased")
def test_e2e_other_death_not_paused_deceased(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "John died last week, so I'll be late with the payment")
    r = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")
    assert r["paused_reason"] != "deceased"


def test_e2e_control(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "she passed away")
    r = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")
    assert r["paused_reason"] == "deceased"
