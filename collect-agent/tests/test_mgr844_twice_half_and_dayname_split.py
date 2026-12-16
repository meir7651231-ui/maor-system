"""מנהל 844 (מבקר 630 AAAAAAAAAAAAAAA 🟠). חוב 1,200 ₪.
(א) «שילמתי פעמיים 600» ⇒ היה overpaid_claim + כרטיס «שילם/ה פעמיים» על תשלום מלא; עכשיו כרטיס רגיל, כמו «600 פעמיים».
(ב) «שילמתי 600 ביום ראשון ו-600 ביום שני» ⇒ היה partial 600 והלקוח קיבל «חלק מהסכום»; עכשיו מסוכם.
יום בשבוע דו-משמעי (עבר / עתיד) — עם סימן עתיד הקריאה נשארת כמו קודם (ננעל כאן).
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["שילמתי פעמיים 600", "שילמתי כבר פעמיים 600", "I paid twice 600"])
def test_twice_times_half_is_plain_full_payment(text):
    d = _d(text)
    assert d.paid_agorot == 120000
    assert "overpaid_claim" not in d.tags and "partial" not in d.tags
    assert "ששילם/ה פעמיים" not in d.owner_summary and "⚠️" not in d.owner_summary


@pytest.mark.parametrize("text,agorot,tag", [
    ("שילמתי פעמיים", None, "overpaid_claim"),          # בלי סכום — האות של 842 נשמר
    ("שילמתי בטעות פעמיים", None, "overpaid_claim"),
    ("שילמתי פעמיים 1200", 240000, "overpaid_claim"),   # מעל החוב — האות של 839
    ("שילמתי פעמיים 300", 60000, "partial"),            # מתחת לחוב — חלקי
])
def test_twice_controls(text, agorot, tag):
    d = _d(text)
    assert d.paid_agorot == agorot and tag in d.tags


@pytest.mark.parametrize("text,agorot", [
    ("שילמתי 600 ביום ראשון ו-600 ביום שני", 120000),
    ("שילמתי 600 ₪ ביום שלישי ו-600 ₪ ביום חמישי", 120000),
    ("העברתי 600 בראשון ו-600 בשני", 120000),
    ("שילמתי 600 אתמול ו-600 ביום שני", 120000),
    ("שילמתי 600 ביום ראשון שעבר ו-600 ביום שני", 120000),
    ("I paid 600 on Sunday and 600 on Monday", 120000),
])
def test_dayname_split_is_full(text, agorot):
    d = _d(text)
    assert d.paid_agorot == agorot
    assert "partial" not in d.tags and "overpaid_claim" not in d.tags


def test_dayname_split_below_debt_is_partial_with_sum():
    d = _d("שילמתי 300 ביום ראשון ו-300 ביום שני")
    assert d.paid_agorot == 60000 and "partial" in d.tags


def test_dayname_split_above_debt_is_flagged():
    d = _d("שילמתי 1200 ביום ראשון ו-1200 ביום שני")
    assert d.paid_agorot == 240000 and "overpaid_claim" in d.tags


@pytest.mark.parametrize("text,agorot", [
    ("שילמתי 600 ביום ראשון ו-600 ביום שני הבא", 60000),
    ("שילמתי 600 ביום ראשון ו-600 ביום שני אשלם", 60000),
    ("שילמתי 600 ביום ראשון ו-600 אשלם ביום שני", 60000),
    ("שילמתי 600 ביום ראשון ונשאר 600 ביום שני", 60000),
    ("שילמתי 300, אשלם 600 ביום ראשון ו-600 ביום שני", 30000),
    ("I paid 600 on Sunday and 600 on Monday next week", 60000),
    ("שילמתי 600 ביום 5 ו-600 ביום 6", 60000),            # יום בחודש — לא יום בשבוע
])
def test_future_or_ambiguous_stays_partial(text, agorot):
    d = _d(text)
    assert d.paid_agorot == agorot and "partial" in d.tags


def test_end_to_end_dayname_split_customer_reply(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 ביום ראשון ו-600 ביום שני")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
