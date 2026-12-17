"""מנהל 846 (מבקר 632 CCCCCCCCCCCCCCC 🟠). חוב 1,200 ₪.
844 סיכם «X … ו-Y …» רק לימים / «אתמול-היום». חלוקה לפי אמצעי תשלום, שעה, תאריך או עבר יחסי נשארה partial 600,
והלקוח קיבל «חלק מהסכום» על תשלום מלא. עכשיו שני סכומים שכל אחד מלווה במאפיין כזה מסוכמים.
סימן עתיד / יתרה / צ'ק דחוי ⇒ הקריאה נשארת כמו קודם (ננעל כאן).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי 600 בביט ו-600 בהעברה",
    "שילמתי 600 במזומן ו-600 בצ'ק",
    "שילמתי 600 ₪ בביט ו-600 ₪ באשראי",
    "שילמתי 600 בביט, ו-600 במזומן",
    "שילמתי 600 בביט ו-600 בהעברה, תודה",
    "שילמתי 600 בבוקר ו-600 בערב",
    "שילמתי 600 ב-1.12 ו-600 ב-1.1",
    "שילמתי 600 לפני שבוע ו-600 היום",
    "שילמתי 600 אתמול בביט ו-600 היום בהעברה",
    "I paid 600 by bit and 600 in cash",
    "I paid 600 two weeks ago and 600 today",
])
def test_qualified_split_is_full(text):
    d = _d(text)
    assert d.paid_agorot == 120000
    assert "partial" not in d.tags and "overpaid_claim" not in d.tags


def test_split_below_debt_is_partial_with_sum():
    d = _d("שילמתי 300 בביט ו-300 במזומן")
    assert d.paid_agorot == 60000 and "partial" in d.tags


def test_split_above_debt_is_flagged():
    d = _d("שילמתי 1200 בביט ו-1200 בהעברה")
    assert d.paid_agorot == 240000 and "overpaid_claim" in d.tags


@pytest.mark.parametrize("text", [
    "שילמתי 600 בביט ו-600 בהעברה מחר",
    "שילמתי 600 בביט ו-600 בהעברה בשבוע הבא",
    "שילמתי 600 בביט ו-600 בהעברה אשלם מחר",
    "שילמתי 600 בביט ו-600 בהעברה עוד לא",
    "שילמתי 600 בביט ו-600 אשלם במזומן",
    "שילמתי 600 בביט ונשאר 600 במזומן",
    "שילמתי 600 בביט ו-600 במזומן נשאר",
    "שילמתי 600 במזומן ו-600 בצ'ק דחוי",       # צ'ק דחוי אינו כסף שהתקבל
    "שילמתי 600 במזומן ו-600 בצ'קים",
    "שילמתי 600 במזומן ו-2 צ'קים",
    "שילמתי 600 בביט ו-5 במזומן",
    "שילמתי 600 ב-1.12 ו-600 ב-1.1 אשלם",
    "שילמתי 600 ב-1 ו-600 ב-15",              # יום בחודש בלי חודש — דו-משמעי (842 ב)
    "שילמתי 600 בביט",
    "I paid 600 by bit and 600 in cash tomorrow",
])
def test_future_or_ambiguous_stays_partial(text):
    d = _d(text)
    assert d.paid_agorot == 60000 and "partial" in d.tags


@pytest.mark.parametrize("text", ["אשלם 600 בביט ו-600 בהעברה", "נשאר 600 בביט ו-600 בהעברה"])
def test_not_a_paid_claim(text):
    assert _d(text).paid_agorot is None


def test_end_to_end_customer_reply(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 במזומן ו-600 בצ'ק")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
