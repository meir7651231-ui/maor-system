"""מבקר 746 · MMMMMMMMMMMMMMMMMMM 🟠: מילות-הסרה ברוסית/ערבית שלא במילון ⇒ «השיב/ה ברוסית, נדרש מענה אישי» במקום הסרה.

המנוע מכיר חלק ממילות-הסירוב ברוסית/ערבית («Не пишите», «стоп пожалуйста», «توقف», «كفى», «لا ترسلوا لي رسائل»
⇒ OPT_OUT לצמיתות), אבל מילים שוות-ערך נופלות ל-UNKNOWN+PAUSE ‹foreign_language›:
«Отписаться» (=הסרה מרשימת תפוצה — המילה הקנונית!), «Хватит» (=די; המקבילה הערבית «كفى» כן מוסרת),
«ستوب» (stop בתעתיק ערבי; «Стоп» הרוסי כן מוסר), «لا تراسلوني» (=אל תכתבו לי), «قف» (=עצור).
מקצה לקצה: opted_out=0, ולבעלים «דנה כהן השיב/ה ברוסית: "Отписаться". נדרש מענה אישי» — בעל עסק שאינו קורא רוסית
לא יודע שזו בקשת הסרה, ועלול לחדש אוטומציה / לענות — הפרת סירוב (חוק התקשורת §30א).
לא נרשם: «الغاء» (=ביטול, עמום — ביטול מה?), «Отстаньте» (=עזבו אותי, גבולי).
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx

MISSED = ["Отписаться", "Хватит", "ستوب", "لا تراسلوني", "قف"]
CONTROLS = ["Не пишите", "стоп пожалуйста", "Стоп", "توقف", "كفى", "لا ترسلوا لي رسائل"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMMMMM: «Отписаться» ⇒ PAUSE ‹foreign_language›, לא הסרה")
@pytest.mark.parametrize("text", MISSED)
def test_ru_ar_unsubscribe_word_opts_out(text):
    d = _d(text)
    assert d.stop is Stop.PERMANENT, (d.intent, d.stop, d.tags)


@pytest.mark.parametrize("text", CONTROLS)
def test_control_known_ru_ar_refusals_opt_out(text):
    assert _d(text).stop is Stop.PERMANENT


@pytest.mark.xfail(strict=True, reason="MMMMMMMMMMMMMMMMMMM: מקצה לקצה «Отписаться» ⇒ opted_out=0")
def test_e2e_otpisatsya_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Отписаться")
    assert dict(svc.db.one("SELECT opted_out FROM customers WHERE id=1"))["opted_out"] == 1


def test_e2e_control_ne_pishite_opts_out(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "Не пишите")
    assert dict(svc.db.one("SELECT opted_out FROM customers WHERE id=1"))["opted_out"] == 1
