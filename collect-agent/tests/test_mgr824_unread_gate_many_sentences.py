"""מנהל 824 · מבקר 614 (KKKKKKKKKKKKKK): שער «משפט שלא זוהה» לא מדלג על הודעה של 7+ משפטים.

עכשיו: כל חלק שונה נבדק (עד 20); יותר מ-20 חלקים שונים ⇒ כרטיס «לא כל המשפטים נבדקו», לא דילוג שקט.
הבדיקות סופרות קריאות (דטרמיניסטי), לא זמן.
"""
import pytest

import app.conversation as conv
from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

QS = ["כמה אני חייבת?", "איך משלמים?", "איפה הקישור?", "אפשר לשלם בכרטיס?", "אפשר לשלם בביט?"]


def _ctx():
    return build_ctx({"total": 120000, "name": "דנה כהן"})


@pytest.fixture
def calls(monkeypatch):
    n = []
    orig = conv._respond_core

    def counted(*a, **k):
        n.append(a[0])
        return orig(*a, **k)

    monkeypatch.setattr(conv, "_respond_core", counted)
    return n


@pytest.mark.parametrize("pos", [0, 3, 6, 9, 12])
@pytest.mark.parametrize("sep", [" ", ", "])
def test_disclosure_anywhere_among_many_parts_reaches_owner(pos, sep):
    parts = (["שלום.", "קיבלתי את ההודעה.", "תודה."] + QS * 2)[:12]
    parts.insert(min(pos, len(parts)), "אני בדיאליזה.")
    text = sep.join(p.rstrip(".?") if sep == ", " else p for p in parts)
    d = respond(text, _ctx())
    assert d.escalate != Escalation.NONE, (d.intent, d.tags)
    if d.intent == Intent.HOW_TO_PAY:
        assert "unread_sentence" in d.tags and d.auto_send is False
        assert any("דיאליזה" in a for a in d.owner_actions)


@pytest.mark.parametrize("k", [7, 12, 40, 200])
def test_repeated_pure_questions_stay_clean_and_bounded(calls, k):
    d = respond(" ".join((QS * 50)[:k]), _ctx())
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE, d.tags
    assert len(calls) <= 1 + 2 * len(QS) + 16


def test_more_than_twenty_distinct_parts_is_a_card_not_a_silent_skip(calls):
    text = " ".join(f"איך משלמים על חשבונית {i}?" for i in range(1, 26))
    d = respond(text, _ctx())
    if d.intent == Intent.HOW_TO_PAY:
        assert d.escalate != Escalation.NONE and d.auto_send is False
        assert {"unread_sentence", "many_sentences"} <= set(d.tags)
        assert any("לא כולם נבדקו" in a for a in d.owner_actions)
    assert len(calls) <= 60


def test_part_budget_is_bounded(calls):
    """20 משפטים שונים + 20 פסוקיות שונות + ≤ 16 חיתוכים + ההודעה עצמה."""
    text = " ".join(f"{q[:-1]} בבקשה {i}?" for i, q in enumerate(QS * 4))
    respond(text, _ctx())
    assert len(calls) <= 1 + 20 + 20 + 16


def test_source_guard_no_upper_bound_skip():
    import inspect
    src = inspect.getsource(conv._unread_among_605)
    assert "<= 6" not in src and "_TOO_MANY_614" in src and "_MAX_PARTS_614" in src
