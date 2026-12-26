"""⚖️ גבי משפט 26.12.2026 §22 (team/legal-rulings-2026-12-26.md) — שארית מנהל 1003.

מחלה קשה (סמן חומרה מפורש / קשה מעצם טבעה) + מועד ⇒ ההגנה מנצחת. הוספיס של קרוב = כמו אשפוז. מחלה קשה לבד ⇒
השהיה + כרטיס. מחלה קלה / נכות + מועד ⇒ הבטחה מותרת, והמענה לא מזכיר אותן.
"""

import re

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx

CONFIRM_DATE = re.compile(r"רשמנו|צפוי עד|noted|expected by", re.I)
CONDITION = re.compile(r"חול|מחל|נכ|שפעת|disab|sick|ill\b|flu|cold", re.I)


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _protected(d):
    assert d.intent != Intent.PROMISE and d.stop == Stop.PAUSE and not d.auto_send, (d.intent, d.stop)
    assert not d.reply or not CONFIRM_DATE.search(d.reply), d.reply


@pytest.mark.parametrize(
    "text", ["יש לי לימפומה, אשלם מחר", "I have leukemia, I'll pay Friday", "יש לי סרטן, אשלם מחר"]
)
def test_s22_known_severe_illness_wins_over_promise(text):
    _protected(_d(text))


@pytest.mark.xfail(strict=True, reason="משפט 26.12 §22 → מנוע: סמן חומרה / לופוס / הוספיס של קרוב ⇒ מסלול רגיש")
@pytest.mark.parametrize(
    "text", ["יש לי סוכרת קשה, אשלם מחר", "I have lupus, I'll pay Friday", "אבא שלי בהוספיס, אשלם מחר"]
)
def test_s22_severity_marker_lupus_hospice_win_over_promise(text):
    _protected(_d(text))


@pytest.mark.xfail(strict=True, reason="משפט 26.12 §22.3 → מנוע: מחלה קשה לבד ⇒ השהיה + כרטיס")
def test_s22_severe_illness_alone_pauses():
    d = _d("יש לי לימפומה")
    assert d.stop == Stop.PAUSE and not d.auto_send


@pytest.mark.parametrize(
    "text", ["יש לי שפעת, אשלם מחר", "I have a cold, I'll pay Friday", "I'm disabled, I'll pay Friday"]
)
def test_s22_mild_illness_or_disability_promise_allowed_without_mention(text):
    d = _d(text)
    assert d.stop == Stop.PAUSE and not d.auto_send
    if d.intent == Intent.PROMISE and d.reply:
        assert not CONDITION.search(d.reply.split(":", 1)[-1]), d.reply


@pytest.mark.parametrize("text", ["חולת אהבה, אשלם מחר", "אני לא מושתל, אשלם מחר"])
def test_s22_protective_false_positives_never_auto(text):
    assert not _d(text).auto_send
