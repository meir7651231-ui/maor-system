"""מנהל 800 — מבקר 535 (FFFFFFFFFFF 🔴 + GGGGGGGGGGG 🟡), שניהם תוקפים את 799.

FFFFFFFFFFF: «after that» / «anytime» אחרי חלון זמן הם תמידיות רק כשאין אחריהם היתר לפנות שוב —
«this week, after that you can» ⇒ חלון (השהיה + כרטיס, כמו 798), לא הסרה לצמיתות.
GGGGGGGGGGG: פועל חיוב («you charged / billed me the wrong amount»), sum / total,
«isn't right», «not the right amount» = מחלוקת.
"""
from __future__ import annotations

import pytest

from app.conversation import Intent, detect


@pytest.mark.parametrize("text", [
    "Do not text me this week, after that you can", "Do not contact me today, after that it's fine",
    "Do not text me before Sunday, after that is ok",
    "Do not message me this week and after that you can text me again",
    "Do not text me tonight, any time after that works", "Do not contact me this week, anytime is fine after",
    "Do not text me today, after that you may", "don't text me this week, after that feel free",
    "Do not contact me until Monday, after that go ahead", "Do not text me today, after that okay",
])
def test_window_then_permission_is_window(text):
    assert Intent.OPT_OUT not in detect(text)


@pytest.mark.parametrize("text", [
    "Do not text me this week or after that", "Do not text me this week, or after that either",
    "Do not contact me today, not after that either", "Do not text me this week, after that you can't either",
    "Do not text me today, after that is not ok either", "Do not text me this week, after that never again",
    "Do not contact me today and not any time after that", "Do not text me tonight or anytime",
    "Do not text me this week and after that", "Do not contact me tonight or ever again",
    "Please do not contact me today or in the future", "Do not message me tonight, or at all",
])
def test_window_then_forever_still_optout(text):
    assert Intent.OPT_OUT in detect(text)


@pytest.mark.parametrize("text,opted", [("Do not text me today, after that it's fine", 0),
                                        ("Do not text me this week, after that you can't either", 1)])
def test_inbound_permission_vs_forever(svc, text, opted):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT opted_out FROM customers WHERE phone='050-1234567'")["opted_out"] == opted


@pytest.mark.parametrize("text", [
    "you charged me the wrong amount", "You billed me the wrong amount", "you charged the wrong amount",
    "you've billed us the wrong total", "you invoiced me for the wrong amount", "I was charged the wrong amount",
    "we got billed an incorrect sum", "I think you charged me the wrong amount", "Hi, you billed me the wrong amount",
    "the sum is incorrect", "the total isn't right", "amount isn't right", "the amount isn't correct",
    "amount doesn't look right", "This is not the right amount", "Not the right amount", "that's not the right amount",
    "it isn't the correct total", "not the correct sum", "the amount isn't correct, please check",
])
def test_charge_verb_and_negated_right_amount_is_dispute(text):
    assert Intent.DISPUTE in detect(text)


@pytest.mark.parametrize("text", [
    "is this not the right amount?", "not the right amount?", "did you charge me the wrong amount?",
    "is the sum incorrect?", "you charged me the right amount", "the amount is fine", "i think the amount is fine",
    "not the right time", "the total is too high for me", "the amount isn't right for me to pay",
    "I paid the wrong amount by mistake", "what amount?",
])
def test_lookalikes_are_not_dispute(text):
    assert Intent.DISPUTE not in detect(text)


def test_inbound_charged_wrong_amount_marks_dispute(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "you charged me the wrong amount")
    assert svc.db.one("SELECT disputed FROM customers WHERE phone='050-1234567'")["disputed"] == 1
