"""מנהל 952 · QA39b (גבי בדיקות, סט #39b מול ea904a30): 4 ניסוחים שכנים לתיקוני 763 / 766 / 769 / 771 היו
UNKNOWN + Stop.NONE («❓ הודעה שלא זיהיתי», התזכורות ממשיכות). כל ניסוח חייב לקבל את ההכרעה של השכן שכבר תוקן."""
from datetime import date

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

TODAY = date(2026, 11, 8)   # יום ראשון — «היום» של build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


# ── 763: משלם/ת-צד-ג׳ באחריות כללית, עם «כל ה…» ו«בבית» ──
@pytest.mark.parametrize("text", [
    "אשתי מטפלת בכל התשלומים בבית", "אשתי מטפלת בכל התשלומים", "בעלי אחראי על כל החשבונות בבית",
    "אשתי מנהלת את כל החשבונות", "my wife handles all the bills at home",
    "my husband takes care of the bills in our house",
])
def test_763_general_responsibility_with_all_and_home(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.stop is Stop.PAUSE and d.promise_date is None, (text, d.intent, d.stop)


@pytest.mark.parametrize("text", [
    "בעלי אחראי על החשבונות בעבודה", "בעלי אחראי על כל החשבונות בעבודה", "בעלי מטפל בכל התשלומים בעבודה",
    "אשתי לא מטפלת בכל התשלומים בבית", "my husband handles the bills at his work",
    "my wife handles all the bills at the office",
])
def test_763_controls_role_or_negation_untouched(text):
    assert _d(text).intent is not Intent.PROMISE, text


# ── 766: משלם/ת ברגע זה ⇒ הבטחה להיום ──
@pytest.mark.parametrize("text", [
    "I'm paying as we speak", "paying as we speak", "I'm paying it as we speak", "I am sending the money as we speak",
    "we're transferring it as we speak", "I'm paying this very minute",
])
def test_766_paying_as_we_speak_is_today(text):
    d = _d(text)
    assert (d.intent is Intent.PROMISE
            and d.stop is Stop.PAUSE
            and d.promise_date == TODAY), (text, d.intent, d.promise_date)


@pytest.mark.parametrize("text", [
    "I'm not paying as we speak", "are you paying as we speak?", "if I'm paying as we speak do I get a discount?",
])
def test_766_controls_not_a_promise(text):
    assert _d(text).intent is not Intent.PROMISE, text


# ── 769: שאלת כן / לא על מסירת מזומן / צ׳ק ⇒ HOW_TO_PAY + offline_method_question ──
@pytest.mark.parametrize("text", [
    "אפשר להביא לכם מזומן?", "אפשר להביא מזומן?", "אפשר להביא מזומן מחר?", "אפשר למסור לכם צ'ק?",
    "אפשר להשאיר אצלכם המחאה?",
    "can I bring you cash?", "can I drop off a check?", "could we mail a cheque?",
])
def test_769_bring_cash_question_is_flagged(text):
    d = _d(text)
    assert (d.intent is Intent.HOW_TO_PAY
            and "offline_method_question" in d.tags
            and d.stop is Stop.NONE), (text, d.intent, d.tags)


@pytest.mark.parametrize("text,intent", [
    ("אביא מזומן מחר", Intent.PROMISE),                # חיווי ⇒ הבטחה (950), לא שאלה
    ("אפשר לשלם במזומן?", Intent.HOW_TO_PAY),           # 948 — כמו קודם
])
def test_769_neighbours_unchanged(text, intent):
    assert _d(text).intent is intent, text


@pytest.mark.parametrize("text", ["אפשר לשלוח לכם צילום של הצ'ק?", "אפשר להביא לכם את המסמכים?",
    "can I bring you the paperwork?"])
def test_769_controls_not_a_method_question(text):
    assert "offline_method_question" not in _d(text).tags, text


def test_769_cash_or_card_is_answered_by_the_link():
    d = _d("can I bring cash or card?")
    assert d.intent is Intent.HOW_TO_PAY and "offline_method_question" not in d.tags


# ── 771: «hand you» / «give you» + מושא כספי ⇒ הבטחה עם מועד ──
@pytest.mark.parametrize("text", [
    "I'll hand you the cash on Tuesday", "I'll give you the money on Tuesday", "I will hand you a check on Tuesday",
    "we'll give you the payment on Tuesday",
])
def test_771_hand_you_the_cash_has_date_and_pause(text):
    d = _d(text)
    assert (d.intent is Intent.PROMISE
            and d.stop is Stop.PAUSE
            and d.promise_date == date(2026, 11, 10)), (text, d.intent, d.promise_date)


def test_771_same_verdict_as_hand_over():
    a, b = _d("I'll hand you the cash on Tuesday"), _d("I'll hand over the cash on Tuesday")
    assert (a.intent, a.stop, a.promise_date) == (b.intent, b.stop, b.promise_date)


@pytest.mark.parametrize("text", [
    "I'll hand you the keys on Tuesday", "I won't hand you the cash", "he'll hand you the cash on Tuesday",
    "I'll give you a call on Tuesday", "I'll give the money to my wife",
])
def test_771_controls_not_a_promise(text):
    assert _d(text).intent is not Intent.PROMISE, text


# ── ratchet מקצה לקצה: כל 36 הזרימות של הסט החתום #39b (CSV ⇒ הודעה נכנסת ⇒ כרטיס / השהיה) ──
import json  # noqa: E402
from pathlib import Path  # noqa: E402

from evals.csv_flows import run_flow  # noqa: E402

_SET = Path(__file__).resolve().parent.parent / "evals/heldout/external-2026-12-23-qa39b-csvflows.jsonl"
_FLOWS = [json.loads(x) for x in _SET.read_text(encoding="utf-8").splitlines() if x.strip()]


def test_set_39b_size():
    assert len(_FLOWS) == 36


@pytest.mark.parametrize("flow", _FLOWS, ids=[f["id"] for f in _FLOWS])
def test_set_39b_flow_passes_end_to_end(flow):
    fails, notes = run_flow(flow)
    assert not fails, (fails, notes)
