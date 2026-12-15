"""מנהל 812 · מבקר 602 (YYYYYYYYYYYYY): כבר שאלנו «עד מתי?» והתשובה שוב מועד שלא מפוענח ⇒ כרטיס לבעל העסק.

לא רשימת חגים: כל תשובה מעורפלת-מועד במצב AWAITING_DATE מגיעה לבעל העסק (השאלה ללקוח נשארת).
נשאר כמו שהיה: מחוץ ל-AWAITING_DATE (פעם ראשונה) — שואלים בלי כרטיס; חג קרוב/מוכר — הנתיב שלו; «אשלם» חוזר — בלי כרטיס.
"""
import pytest

from app.conversation import Escalation, respond
from evals.harness import build_ctx


def _d(t, state="awaiting_date"):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן", "state": state}))


@pytest.mark.parametrize("t", ["אחרי פורים", 'אחרי ל"ג בעומר', 'אחרי ט"ו בשבט', "בפסח"])
def test_vague_answer_after_we_asked_reaches_owner(t):
    d = _d(t)
    assert d.escalate != Escalation.NONE and "vague_again" in d.tags, (d.intent, d.escalate, d.tags)
    assert "לא הצלחתי להבין" in d.owner_summary
    assert "עד איזה תאריך" in d.reply   # השאלה ללקוח לא השתנתה


def test_first_vague_answer_still_just_asks():
    d = respond("אחרי פורים", build_ctx({"total": 120000, "name": "דנה כהן"}))
    assert "vague_again" not in d.tags


def test_far_known_holiday_keeps_its_own_card():
    d = _d("אחרי פסח")
    assert "far_holiday" in d.tags and "vague_again" not in d.tags


def test_bare_promise_again_no_card():
    d = _d("אשלם")
    assert d.escalate == Escalation.NONE and "vague_again" not in d.tags
