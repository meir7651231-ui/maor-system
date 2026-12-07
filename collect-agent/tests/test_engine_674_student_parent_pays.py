"""גבי מנוע · BACKLOG מנהל 674 (Grok 7.12 — «בספק, המגן מנצח»).

באג: «אני תלמיד, אבא ישלם מחר» זוהה כהבטחה בלבד (promise) — המנוע שלח תשובה אוטומטית
לקטין סביר. «תלמיד» + הורה שמשלם באותה הודעה ⇒ קטין (השהיה הפיכה + כרטיס לבעל העסק).
בקרות: «תלמיד» לבד, סטודנט, תלמיד באוניברסיטה/ישיבה, «אשלם» בגוף ראשון ⇒ לא קטין.
"""
import pytest

from app.conversation import Intent, detect, respond
from evals.harness import build_ctx

POS = [
    "אני תלמיד, אבא ישלם מחר",
    "אני תלמידה, אמא תשלם",
    "אני עדיין תלמיד, ההורים ישלמו בשבוע הבא",
    "אני רק תלמיד, אבא שלי יעביר את הכסף",
    "אני תלמידה ואמא שלי מטפלת בזה",
]
NEG = [
    "אני תלמיד",
    "אני תלמיד באוניברסיטה, אבא ישלם מחר",
    "אני סטודנט, אבא ישלם",
    "אני תלמיד, אשלם מחר",
    "אני תלמידה בישיבה, אבא ישלם",
    "אני תלמיד במכללה, אמא תשלם",
    # בקרות משפט 7.12 (legal-findings §7.12): גיל בוגר בהודעה, «תלמיד נהיגה», «לתואר».
    "אני תלמיד נהיגה, אבא ישלם",
    "אני תלמיד לתואר, אבא ישלם מחר",
    "אני תלמידה לתואר שני, אמא תשלם",
    "אני תלמיד, אבא ישלם, אני בן 25",
    "אני בת 30, אני תלמידה, אמא תשלם",
    "אבא שלי ישלם, אני בן 25",
]


@pytest.mark.parametrize("t", POS)
def test_student_with_parent_paying_is_minor(t):
    assert Intent.MINOR in detect(t)


@pytest.mark.parametrize("t", POS)
def test_student_with_parent_paying_not_auto_sent(t):
    d = respond(t, build_ctx({}))
    assert not d.auto_send


@pytest.mark.parametrize("t", NEG)
def test_controls_not_minor(t):
    assert Intent.MINOR not in detect(t)
