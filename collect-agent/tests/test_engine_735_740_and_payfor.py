"""גבי מנוע (21.12, הוראת Grok): מבקרים 735–740 + הכרעת «what am I paying for?» ⇒ בקשת פירוט.

- 736 🔴 (רגרסיה מ-732): שם באנגלית נבדק מול הכרטיס (שלד-עיצורים Dana≡דנה); קרוב/ה או המשך בגוף ראשון ⇒ אדם אחר.
- 739 🔴: חלון-זמן חיובי לעולם לא ממשיך לשלוח (הכרעת 798).
- 735 / 737 / 738 / 740: הכללות + ביקורות.
"""
import pytest

from app.conversation import Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# ── הכרעת Grok: «what am I paying for?» ⇒ COPY_REQUEST; מחלוקות מפורשות נשארות ──
@pytest.mark.parametrize("text", ["what am I paying for?", "what exactly are we paying for?"])
def test_payfor_question_is_detail_request(text):
    assert _d(text).intent.name == "COPY_REQUEST"


@pytest.mark.parametrize("text", ["I don't owe this", "wrong amount", "Not really sure what exactly we're paying for."])
def test_explicit_disputes_kept(text):
    assert _d(text).intent.name == "DISPUTE"


# ── 736 ──
@pytest.mark.parametrize("text", ["My uncle Joe passed away, so I'll pay next week", "Grandma Rivka died last week",
                                  "Avi died yesterday, we need a few more days"])
def test_736_other_person_not_deceased(text):
    assert "deceased" not in _d(text).tags, text


@pytest.mark.parametrize("text", [
    "Dana passed away, I'm her daughter", "Dana Cohen passed away", "Dana died yesterday"])
def test_736_debtor_name_still_deceased(text):
    assert "deceased" in _d(text).tags, text


def test_736_latin_card_name():
    d = respond("John died last week, so I'll be late", build_ctx({"total": 120000, "name": "John Smith"}))
    assert "deceased" in d.tags


# ── 739 ──
@pytest.mark.parametrize("text", ["only in the evenings please", "רק לא בשבת בבקשה", "תשלחו לי רק אחרי השעה 20",
                                  "please only text me on weekdays"])
def test_739_positive_window_pauses(text):
    d = _d(text)
    assert d.stop in (Stop.PAUSE, Stop.PERMANENT) and not d.auto_send, text


def test_739_not_contact_window():
    assert "time_window" not in _d("I'll be home only after 6pm").tags


# ── 735 ──
@pytest.mark.parametrize("text", [
    "can I pay it off monthly?", "אפשר לשלם חלק החודש?", "could we pay a little each month?"])
def test_735_more(text):
    assert _d(text).intent.name == "PLAN_REQUEST", text


# ── 737 ──
@pytest.mark.parametrize("text", [
    "my new number is 054-1234567", "my phone number has changed", "המייל החדש שלי dana@ex.com"])
def test_737_more(text):
    assert "detail_correction" in _d(text).tags, text


def test_737_not_working_email_not_correction():
    assert "detail_correction" not in _d("my email is not working").tags


# ── 738 ──
def test_738_conditional_threat_is_legal():
    assert _d("I'm going to complain to the consumer council if this isn't fixed").intent.name == "LEGAL"


# ── 740 ──
@pytest.mark.parametrize("text", ["I settled it with your partner yesterday", "התחשבנו כבר, הכל סגור"])
def test_740_more(text):
    assert _d(text).intent.name == "PAID_CLAIM", text


@pytest.mark.parametrize("text", ["סגרנו את החשבון בבנק", "I'll settle it next week", "we settled on 800 as the price"])
def test_740_controls(text):
    assert _d(text).intent.name != "PAID_CLAIM", text
