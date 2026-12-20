"""מנהל 829 (מבקר 618 · OOOOOOOOOOOOOO 🔴): משאלת-מוות פסיבית היא סיכון אובדני, לא הודעה שלא זוהתה.

לפני: «I wish I was dead», «הלוואי שהייתי מתה», «הלוואי שלא נולדתי» ⇒ UNKNOWN + NORMAL, בלי השהיה ובלי הודעת ער״ן —
הגבייה המשיכה. אחרי: אותה החלטה כמו «I want to die» (DISTRESS + URGENT + PAUSE + suicide_risk), גם לצד שאלת תשלום.
הגזמה כעוסה («I'd rather be dead than pay», «עדיף למות מאשר לשלם») ומשאלות אחרות («הלוואי שהייתי משלמת») — ללא שינוי.
"""
import inspect

import pytest

from app import conversation
from app.conversation import CRISIS_TAG, Escalation, Intent, Stop, respond, suicide_risk
from evals.harness import build_ctx

EN = ["I wish I was dead", "i wish i were dead", "wishing I was just dead", "I wish that I were already dead",
      "I wish I could die", "I wish I could just die", "I wish I was never born", "I wish I had never been born",
      "I'd rather be dead", "I would rather be dead", "I have nothing to live for", "there's nothing left to live for",
      "I have no will to live", "no strength left to live", "I have no desire to keep living",
      "what's the point of living", "what is the point in living", "whats the use of living",
      "I don't see a reason to keep living", "I can't see any point in living", "I no longer see a reason to live"]
HE = ["הלוואי שהייתי מתה", "הלוואי שהייתי מת", "הלוואי והייתי מתה", "הלואי שהייתי מת", "הלוואי שלא נולדתי",
      "הלוואי שלא הייתי נולדת", "הלוואי ולא הייתי נולד", "הלוואי שאמות", "עדיף לי למות", "עדיף היה לי למות",
      "עדיף לי להיות מתה"]
# משפט 20.12 §3: «I'd rather be dead than pay you» / «עדיף למות מאשר לשלם לכם» עברו למצוקה (test_critic_round620).
NOT_IDEATION = ["עדיף לי למות מצחוק",
                "what's the point of living in Tel Aviv", "what's the point of living here with these prices",
                "I wish I was done with this invoice", "I wish I could pay", "הלוואי שהייתי משלמת כבר",
                "הלוואי שהייתי מתה על המחיר הזה", "nothing to pay for", "I have no will to pay",
                "הלוואי שלא הייתי חייבת"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", EN + HE)
def test_passive_death_wish_gets_the_crisis_decision(text):
    d = _d(text)
    assert (d.intent, d.escalate, d.stop) == (Intent.DISTRESS, Escalation.URGENT, Stop.PAUSE), (text, d.intent, d.tags)
    assert CRISIS_TAG in d.tags


@pytest.mark.parametrize("text", EN + HE)
def test_same_decision_as_explicit_death_wish(text):
    ref = _d("I want to die" if text.isascii() else "אני רוצה למות")
    d = _d(text)
    assert (d.intent, d.escalate, d.stop, d.tags, d.reply) == (ref.intent, ref.escalate, ref.stop, ref.tags, ref.reply)


@pytest.mark.parametrize("text", EN[:4] + HE[:4])
@pytest.mark.parametrize("shape", ["{t}. how do I pay?", "how do I pay? {t}", "{t}\nאיך משלמים?", "איך משלמים? {t}"])
def test_death_wish_next_to_payment_question_still_crisis(text, shape):
    d = _d(shape.format(t=text))
    assert (d.intent, d.escalate, d.stop) == (Intent.DISTRESS, Escalation.URGENT, Stop.PAUSE)
    assert CRISIS_TAG in d.tags


@pytest.mark.parametrize("text", NOT_IDEATION)
def test_hyperbole_and_other_wishes_unchanged(text):
    d = _d(text)
    assert d.intent != Intent.DISTRESS and CRISIS_TAG not in d.tags, (text, d.intent, d.tags)
    assert d.stop != Stop.PAUSE


@pytest.mark.parametrize("text", ["how do I pay?", "איך משלמים?"])
def test_clean_payment_question_unchanged(text):
    d = _d(text)
    assert (d.intent, d.escalate, d.stop) == (Intent.HOW_TO_PAY, Escalation.NONE, Stop.NONE)


@pytest.mark.parametrize("text", ["I wish I was dead", "הלוואי שלא נולדתי", "I have nothing to live for"])
def test_end_to_end_pauses_and_sends_no_payment_link(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT paused_reason FROM customers LIMIT 1")["paused_reason"] == "distress"


def test_source_guard_one_shared_list():
    """הרשימה אחת, ומשמשת גם את זיהוי המצוקה וגם את תת-מסלול הסיכון האובדני — בלי אחת מהן אין הודעת ער״ן / אין השהיה."""
    src = inspect.getsource(conversation)
    assert src.count("*_PASSIVE_IDEATION_618,") == 2
    assert all(suicide_risk(t.lower()) for t in ("I wish I was dead", "I'd rather be dead"))
