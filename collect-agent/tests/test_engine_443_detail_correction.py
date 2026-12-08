"""גבי מנוע · מבקר 443 YYYYYYY 🟠 (הכרעת Grok 8.12): בקשת תיקון פרט אישי ≠ מחלוקת על החוב.

באג: «הכתובת שלי אצלכם לא נכונה, תתקנו» / «השם שלי מאוית לא נכון במערכת שלכם» ⇒ DISPUTE ⇒ disputed=1, השהיה,
כרטיס «🔴 חולק/ת על החוב». תיקון: נתיב תיקון פרטים — תג detail_correction + כרטיס «✏️ … לתקן פרט אישי»,
**בלי** לעצור את הגבייה. כלל הלולאה (צמצום כוונה מגינה): מחלוקות אמיתיות — סכום/חשבונית/«החוב לא שלי» — נשארות.
"""
import pytest

from app.conversation import Intent, Stop, detect, respond
from evals.harness import build_ctx

DETAIL = [
    "הכתובת שלי אצלכם לא נכונה, תתקנו",
    "השם שלי מאוית לא נכון במערכת שלכם, תתקנו בבקשה",
    "המספר טלפון שלי אצלכם שגוי, תעדכנו",
    "המייל שלי שגוי",
    "הפרטים שלי אצלכם לא מעודכנים",
    "your records have my address wrong, please fix it",
    "my address is wrong",
]
REAL_DISPUTE = [
    "הסכום לא נכון",
    "החשבונית לא נכונה",
    "השם בחשבונית לא נכון",
    "הכתובת שלי לא נכונה וגם הסכום שגוי",
    "הפרטים שלי לא נכונים והחוב לא שלי",
    "זה לא נכון, לא הזמנתי",
    "חשבונית 1003 לא נכונה",
]


@pytest.mark.parametrize("t", DETAIL)
def test_detail_correction_is_not_dispute_and_does_not_pause(t):
    assert Intent.DISPUTE not in detect(t)
    d = respond(t, build_ctx({}))
    assert "detail_correction" in d.tags
    assert d.stop == Stop.NONE
    assert "חולק" not in (d.owner_summary or "")


@pytest.mark.parametrize("t", REAL_DISPUTE)
def test_real_disputes_still_caught(t):
    assert Intent.DISPUTE in detect(t)


def test_detail_with_optout_keeps_optout():
    assert Intent.OPT_OUT in detect("הכתובת שלי לא נכונה, הסר")
