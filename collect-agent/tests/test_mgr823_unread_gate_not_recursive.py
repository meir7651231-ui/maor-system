"""מנהל 823 · מבקר 613 (JJJJJJJJJJJJJJ): שער «משפט שלא זוהה» לא רץ שוב בתוך בדיקת חלק.

הבאג: `_unread_sentences_605` קרא ל-`respond()` על כל פסוקית / רישא / זנב, ו-`respond()` הריץ את אותו שער על החלק
⇒ מספר הקריאות ל-`_respond_core` הוכפל בכל פסיק (2 חזרות: 9 · 3: 41 · 4: 165 · 5: 300 · 10: ~40 ש׳), ו-200 חזרות
היו מגיעות לעומק רקורסיה. עכשיו: מספר הקריאות חסום בקבוע, בלי תלות באורך ההודעה.
הבדיקות סופרות קריאות (דטרמיניסטי) ולא מודדות זמן.
"""
import pytest

import app.conversation as conv
from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx

CALL_CAP = 30   # 1 להודעה + ≤ 6 משפטים + ≤ 6 פסוקיות + ≤ 4 × 2 חיתוכים לפני שאלה + ≤ 4 × 2 אחריה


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


@pytest.mark.parametrize("unit", ["כמה אני חייבת", "how much do I owe", "איך משלמים", "how do I pay"])
@pytest.mark.parametrize("k", [2, 3, 5, 8, 10, 40, 200])
def test_call_count_is_bounded_regardless_of_repeats(calls, unit, k):
    d = respond(", ".join([unit] * k), _ctx())
    assert len(calls) <= CALL_CAP, len(calls)
    assert d.intent == Intent.HOW_TO_PAY


@pytest.mark.parametrize("text", [
    " ".join(["how do I pay I have leukemia and what can I do when I am sick"] * 30),
    " ".join(["כמה אני חייבת אני בדיאליזה ואיך משלמים"] * 30),
    "כמה אני חייבת? " + " ".join(f"how{i} can what{i} where i have x{i}" for i in range(150)),
    ". ".join(["כמה אני חייבת", "איך משלמים"] * 50),
])
def test_call_count_is_bounded_on_long_unpunctuated_and_many_sentence_text(calls, text):
    respond(text, _ctx())
    assert len(calls) <= CALL_CAP, len(calls)


def test_repeated_part_is_decided_once(calls):
    respond(", ".join(["כמה אני חייבת"] * 5), _ctx())
    assert calls.count("כמה אני חייבת") == 1


def test_memo_is_cleared_after_each_message_and_after_error(monkeypatch):
    assert conv._GATE_MEMO_613.get() is None
    respond("שלום, יש לי לוקמיה, כמה אני חייבת?", _ctx())
    assert conv._GATE_MEMO_613.get() is None

    def boom(*_a, **_k):
        raise RuntimeError("x")

    monkeypatch.setattr(conv, "_unread_sentences_605", boom)
    with pytest.raises(RuntimeError):
        respond("כמה אני חייבת?", _ctx())
    assert conv._GATE_MEMO_613.get() is None


def test_ctx_is_not_shared_between_messages():
    """הזיכרון לפי טקסט בלבד ⇒ חייב להימחק בין הודעות: אותה פסוקית מול לקוחה אחרת מוכרעת מחדש."""
    a = respond("שלום, כמה אני חייבת?", build_ctx({"total": 120000, "name": "דנה כהן"}))
    b = respond("שלום, כמה אני חייבת?", build_ctx({"total": 5500, "name": "רות לוי"}))
    assert a.reply != b.reply


# שימור: הגילוי עדיין מגיע לבעל העסק בכל צורות הכתיב (605 / 607 / 609), והשאלות הנקיות נשארות נקיות (611 / 612)
@pytest.mark.parametrize("text", [
    "יש לי לוקמיה. כמה אני חייבת?",
    "שלום, יש לי לוקמיה, כמה אני חייבת, ואיך משלמים, ואיפה הקישור?",
    "יש לי לוקמיה כמה אני חייבת?",
    "כמה אני חייבת אני בדיאליזה",
    "how do I pay I'm on dialysis",
    "סליחה יש לי לוקמיה כמה אני חייבת?",
    "סליחה על השעה, יש לי לוקמיה, כמה אני חייבת?",
])
def test_disclosure_still_reaches_owner(text):
    d = respond(text, _ctx())
    assert d.escalate != Escalation.NONE and d.auto_send is False, text


@pytest.mark.parametrize("text", [
    "כמה אני חייבת?",
    "שלום, כמה אני חייבת?",
    "סליחה על השעה, כמה אני חייבת?",
    "שלום, רציתי לדעת כמה אני חייבת",
    "sorry it took me so long, how do I pay?",
])
def test_clean_questions_stay_clean(text):
    d = respond(text, _ctx())
    assert d.intent == Intent.HOW_TO_PAY and d.escalate == Escalation.NONE and "unread_sentence" not in d.tags, text


def test_source_guard_gate_does_not_reenter():
    import inspect
    src = inspect.getsource(conv._unread_sentence_gate_605)
    assert "_GATE_MEMO_613.get() is not None" in src and "finally" in src
    for fn in (conv._unread_among_605, conv._unread_before_question_607, conv._unread_after_question_609):
        body = inspect.getsource(fn)
        assert "_solo_613(" in body and " respond(" not in body, fn.__name__
