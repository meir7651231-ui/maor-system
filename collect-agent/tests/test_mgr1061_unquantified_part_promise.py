"""מנהל 1061 (מבקר 870 · hhhhhhhhhhhhhhhhhhhhhhh 🟠): הבטחה לחלק לא-מכומת.

«אשלם חלק מחר» / «מקדמה» / «את רוב הסכום» / «part of it» ⇒ היה «התחייב/ה לשלם עד 9.11» כאילו כל ה-1,200 ₪.
עכשיו: עדיין הבטחה עם אותו מועד והשהיה, אבל `partial_promise` + `partial_promise_unquantified`, והכרטיס אומר
«חלק מהחוב — הסכום לא צוין (מתוך 1,200 ₪)», בלי `promised_agorot` (אין סכום לבדוק מולו).
"""
from datetime import date

import pytest

from app.conversation import UNQUANTIFIED_PART_TAG_870, Intent, respond
from app.inbox import _CARD_TAGS
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


PART = [
    "אשלם חלק מחר", "אשלם חלק מהסכום מחר", "אשלם חלק מהחוב מחר", "אשלם מחר חלק", "אעביר לכם חלק מחר",
    "אשלם חלק קטן מחר", "אשלם מקדמה מחר", "אשלם את רוב הסכום מחר", "אשלם קצת מחר", "אשלם משהו מחר",
    "אשלם תשלום חלקי מחר", "נשלם חלק מחר", "I will pay part of it tomorrow", "I'll pay some of it tomorrow",
    "I'll pay most of it tomorrow", "I will pay a deposit tomorrow",
]


@pytest.mark.parametrize("text", PART)
def test_unquantified_part_is_partial_promise(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (d.intent, d.tags)
    assert "partial_promise" in d.tags and UNQUANTIFIED_PART_TAG_870 in d.tags, d.tags
    head = d.owner_summary.split("ההודעה")[0]
    assert "חלק מהחוב — הסכום לא צוין (מתוך 1,200 ₪)" in head, head
    assert "התחייב/ה לשלם עד" not in head, head
    assert d.promised_agorot is None
    assert d.promise_date == date(2026, 11, 9), d.promise_date
    assert d.pause_until is not None            # ההשהיה נשארת: הלקוח/ה כן התחייב/ה למועד
    assert any("כמה ישולם" in a for a in d.owner_actions), d.owner_actions


def test_rest_at_later_date_is_noted():
    d = _d("אשלם חלק היום והשאר בשבוע הבא")
    assert UNQUANTIFIED_PART_TAG_870 in d.tags
    assert "היתרה הובטחה למועד נוסף" in d.owner_summary.split("ההודעה")[0]


# לא חל: הבטחה מלאה, סכום / שבר מפורש (נשארים אצל 760 / 838 / 1017), «קצת מאוחר», «החלק שלי», «הכול … לא חלק», שאלה
NOT_PART = [
    "אשלם מחר", "אשלם מחר קצת מאוחר", "אשלם קצת מאוחר מחר", "אשלם משהו כמו מחר בצהריים", "אשלם את החלק שלי מחר",
    "אשלם הכול מחר, לא חלק", "אשלם חלק מחר?", "אשלם מחר בחלק הראשון של היום", "I'll pay tomorrow",
    "I will pay everything tomorrow, not part of it",
]


@pytest.mark.parametrize("text", NOT_PART)
def test_not_flagged(text):
    assert UNQUANTIFIED_PART_TAG_870 not in _d(text).tags


@pytest.mark.parametrize("text,amount", [("אשלם חצי מחר", 60000), ("אשלם רבע מחר", 30000), ("אשלם 300 מחר", 30000)])
def test_quantified_part_keeps_amount(text, amount):
    d = _d(text)
    assert "partial_promise" in d.tags and UNQUANTIFIED_PART_TAG_870 not in d.tags
    assert d.promised_agorot == amount


def test_hedged_part_stays_hedged():
    """«אולי אשלם חלק מחר» ⇒ מנהל 1060: לא הבטחה בכלל — ובלי תגי החלקי."""
    d = _d("אולי אשלם חלק מחר")
    assert d.intent is Intent.UNKNOWN and "hedged_promise" in d.tags
    assert "partial_promise" not in d.tags and UNQUANTIFIED_PART_TAG_870 not in d.tags


def test_tag_reaches_owner_card():
    assert UNQUANTIFIED_PART_TAG_870 in _CARD_TAGS
