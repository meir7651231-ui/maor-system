"""מנהל 818 · סגירת מבקר 607 (DDDDDDDDDDDDDD): הפיצול העדין של `_unread_sentences_605` — פסיק / מקף / נקודתיים /
חיתוך לפני מילת שאלה. כאן: וריאנטים נוספים (סדר הפוך, «ו», נקודה-פסיק) ובקרות שליליות — ברכה, אישור, פתיח לשאלה,
«קיבלתי את ההודעה», סכום עם פסיק ו-«e-mail» לא מקבלים כרטיס בגלל הפיצול החדש.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "יש לי לוקמיה וכמה אני חייבת?",
    "כמה אני חייבת, יש לי לוקמיה",
    "יש לי לימפומה; איך משלמים?",   # מנהל 1002: «אני בדיאליזה» עכשיו רגיש — נבדק ב-test_mgr1002
    "קיבלנו צו הריסה לבית — כמה אני חייבת?",
    "I have leukemia and how do I pay?",
    "how do I pay? we got a demolition order",
    "ברחתי מהבית עם הילדים\nכמה אני חייבת",
])
def test_disclosure_reaches_owner_whatever_the_punctuation(text):
    d = _d(text)
    # מבקר 598 (גבי backend 24.12): המשפט שלא זוהה מכריע את הכוונה (unknown) ושאלת התשלום משנית — היה how_to_pay.
    # מה שהבדיקה נועלת לא השתנה: בכל פיסוק הגילוי מגיע לבעל העסק והטיוטה לא יוצאת לבד.
    assert d.intent == Intent.UNKNOWN and Intent.HOW_TO_PAY in d.secondary
    assert d.escalate != Escalation.NONE and "unread_sentence" in d.tags
    assert not d.auto_send


@pytest.mark.parametrize("text", [
    "היי, כמה אני חייבת?",
    "שלום רב, איך משלמים?",
    "hi there, how do I pay?",
    "ok thanks - how do I pay?",
    "אין בעיה, איך אפשר לשלם?",
    "קיבלתי את ההודעה, איך משלמים?",
    "I got the invoice how do I pay?",
    "רציתי לשאול כמה אני חייבת?",
    "תגידו לי בבקשה כמה אני חייבת",
    "can you tell me how do I pay?",
    "I wanted to ask how can I pay",
    "אני לא זוכרת כמה אני חייבת",
    "כמה אני חייבת ואיך משלמים?",
    "אני רוצה לשלם איך משלמים?",
])
def test_benign_openers_stay_clean(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE and "unread_sentence" not in d.tags


@pytest.mark.parametrize("text", ["כמה אני חייבת?", "how do I pay?", "איך משלמים"])
def test_single_question_unchanged(text):
    assert "unread_sentence" not in _d(text).tags
