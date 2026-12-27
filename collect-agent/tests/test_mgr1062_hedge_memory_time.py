"""מנהל 1062 (מבקר 871 🟡): תנאי זיכרון / זמן / הגעה ⇒ הבטחה מסויגת (⏳), לא «התחייב/ה».

הבאג: «אשלם מחר אם אזכור» / «אם אספיק» / «אם אגיע לבנק» ⇒ «התחייב/ה לשלם עד 9.11» + השהיית תזכורות, אף ש-«אם אוכל»
(מנהל 1060) כבר נקרא כהבטחה מסויגת. בקרות: נימוס («אם אפשר»), תנאי שתלוי בעסק, ו-«כש…» — נשארים הבטחה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "אשלם מחר אם לא אשכח", "אשלם מחר אם יהיה לי זמן", "אעביר מחר אם אתפנה", "אשלם מחר אם נספיק",
    "I'll pay tomorrow if I remember", "I'll pay tomorrow if I have time", "I'll pay Friday if I make it to the bank",
    "I'll pay tomorrow if I don't forget",
])
def test_hedged(text):
    d = _d(text)
    assert "hedged_promise" in d.tags and d.intent.name == "UNKNOWN", (d.intent, d.tags)
    assert d.promise_date is None and d.pause_until is None and d.reply is None
    assert "התחייב" not in d.owner_summary.split("ההודעה")[0]


@pytest.mark.parametrize("text", [
    "אשלם מחר", "אשלם מחר אם אפשר", "אשלם מחר כשאגיע הביתה", "אשלם מחר אם תשלחו קישור",
    "I'll pay tomorrow if that's ok", "I'll pay tomorrow if you send me the link",
])
def test_still_a_promise(text):
    d = _d(text)
    assert d.intent.name == "PROMISE" and "hedged_promise" not in d.tags, (d.intent, d.tags)
