"""מנהל 1095 (מבקר 897 · jjjjjjjjjjjjjjjjjjjjjjjj 🟠): «לא אוכל לשלם עד שאקבל משכורת» ⇒ קושי, לא «❓ לא זיהיתי».

«לא יכול לשלם עד שאקבל משכורת» / «אין לי איך לשלם עד שתיכנס המשכורת» כבר קושי + טיוטת פריסה. אותו דבר ב«לא אוכל /
אוכל רק אחרי» יצא «לא זיהיתי» — בעל העסק קיבל «לא זיהיתי» על לקוח שמודה בחוב ומסביר מתי יוכל לשלם. עכשיו אותה קריאה.
4 המקרים ו-2 הבקרות של המבקר כאן.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "לא אוכל לשלם עד שאקבל משכורת", "לא אוכל לשלם לפני המשכורת", "אוכל לשלם רק אחרי המשכורת",
    "לא אוכל לשלם לפני שאקבל משכורת",                      # מבקר 897
    "לא נוכל לשלם עד שתיכנס המשכורת", "אני לא אוכל לשלם עד שאמכור את הרכב", "היי, לא אוכל לשלם עד שאקבל משכורת.",
])
def test_cant_until_salary_is_hardship(text):
    d, ref = _d(text), _d("לא יכול לשלם עד שאקבל משכורת")
    assert d.intent is Intent.CANT_PAY and not d.tags and not d.secondary, (d.intent, d.tags)
    assert (d.reply, d.escalate, d.pause_until, d.plan) == (ref.reply, ref.escalate, ref.pause_until, ref.plan)
    assert "לא זיהיתי" not in d.owner_summary and text[:40] in d.owner_summary
    assert "לא יכול לשלם עד" not in d.owner_summary          # הניסוח הפנימי לא דולף לכרטיס


@pytest.mark.parametrize("text", ["אין לי איך לשלם עד שתיכנס המשכורת", "אני לא יכול לשלם עכשיו"])
def test_critic_controls(text):
    assert _d(text).intent is not Intent.UNKNOWN


# («לא אוכל לשלם עד שתחזירו לי את הכסף» עבר למחלוקת במנהל 1097)
# לא חל: תלות בעסק, אירוע שאינו ברשימה, שאלה ⇒ «לא זיהיתי» כמו קודם; מועד בלוח ⇒ הקריאה הקיימת (הבטחה)
@pytest.mark.parametrize("text", [
    "לא אוכל לשלם עד שתחזירו לי תשובה", "אוכל לשלם רק אחרי שאקבל הסבר", "לא אוכל לשלם עד שאקבל משכורת?",
])
def test_stays_unknown(text):
    assert _d(text).intent is Intent.UNKNOWN


def test_calendar_date_keeps_existing_reading():
    d = _d("לא אוכל לשלם עד ה-10")
    assert d.intent is Intent.PROMISE and str(d.promise_date) == "2026-11-10"
