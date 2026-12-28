"""מנהל 1072 (מבקר 879): גסות באנגלית שמופנית לנמען ⇒ ABUSIVE / תג abusive; קללה אגבית באנגלית — לא.

הרשימה צרה בכוונה (כמו 1070 בעברית): «hell» / «damn» / «pissed» / «screwed» בדיבור יומיומי אינם גסות.
שארית 1072 (א): «how the hell do I pay» ⇒ עדיין «❓ לא זיהיתי» (המקבילה האנגלית של 1071) — xfail.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "go to hell", "Go to hell!!", "GO TO HELL", "screw you", "screw off", "piss off", "damn you", "goddamn you",
    "you are scum", "you're scum", "u r scum", "you are all scum", "you scumbags", "asshole", "you assholes",
])
def test_english_abuse_is_abusive(text):
    assert _d(text).intent == Intent.ABUSIVE


@pytest.mark.parametrize("text,intent", [
    ("go to hell, I already paid", Intent.PAID_CLAIM),
    ("screw you, I'm not paying", Intent.DISPUTE),
    ("piss off and stop texting me", Intent.OPT_OUT),
])
def test_abuse_plus_content_keeps_intent_with_tag(text, intent):
    d = _d(text)
    assert d.intent == intent and "abusive" in d.tags


@pytest.mark.parametrize("text", [
    "what the hell is this charge", "damn, I forgot. I'll pay tomorrow", "I'm pissed off, I was charged twice",
    "you screwed up the invoice", "damn it, my card was declined", "screw it, I'll pay tomorrow", "hell no",
    "damn you guys are fast, paying now", "what the hell", "how the hell do I pay",
])
def test_casual_english_swearing_is_not_abusive(text):
    d = _d(text)
    assert d.intent != Intent.ABUSIVE and "abusive" not in d.tags, (d.intent, d.tags)


@pytest.mark.parametrize("text,intent", [
    ("damn, I forgot. I'll pay tomorrow", Intent.PROMISE),
    ("screw it, I'll pay tomorrow", Intent.PROMISE),
    ("I'm pissed off, I was charged twice", Intent.DISPUTE),
])
def test_casual_swearing_keeps_real_intent(text, intent):
    assert _d(text).intent == intent


@pytest.mark.xfail(strict=True, reason="שארית 1072 (א): «how the hell do I pay» ⇒ UNKNOWN, לא קישור תשלום")
def test_residual_how_the_hell_do_i_pay():
    assert _d("how the hell do I pay").intent == Intent.HOW_TO_PAY
