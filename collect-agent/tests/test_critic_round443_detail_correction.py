"""מבקר סבב 443 · בקשת תיקון פרטים ספציפית («הכתובת שלי אצלכם לא נכונה», «הטלפון שלי שגוי, תעדכנו»).
YYYYYYY — «הכתובת שלי אצלכם לא נכונה, תתקנו» / «השם שלי מאוית לא נכון במערכת שלכם» ⇒ DISPUTE: הלקוח מסומן
«במחלוקת», הכרטיס אומר «🔴 חולק/ת על החוב» — אבל הלקוח לא חולק על החוב, רק מבקש לתקן פרט אישי.
בעלים: גבי מנוע · `app/conversation.py` → `detect` (`RX[Intent.DISPUTE]`).
ZZZZZZZ — בקשת תיקון של פרט מסוים (כתובת / טלפון / שם / מייל, עברית ואנגלית) לא נרשמת כבקשת תיקון לפי חוק הגנת
הפרטיות (סעיף 14) ⇒ אין מועד 30 יום ואין התראה; רק «תעדכנו את הפרטים שלי» הכללי נרשם.
בעלים: גבייה סוכן · `app/dsr.py` → `_CORRECT` / `detect`.
בקרות: «תעדכנו את הפרטים שלי» ⇒ correction; «הסכום לא נכון» ⇒ מחלוקת (לא תיקון פרטים).
"""
import pytest

from app import dsr
from app.conversation import Intent, detect

ADDR = "הכתובת שלי אצלכם לא נכונה, תתקנו"
NAME = "השם שלי מאוית לא נכון במערכת שלכם, תתקנו בבקשה"


@pytest.mark.xfail(strict=True, reason="YYYYYYY: תיקון פרט אישי מזוהה כמחלוקת על החוב")
@pytest.mark.parametrize("text", [ADDR, NAME])
def test_detail_correction_not_dispute(text):
    assert Intent.DISPUTE not in detect(text)


@pytest.mark.xfail(strict=True, reason="YYYYYYY: הלקוח מסומן במחלוקת על בקשת תיקון כתובת")
def test_detail_correction_customer_not_disputed(svc):
    svc.sync()
    svc.plan()
    svc.inbound("sms", "972501234567", ADDR)
    assert svc.db.one("SELECT disputed FROM customers WHERE id=1")["disputed"] == 0


@pytest.mark.xfail(strict=True, reason="ZZZZZZZ: תיקון פרט מסוים לא נרשם כבקשת תיקון (סעיף 14)")
@pytest.mark.parametrize("text", [ADDR, NAME, "המספר טלפון שלי אצלכם שגוי, תעדכנו", "תתקנו את המייל שלי במערכת",
                                  "your records have my address wrong, please fix it",
                                  "please update my email address in your system"])
def test_detail_correction_registered_as_dsr(text):
    assert "correction" in dsr.detect(text)


def test_control_generic_correction_registered():
    assert dsr.detect("תעדכנו את הפרטים שלי") == ["correction"]


def test_control_amount_dispute_stays_dispute():
    assert Intent.DISPUTE in detect("הסכום לא נכון")
    assert "correction" not in dsr.detect("הסכום לא נכון")
