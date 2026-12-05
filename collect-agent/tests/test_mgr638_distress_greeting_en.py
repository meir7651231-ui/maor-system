"""מנהל 638 · «הבא» 6 של 637 — פתיח קצר לפני ביטויי מצוקה **אחרים** המעוגנים ב-`^…$`: אנגלית
(«hey, i can't take it anymore», «hi send help», «hey kms») וגם «שלום, הצילו». היה unknown — בלי השהיה ובלי מייל דחוף.
אותה רשימת פתיחים סגורה (_DISTRESS_LEAD) הורחבה באנגלית; העוגן בסוף נשמר ⇒ משפט עם המשך עסקי לא נבלע."""
import pytest

from app import conversation
from app.conversation import detect


def _iv(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", [
    "hey, i can't take it anymore", "hi i cant take this anymore", "Hello, I can't take it anymore",
    "please i can't take it anymore", "urgent: i can't take it anymore", "hi... i can't take this anymore!!",
    "hey kms", "hi, send help", "hey sos", "שלום, הצילו", "היי הצילו אותי",
    "hey there, good morning, i can't take it anymore"])
def test_lead_before_anchored_distress(text):
    assert "distress" in _iv(text)


@pytest.mark.parametrize("text", [
    "hey whats kms", "hey, i can't take it anymore, when is the payment due?", "הצילו, עוד תזכורת?",
    "hey, help me with the link", "hi, sos is my nickname", "sorry i can't take the call"])
def test_no_over_detection(text):
    assert "distress" not in _iv(text)


def test_bare_forms_unchanged():
    for t in ("i can't take it anymore", "kms", "sos", "הצילו", "אני במצוקה"):
        assert "distress" in _iv(t), t


def test_source_guard_lead_is_closed_list():
    # הפתיח הוא רשימה סגורה ומוגבל לשניים — לא «כל מילה» (אחרת «מי אמר אני במצוקה?» ייתפס)
    assert conversation._DISTRESS_LEAD.endswith("{0,2}")
    assert r"\w+" not in conversation._DISTRESS_LEAD
