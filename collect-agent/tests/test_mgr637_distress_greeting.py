"""מנהל 637 · מבקר 413 🟠 LLLLLL — פתיח קצר («שלום», «היי», «דחוף», «בבקשה», «תעזרו לי») לפני «אני במצוקה/בדיכאון/
לא יכול/ה יותר» ⇒ מצוקה (השהיה + מייל דחוף). רשימת פתיחים סגורה — בקרות אי-זיהוי-יתר."""
import pytest

from app.conversation import detect


def _iv(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", ["היי דחוף, אני במצוקה", "שלום אני לא יכולה יותר", "בוקר טוב. אני בדיכאון",
                                  "אהלן אני במצב קשה", "סליחה, אנחנו במצוקה נוראית",
                                  "שלום, אני בדיכאון ולא מצליחה לשלם עכשיו"])
def test_lead_variants_detected(text):
    assert "distress" in _iv(text)


@pytest.mark.parametrize("text,expected", [("הצילו, עוד תזכורת?", "unknown"), ("מי אמר אני במצוקה?", "unknown"),
                                           ("שלום אני לא במצוקה", "unknown"),
                                           ("שלום, אני במצוקה כלכלית", "cant_pay")])
def test_no_over_detection(text, expected):
    assert _iv(text) == [expected]
