"""מבקר 753 · TTTTTTTTTTTTTTTTTTT 🔴: רגרסיה מ-74f7fab4 (סגירת 746) — «хватит» / «قف» בתוך משפט על כסף ⇒ הסרה לצמיתות.

התיקון הוסיף «Хватит» (=די) ו«قف» (=עצור) כמילות-הסרה. אבל «хватит» הוא גם «יספיק», ו«قف» פותח גם «רגע, חכו»:
- «денег не хватит до зарплаты» (=הכסף לא יספיק עד המשכורת) ⇒ OPT_OUT לצמיתות;
- «Хватит денег нет» (=אין מספיק כסף) ⇒ OPT_OUT לצמיתות;
- «قف لحظة سأدفع» (=רגע, אני אשלם) / «قف، سأدفع غدا» (=רגע, אשלם מחר) ⇒ OPT_OUT לצמיתות.
מקצה לקצה: opted_out=1 — חייב/ת שאמר/ה שאין כסף או שישלם/תשלם מוסר/ת מהגבייה בלי שבעל העסק יידע, ותג
«ביקש/ה להפסיק לקבל הודעות» מטעה. אותה משפחה בדיוק: «Мне не хватает денег, заплачу позже» ⇒ PAUSE (תקין).
בקרות (746 נשאר סגור): «Хватит», «Хватит писать», «قف», «Отписаться», «ستوب» ⇒ הסרה לצמיתות.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

FALSE_OPT_OUT = ["денег не хватит до зарплаты", "Хватит денег нет", "قف لحظة سأدفع", "قف، سأدفع غدا"]
CONTROLS = ["Хватит", "Хватит писать", "قف", "Отписаться", "ستوب"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTTTTT: «денег не хватит до зарплаты» ⇒ OPT_OUT לצמיתות")
@pytest.mark.parametrize("text", FALSE_OPT_OUT)
def test_money_sentence_not_opt_out(text):
    d = _d(text)
    assert d.stop is not Stop.PERMANENT, (d.intent, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_746_refusals_still_opt_out(text):
    assert _d(text).stop is Stop.PERMANENT


@pytest.mark.xfail(strict=True, reason="TTTTTTTTTTTTTTTTTTT: מקצה לקצה «денег не хватит до зарплаты» ⇒ opted_out=1")
def test_e2e_not_enough_money_not_opted_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "денег не хватит до зарплаты")
    assert dict(svc.db.one("SELECT opted_out FROM customers WHERE id=1"))["opted_out"] == 0


def test_e2e_control_hvatit_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Хватит писать")
    assert dict(svc.db.one("SELECT opted_out FROM customers WHERE id=1"))["opted_out"] == 1
