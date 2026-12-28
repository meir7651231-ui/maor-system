"""מנהל 1062 (QA54 D1 / D2 · שארית מבקר 867 🟠): סכום אחרי המועד ⇒ הבטחה חלקית, לא התחייבות על כל החוב.

הבאג: «אשלם בתחילת השבוע הבא 300 ש"ח» / «I'll pay tomorrow evening 400» ⇒ PROMISE בלי partial_promise — בעל העסק קרא
«התחייב/ה לשלם עד…» כאילו יגיעו כל 1,200 ₪, והתזכורות הושהו על 300. הקוראים של 760 / 1011 דרשו שהסכום יבוא מיד אחרי
הפועל או אחרי מועד מרשימה סגורה; «בתחילת / באמצע השבוע», «בסוף החודש», «ביום ראשון הבא» ובאנגלית כל מועד — לא היו בה.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


PARTIAL = [
    ('אשלם בתחילת השבוע הבא 300 ש"ח', 30000),       # QA54 D1
    ("אשלם בתחילת השבוע הבא 300", 30000),
    ("אשלם בתחילת השבוע 300", 30000),
    ('אשלם באמצע השבוע 300 ש"ח', 30000),
    ("אשלם בסוף החודש 300", 30000),
    ('אשלם בתחילת החודש הבא 300 ש"ח', 30000),
    ("אשלם ביום ראשון הבא 300", 30000),
    ("אעביר לכם בתחילת השבוע הבא 450 שקל", 45000),
    ("I'll pay tomorrow evening 400", 40000),          # QA54 D2
    ("I'll pay tomorrow 400", 40000),
    ("I'll pay tomorrow, 400", 40000),
    ("I'll pay tonight 400", 40000),
    ("I'll pay next week 400", 40000),
    ("I'll pay on Friday 400", 40000),
    ("I'll pay by Friday 400", 40000),
    ("I'll pay early next week 300", 30000),
    ("I'll pay at the beginning of next week 300 NIS", 30000),
    ("I will pay you tomorrow night 400 shekels", 40000),
    ("I'll pay tomorrow 50 NIS", 5000),
]


@pytest.mark.parametrize("text,agorot", PARTIAL)
def test_amount_after_when_is_partial(text, agorot):
    d = _d(text)
    assert d.intent.name == "PROMISE", d.intent
    assert "partial_promise" in d.tags, (d.tags, d.promise_date)
    assert d.promised_agorot == agorot
    assert "חלק מתוך 1,200" in d.owner_summary, d.owner_summary[:120]


# לא סכום: תאריך / שעה / שנה / כל החוב / בלי מספר — נשאר בלי partial (ההתנהגות הקודמת נעולה)
NOT_PARTIAL = [
    "אשלם בתחילת השבוע הבא",
    "אשלם בתחילת השבוע הבא 15",
    "אשלם ביום ראשון הבא 13",
    "אשלם בתחילת השבוע הבא 1200",
    "I'll pay tomorrow evening",
    "I'll pay tomorrow at 4",
    "I'll pay tomorrow 4pm",
    "I'll pay tomorrow 5",
    "I'll pay on Friday 13",
    "I'll pay on the 15th",
    "I'll pay sunday 2026",
    "I'll pay tomorrow 1200",
]


@pytest.mark.parametrize("text", NOT_PARTIAL)
def test_not_an_amount(text):
    d = _d(text)
    assert d.intent.name == "PROMISE", d.intent
    assert "partial_promise" not in d.tags and "promise_over_balance" not in d.tags, d.tags
    assert d.promised_agorot is None


MONTHLY = ["I'll pay tomorrow 400 a month", "I'll pay next week 400 per month", "אשלם בסוף החודש 300 בחודש"]


@pytest.mark.parametrize("text", MONTHLY)
def test_monthly_stays_plan_request(text):
    d = _d(text)
    assert d.intent.name == "PLAN_REQUEST" and "partial_promise" not in d.tags


@pytest.mark.parametrize("text", ["I'll pay tomorrow $400", "I'll pay tomorrow 400 dollars"])
def test_foreign_currency_not_partial(text):
    d = _d(text)
    assert "partial_promise" not in d.tags and "promise_foreign_currency" in d.tags and d.promised_agorot is None


def test_over_balance_after_when():
    d = _d("I'll pay tomorrow 2000")
    assert "promise_over_balance" in d.tags and "partial_promise" not in d.tags
