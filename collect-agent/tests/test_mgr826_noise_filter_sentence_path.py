"""מנהל 826 — סגירת מבקר 615 (LLLLLLLLLLLLLL): מסנן הרעש `_noise_607` חל גם במסלול המשפטים (נקודה / ! / שורה חדשה),
לא רק במסלול הפסוקיות (פסיק). כאן: (א) הרעש נקי בכל מפריד משפטים; (ב) הסינון לא בולע גילוי — משפט שאינו רעש
ממשיך להגיע לבעל העסק גם כשלצדו משפט רעש; (ג) נקודה ופסיק נותנים אותה הכרעה; (ד) הגנת מקור.
"""
import inspect

import pytest

from app import conversation
from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

NOISE = ["סליחה על השעה", "sorry for the late reply", "אין בעיה", "I'm not sure", "קיבלתי את ההודעה שלכם",
         "רק עכשיו ראיתי את ההודעה", "just saw this", "סליחה שלא חזרתי אלייך", "sorry it took me so long",
         "sorry to bother you", "סליחה על ההטרדה"]
DISCLOSURE = ["יש לי לוקמיה", "אני בדיאליזה", "I'm on dialysis", "הייתי באשפוז חודש", "my husband passed away"]


def _q(w):
    return "how do I pay?" if w[0].isascii() else "כמה אני חייבת?"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("sep", [". ", "! ", "\n", ".\n"])
@pytest.mark.parametrize("w", NOISE)
def test_noise_sentence_clean_any_separator(w, sep):
    d = _d(w + sep + _q(w))
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE, d.tags


@pytest.mark.parametrize("w", NOISE)
def test_period_and_comma_agree(w):
    a, b = _d(w + ". " + _q(w)), _d(w + ", " + _q(w))
    assert (a.intent, a.escalate, a.auto_send) == (b.intent, b.escalate, b.auto_send)


@pytest.mark.parametrize("w", DISCLOSURE)
def test_disclosure_sentence_still_escalates(w):
    assert _d(w + ". " + _q(w)).escalate != Escalation.NONE


@pytest.mark.parametrize("w", DISCLOSURE)
@pytest.mark.parametrize("n", ["סליחה על השעה", "sorry for the late reply"])
def test_noise_does_not_hide_disclosure_next_to_it(w, n):
    """משפט רעש + משפט גילוי + שאלה: הרעש מסונן, הגילוי לא."""
    q = _q(w)
    for text in (f"{n}. {w}. {q}", f"{w}. {n}. {q}"):
        assert _d(text).escalate != Escalation.NONE, text


@pytest.mark.parametrize("text", [
    "סליחה שלא עניתי, הייתי באשפוז. כמה אני חייבת?",
    "סליחה שלא עניתי כי הייתי באשפוז. כמה אני חייבת?",
    "sorry I didn't reply, I was in hospital. how do I pay?",
    "אני לא בטוחה שאני יכולה לשלם החודש. כמה אני חייבת?",
])
def test_apology_with_extra_content_not_swallowed(text):
    assert _d(text).escalate != Escalation.NONE


def test_quote_shows_only_the_non_noise_sentence():
    d = _d("סליחה על השעה. יש לי לוקמיה. כמה אני חייבת?")
    joined = " ".join(d.owner_actions)
    assert "לוקמיה" in joined and "סליחה על השעה" not in joined


@pytest.mark.parametrize("text", ["סליחה על השעה. כמה אני חייבת?", "אין בעיה. כמה אני חייבת?",
                                  "I'm not sure. how do I pay?"])
def test_end_to_end_no_card(svc, text):
    svc.sync()
    svc.inbound("sms", "050-1234567", text)
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 0


def test_end_to_end_disclosure_card(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "סליחה על השעה. יש לי לוקמיה. כמה אני חייבת?")
    assert svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")["needs_owner"] == 1


@pytest.mark.parametrize("sep", ["\n", ".\n", ",\n", "\n\n"])
@pytest.mark.parametrize("w", DISCLOSURE)
def test_disclosure_on_its_own_line_still_escalates(w, sep):
    assert _d(w + sep + _q(w)).escalate != Escalation.NONE


def test_source_guard_filter_on_both_paths():
    src = inspect.getsource(conversation._unread_sentences_605)
    assert src.count("if not _noise_607(x)") == 2
