"""מנהל 999 (שארית 998 א): בקשת זמן באנגלית שהיא כל ההודעה — «give me a week», «give me until Friday», «I need two more
weeks» — נקראה UNKNOWN (המועד אבד, התזכורות המשיכו). בעברית «תן לי שבוע» ⇒ PROMISE + מועד. עכשיו אותה תוצאה באנגלית.
"""
from datetime import date

import pytest

from app.conversation import EN_TIME_REQUEST_TAG_999, NEGATED_REFUSAL_TAG_998, Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,day", [
    ("give me a week", date(2026, 11, 15)),
    ("Give me a week.", date(2026, 11, 15)),
    ("give me another week", date(2026, 11, 15)),
    ("can you give me a week?", date(2026, 11, 15)),
    ("I need a week", date(2026, 11, 15)),
    ("I need one more week", date(2026, 11, 15)),
    ("I need another week to pay", date(2026, 11, 15)),
    ("give me a week and I'll pay", date(2026, 11, 15)),
    ("I need two more weeks", date(2026, 11, 22)),
    ("give me 2 weeks", date(2026, 11, 22)),
    ("give me a day", date(2026, 11, 9)),
    ("give me a couple of days", date(2026, 11, 10)),
    ("give me a couple more days", date(2026, 11, 10)),
    ("give me until Friday", date(2026, 11, 13)),
    ("give me till Friday", date(2026, 11, 13)),
    ("please give me until Friday", date(2026, 11, 13)),
    ("I need until Friday", date(2026, 11, 13)),
    ("Give me until tomorrow!", date(2026, 11, 9)),
    ("Could you please give us until next week?", date(2026, 11, 15)),
    ("can I have until the 20th", date(2026, 11, 20)),
])
def test_en_time_request_is_a_dated_promise(text, day):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (d.intent, d.tags)
    assert d.promise_date == day
    assert d.stop is Stop.PAUSE
    assert EN_TIME_REQUEST_TAG_999 in d.tags
    assert text[:20] in d.owner_summary   # הכרטיס מציג את ההודעה המקורית, לא את הצורה הקנונית


@pytest.mark.parametrize("text", ["give me a few days", "I just need a few more days"])
def test_vague_span_is_a_promise_without_date(text):
    d = _d(text)   # כמו «תן לי כמה ימים»
    assert d.intent is Intent.PROMISE and d.promise_date is None and "vague_date" in d.tags
    assert EN_TIME_REQUEST_TAG_999 in d.tags


def test_month_is_clamped_like_hebrew():
    d, he = _d("give me a month"), _d("תן לי חודש")
    assert d.intent is Intent.PROMISE and "promise_over_limit" in d.tags
    assert d.promise_date == he.promise_date


@pytest.mark.parametrize("text,he", [("give me a week", "תן לי שבוע"), ("give me until Friday", "תן לי עד יום שישי"),
                                     ("give me until tomorrow", "תנו לי עד מחר")])
def test_parity_with_hebrew(text, he):
    a, b = _d(text), _d(he)
    assert (a.intent, a.promise_date, a.stop) == (b.intent, b.promise_date, b.stop)


@pytest.mark.parametrize("text,day", [
    ("I'd never refuse to pay, just give me a week", date(2026, 11, 15)),
    ("I never said I won't pay, give me until Friday", date(2026, 11, 13)),
    ("listen, I didn't say I won't pay, I need two more weeks", date(2026, 11, 22)),
])
def test_critic816_leftovers_now_keep_the_date(text, day):
    d = _d(text)
    assert d.intent is Intent.PROMISE and d.promise_date == day
    assert NEGATED_REFUSAL_TAG_998 in d.tags and EN_TIME_REQUEST_TAG_999 in d.tags


@pytest.mark.parametrize("text,intent", [
    ("give me a week, the invoice is wrong", Intent.DISPUTE),
    ("give me until my lawyer calls", Intent.LEGAL),
    ("give me a week or I'll sue", Intent.LEGAL),
    ("give me a week. stop texting me", Intent.OPT_OUT),
    ("give me a break", Intent.UNKNOWN),
    ("give me time", Intent.UNKNOWN),
    ("don't give me a week", Intent.UNKNOWN),
    ("I gave you a week", Intent.UNKNOWN),
    ("give me a week to think about it", Intent.UNKNOWN),
    ("I need a week off", Intent.UNKNOWN),
    ("give me until Friday or I cancel", Intent.UNKNOWN),
    ("give me until I get paid", Intent.UNKNOWN),
    ("she needs a week", Intent.UNKNOWN),
    ("give him a week", Intent.UNKNOWN),
])
def test_not_touched(text, intent):
    d = _d(text)
    assert d.intent is intent, (d.intent, d.tags)
    assert EN_TIME_REQUEST_TAG_999 not in d.tags


@pytest.mark.parametrize("text", ["I need more time", "I'll pay in a week", "I'll pay by Friday", "תן לי שבוע",
                                  "אני צריך שבוע"])
def test_existing_paths_unchanged(text):
    assert EN_TIME_REQUEST_TAG_999 not in _d(text).tags
