"""מנהל 945 · מבקר 767 (HHHHHHHHHHHHHHHHHHHH 🔴): ספק בגוף ראשון על «ששילמתי» / «(that) I paid» אינו טענת תשלום.

לפני: «I don't think I paid» / «אני לא חושבת ששילמתי» ⇒ PAID_CLAIM «טוען/ת ששילם/ה 1,200 ₪» + השהיה — בעל העסק
מחפש תשלום שלא קיים והתזכורות נעצרות. אחרי: כרטיס «❓ הודעה שלא זיהיתי» בלי השהיה (כמו «לא בטוחה אם שילמתי»).
"""
import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

DOUBT = [
    "I don't think I paid", "I dont think I paid", "I do not think I paid", "I'm not sure I paid",
    "not sure that I paid", "I doubt I paid", "I doubt it that we paid", "I don't believe I paid this invoice",
    "not sure we've paid it yet", "I don't think we have paid", "I'm not certain I paid",
    "אני לא חושבת ששילמתי", "לא חושב ששילמתי", "אנחנו לא חושבים ששילמנו", "לא נראה לי ששילמתי",
    "יש לי ספק ששילמנו", "אני לא מאמין שכבר שילמתי", "לא זכור לי ששילמתי",
]
# ודאות / ספק חיובי / גוף שני / טענה מפורשת לצד הספק ⇒ נשאר טענת תשלום
CLAIM = [
    "אני חושבת ששילמתי", "I think I paid", "I'm sure I paid", "I have no doubt I paid", "without doubt I paid",
    "אין לי ספק ששילמתי", "אין לי שום ספק ששילמתי", "בלי ספק ששילמתי", "אתם לא חושבים ששילמתי?",
    "you don't think I paid?", "I don't think so, I paid yesterday", "I paid. I don't think I paid twice",
    "שילמתי, לא חושבת ששילמתי פעמיים",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", DOUBT)
def test_first_person_doubt_is_not_paid_claim_and_does_not_pause(text):
    d = _d(text)
    assert d.intent is not Intent.PAID_CLAIM, (d.intent, d.owner_summary)
    assert Intent.PAID_CLAIM not in d.secondary
    assert d.stop is Stop.NONE, d.stop
    assert "טוען/ת ששילם/ה" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", CLAIM)
def test_certainty_or_second_person_stays_paid_claim(text):
    d = _d(text)
    assert d.intent is Intent.PAID_CLAIM, (d.intent, d.owner_summary)
    assert d.stop is Stop.PAUSE
