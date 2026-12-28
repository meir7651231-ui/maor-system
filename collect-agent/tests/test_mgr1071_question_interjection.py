"""מנהל 1071 · שארית 1070 (א): «איך לעזאזל משלמים פה?» ⇒ קישור תשלום, לא «❓ לא זיהיתי».

מילת הקריאה «לעזאזל» אחרי מילת שאלה שברה את תבנית «איך משלמים». עכשיו: כשהתוצאה UNKNOWN, ואותה הודעה בלי המילה היא
HOW_TO_PAY ⇒ התשובה של ההודעה הנקייה, והכרטיס מצטט את ההודעה המקורית. קללה אמיתית / מחלוקת / תלונה על הסכום ⇒ כמו קודם.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["איך לעזאזל משלמים פה?", "איפה לעזאזל משלמים?", "כמה לעזאזל אני חייב?",
                                  "איך   לעזאזל משלמים פה"])
def test_question_with_interjection_gets_link(text):
    d = _d(text)
    assert d.intent is Intent.HOW_TO_PAY and "abusive" not in d.tags, (d.intent, d.tags)
    assert d.reply and "http" in d.reply
    assert "לעזאזל" in (d.owner_summary or "")   # הכרטיס מצטט את ההודעה כפי שנכתבה


@pytest.mark.parametrize("text,intent", [
    ("מה לעזאזל אתם רוצים ממני", Intent.ABUSIVE),
    ("איך לעזאזל אתם מעיזים", Intent.ABUSIVE),
    ("איך לעזאזל משלמים פה? לכו לעזאזל", Intent.ABUSIVE),
    ("איך לעזאזל משלמים לכם, גנבים", Intent.ABUSIVE),
    ("מה לעזאזל הסכום הזה? לא הזמנתי כלום", Intent.DISPUTE),
    ("מה לעזאזל הסכום הזה?", Intent.UNKNOWN),          # תלונה על הסכום — לבעל העסק, לא קישור
    ("למה לעזאזל קיבלתי את זה שוב", Intent.UNKNOWN),
])
def test_unchanged(text, intent):
    assert _d(text).intent is intent


@pytest.mark.xfail(strict=True, reason="שארית 1071 (א): «מה לעזאזל עם הקישור?» ⇒ ABUSIVE («לעזאזל עם» נקרא כקללה)")
def test_what_about_the_link():
    assert _d("מה לעזאזל עם הקישור?").intent is not Intent.ABUSIVE
