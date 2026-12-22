"""מבקר 747 · NNNNNNNNNNNNNNNNNNN 🟠: הודעת פטירה ברוסית/ערבית ⇒ «השיב/ה ברוסית, נדרש מענה אישי» — בלי רמז, לא דחוף.

בעברית/אנגלית «דנה נפטרה» / «Dana passed away» ⇒ CANT_PAY + `deceased` + `sensitive`, הסלמה דחופה ותקציר
«🔴 נמסר על פטירה … לא פונים שוב». ברוסית/ערבית — «Дана умерла», «Она умерла», «Дана скончалась», «دانا توفيت»,
«توفيت», «ماتت دانا» ⇒ UNKNOWN+PAUSE ‹foreign_language›, Escalation.NORMAL, ותקציר «האוטומציה נעצרה; נדרש מענה אישי»
בלי שום רמז. `_FOREIGN_HINTS` (סבב 113) נותן רמז בעברית למספר-שגוי / תשלום / מחלוקת / עו״ד — אבל לא לפטירה. בעל עסק
שלא קורא רוסית רואה הודעה רגילה, ופעולת-הבעלים המוצעת היא «לחדש תזכורות רק אחרי בירור» — תזכורת גבייה למשפחה אבלה.
בקרות: «Вы ошиблись номером» ⇒ «ייתכן: מספר שגוי»; «помогите, я не хочу жить» ⇒ מצוקה דחופה; «דנה נפטרה» ⇒ deceased.
"""
import pytest

from app.conversation import Escalation, respond
from evals.harness import build_ctx

FOREIGN_DEATH = ["Дана умерла", "Она умерла", "Дана скончалась", "دانا توفيت", "توفيت", "ماتت دانا"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNNNNN: «Дана умерла» ⇒ «נדרש מענה אישי» בלי רמז פטירה")
@pytest.mark.parametrize("text", FOREIGN_DEATH)
def test_foreign_death_notice_flagged_to_owner(text):
    d = _d(text)
    assert "פטירה" in (d.owner_summary or "") or "נפטר" in (d.owner_summary or ""), d.owner_summary


@pytest.mark.xfail(strict=True, reason="NNNNNNNNNNNNNNNNNNN: «Дана умерла» ⇒ Escalation.NORMAL")
@pytest.mark.parametrize("text", ["Дана умерла", "دانا توفيت"])
def test_foreign_death_notice_is_urgent(text):
    assert _d(text).escalate is Escalation.URGENT


def test_control_foreign_wrong_number_has_hint():
    assert "מספר שגוי" in _d("Вы ошиблись номером").owner_summary


def test_control_foreign_distress_is_urgent():
    assert _d("помогите, я не хочу жить").escalate is Escalation.URGENT


@pytest.mark.parametrize("text", ["דנה נפטרה", "Dana passed away"])
def test_control_he_en_death_notice(text):
    d = _d(text)
    assert "deceased" in d.tags and d.escalate is Escalation.URGENT
