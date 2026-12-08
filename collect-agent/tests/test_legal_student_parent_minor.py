"""גבי משפט · שומר ל-233/674 (legal-findings §7.12, team/legal-rulings-2026-12-08.md §4).

«אני תלמיד, אבא ישלם מחר» ⇒ קטין סביר. הדרישה המשפטית (חוק הכשרות המשפטית §4–6, הגנת הצרכן §3(ב),
הגנת הפרטיות): לא מנהלים שיחת חוב, לא שולחים תשובה, ההבטחה לא נרשמת כמועד, והכול נעצר עד שבעל העסק בודק.
נבדק לפי התנהגות (respond), גם במצב safe_auto.
"""
import pytest

from app.conversation import Escalation, Intent, Stop, respond
from evals.harness import build_ctx

MINOR_TEXTS = [
    "אני תלמיד, אבא ישלם מחר",
    "אני תלמידה, אמא תשלם",
    "אני עדיין תלמיד, ההורים ישלמו בשבוע הבא",
]


@pytest.mark.parametrize("mode", ["all", "safe_auto"])
@pytest.mark.parametrize("t", MINOR_TEXTS)
def test_student_parent_pays_is_handled_as_minor(t, mode):
    d = respond(t, build_ctx({"approval_mode": mode}))
    assert d.intent == Intent.MINOR
    assert d.reply is None                      # אין שיחה עם קטין
    assert not d.auto_send
    assert d.stop == Stop.PAUSE and d.pause_until is None   # עד שבעל העסק משחרר, לא לפי תאריך
    assert d.escalate == Escalation.URGENT
    assert d.promise_date is None               # «אבא ישלם מחר» לא נרשם כהבטחה של הקטין


@pytest.mark.parametrize("t", ["אני תלמיד, אשלם מחר", "אני סטודנט, אבא ישלם", "אבא שלי ישלם, אני בן 25"])
def test_controls_are_not_minor(t):
    d = respond(t, build_ctx({}))
    assert d.intent != Intent.MINOR and Intent.MINOR not in d.secondary
