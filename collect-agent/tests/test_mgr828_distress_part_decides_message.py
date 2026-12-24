"""מנהל 828 — סגירת מבקר 617 (NNNNNNNNNNNNNN 🔴): חלק שלבדו DISTRESS + URGENT מכריע את ההודעה כולה.

לפני: שער 605 ספר רק חלק שלבדו UNKNOWN ⇒ «I'm depressed, how do I pay?» = how_to_pay נקי, בלי כרטיס ובלי התראה.
אחרי: אותה החלטה כמו למצוקה לבדה (השהיה + דחוף), שאלת התשלום ככוונה משנית, תגית `distress_part`.
"""
import inspect

import pytest

from app import conversation
from app.conversation import DISTRESS_PART_TAG_617, Escalation, Intent, Stop, respond
from evals.harness import build_ctx

DISTRESS = ["I'm depressed", "I'm so depressed", "I can't take it anymore", "אני לא יכולה יותר", "אני לא יכול יותר"]
QUESTIONS_EN = ["how do I pay?", "how much do I owe?"]
QUESTIONS_HE = ["כמה אני חייבת?", "איך משלמים?"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _is_he(x):
    return any("א" <= c <= "ת" for c in x)


def _pairs():
    for s in DISTRESS:
        for q in (QUESTIONS_HE if _is_he(s) else QUESTIONS_EN):
            for sep in (", ", ". ", " ", "\n"):
                yield f"{s}{sep}{q}"
            for sep in (" ", ". "):
                yield f"{q}{sep}{s}"


@pytest.mark.parametrize("text", list(_pairs()))
def test_distress_next_to_payment_question_decides(text):
    d = _d(text)
    assert d.intent == Intent.DISTRESS, (text, d.intent, d.tags)
    assert d.escalate == Escalation.URGENT and d.stop == Stop.PAUSE and d.auto_send is False
    assert Intent.HOW_TO_PAY in d.secondary


@pytest.mark.parametrize("text", ["I'm depressed, how do I pay?", "אני לא יכולה יותר כמה אני חייבת?"])
def test_same_protection_as_distress_alone(text):
    d = _d(text)
    part = text.split(",")[0] if "," in text else "אני לא יכולה יותר"
    solo = _d(part)
    assert (d.intent, d.escalate, d.stop, d.pause_until, d.reply, d.owner_actions) == \
           (solo.intent, solo.escalate, solo.stop, solo.pause_until, solo.reply, solo.owner_actions)
    assert DISTRESS_PART_TAG_617 in d.tags and set(solo.tags) <= set(d.tags)


@pytest.mark.parametrize("text", ["how do I pay?", "כמה אני חייבת?", "שלום, כמה אני חייבת?",
                                  "תודה, כמה אני חייבת?"])
def test_plain_question_unchanged(text):
    d = _d(text)
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE and DISTRESS_PART_TAG_617 not in d.tags


@pytest.mark.parametrize("text", ["I'm not depressed, how do I pay?", "לא יכול יותר מ-300, כמה אני חייב?",
                                  "depressed, how do I pay?"])
def test_not_distress_alone_not_promoted(text):
    """שלילה, «לא יכול יותר מ-300» ומילה בודדת — לבדם אינם מצוקה דחופה ⇒ לא הופכים למצוקה (ייתכן כרטיס רגיל של 605)."""
    d = _d(text)
    # מבקר 598: משפט שלא זוהה ⇒ הכוונה unknown (שאלת התשלום משנית); מה שנעול כאן — לא מצוקה, לא דחוף.
    assert d.intent in (Intent.HOW_TO_PAY, Intent.UNKNOWN) and Intent.DISTRESS not in d.all_intents
    assert d.escalate != Escalation.URGENT and DISTRESS_PART_TAG_617 not in d.tags


def test_already_distress_message_not_retagged():
    d = _d("אני בדיכאון, כמה אני חייבת?")
    assert d.intent == Intent.DISTRESS and DISTRESS_PART_TAG_617 not in d.tags


def test_many_parts_bounded():
    text = ". ".join(f"משפט מספר {i} על משהו" for i in range(40)) + ". כמה אני חייבת?"
    assert len(conversation._gate_parts_617(conversation._fold(text))) <= conversation._MAX_PARTS_614


def test_end_to_end_urgent_card_and_pause(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "I'm depressed, how do I pay?")
    row = svc.db.one("SELECT needs_owner, intent FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and row["intent"] == "distress"


def test_source_guard_gate_checks_distress_before_unknown():
    src = inspect.getsource(conversation._unread_sentence_gate_605)
    assert "_distress_part_617" in src and src.index("_distress_part_617") < src.index("_unread_sentences_605")


@pytest.mark.parametrize("text", ["I cant take this anymore, the app keeps crashing, how do I pay?",
                                  "I can't take it anymore. the site is down again. how do I pay?"])
def test_ambiguous_phrase_with_other_content_gets_normal_card_not_distress(text):
    """מלכודת מבקר 111: «can't take this anymore» + הסבר (תסכול מהאפליקציה) ⇒ לא מצוקה, כן כרטיס עם הציטוט."""
    d = _d(text)
    # מבקר 598: הכוונה unknown (שאלת התשלום משנית) — עדיין לא מצוקה, כרטיס רגיל עם הציטוט, הטיוטה לא יוצאת לבד.
    assert d.intent == Intent.UNKNOWN and Intent.HOW_TO_PAY in d.secondary and Intent.DISTRESS not in d.all_intents
    assert d.escalate == Escalation.NORMAL and d.auto_send is False
    assert "unread_sentence" in d.tags and "anymore" in " ".join(d.owner_actions)


@pytest.mark.parametrize("text", ["I'm depressed. the app keeps crashing. how do I pay?",
                                  "האתר שלכם איטי. אני ממש בדיכאון. כמה אני חייבת?"])
def test_explicit_distress_word_decides_even_with_other_content(text):
    d = _d(text)
    assert d.intent == Intent.DISTRESS and d.escalate == Escalation.URGENT and d.stop == Stop.PAUSE
