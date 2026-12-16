"""מנהל 842 (מבקר 628 YYYYYYYYYYYYYY 🟠): תשלום כפול בלי סכום כפול מפורש ותשלום בכמה חלקים עם «ו-» / «and».
חוב 1,200 ₪. לפני: «שילמתי פעמיים» ⇒ כרטיס זהה לתשלום רגיל; «שילמתי 600 ו-600» ⇒ partial 600 והלקוח קיבל
«רשמנו שהעברתם חלק מהסכום»; «1200 ואז עוד 1200» ⇒ 1,200 בלי אות."""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי פעמיים", "שילמתי בטעות פעמיים", "שילמתי כפול", "שילמתי כבר פעמיים", "שילמתי את החשבונית פעמיים",
    "העברתי לכם פעמיים", "I paid twice", "I paid it twice by mistake", "I already paid two times"])
def test_double_payment_without_amount_is_flagged(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "overpaid_claim" in d.tags and "partial" not in d.tags
    assert "פעמיים" in d.owner_summary and "1,200" in d.owner_summary and d.paid_agorot is None
    assert any("כמה התקבל בפועל" in a for a in d.owner_actions)


@pytest.mark.parametrize("text", ["שילמתי פעמיים 1200", "שילמתי 1200 פעמיים", "I paid twice 1200", "I paid 1200 twice"])
def test_twice_with_amount_is_doubled(text):
    d = _d(text)
    assert d.paid_agorot == 240000 and "overpaid_claim" in d.tags and "2,400" in d.owner_summary


@pytest.mark.parametrize("text", [
    "שילמתי 600 ו-600", "שילמתי 600 ו600", "שילמתי 600 ו 600", "שילמתי 600 וגם 600", "שילמתי 600 ואז עוד 600",
    "שילמתי 600 ו-600.", "שילמתי 600 ו-600 בביט", "שילמתי 600 ₪ ו-600 ₪", "שילמתי 400 ו-400 ו-400",
    "העברתי 300 ו-300 ו-600 אתמול", "I paid 600 and 600", "I paid 600 and then 600", "I paid 600 and 600 by bit"])
def test_split_payment_is_summed_to_full(text):
    d = _d(text)
    assert d.paid_agorot == 120000 and "partial" not in d.tags and "overpaid_claim" not in d.tags
    assert "חלק מהסכום" not in d.reply


@pytest.mark.parametrize("text", ["שילמתי 1200 ₪ ו-1200 ₪", "שילמתי 1200 ואז עוד 1200", "שילמתי 1200 ושוב 1200"])
def test_split_overpayment(text):
    d = _d(text)
    assert d.paid_agorot == 240000 and "overpaid_claim" in d.tags


@pytest.mark.parametrize("text,paid", [
    ("שילמתי 600 ונשאר 600", 60000), ("שילמתי 600 ו-600 נשאר", 60000), ("שילמתי 600 ו-600 אשלם מחר", 60000),
    ("שילמתי 600 ו-600 בשבוע הבא", 60000), ("שילמתי 600, ו-600 אשלם מחר", 60000), ("שילמתי 600 ו-600 עוד לא", 60000),
    ("שילמתי 500 ו-2 צ'קים", 50000), ("שילמתי 600 ו-3 תשלומים נשארו", 60000), ("שילמתי 600 ו-15", 60000),
    ("שילמתי 600 ו-0521234567", 60000), ("I paid 600 and 600 tomorrow", 60000),
    ("I paid 600 and 2 more are coming", 60000)])
def test_weak_connector_not_summed_when_tail_is_not_past_payment(text, paid):
    d = _d(text)
    assert d.paid_agorot == paid and "partial" in d.tags


def test_controls_unchanged():
    assert _d("שילמתי 1200").tags == ()
    assert _d("שילמתי").tags == ()
    assert _d("חויבתי פעמיים").intent == Intent.DISPUTE
    assert _d("אני לא אשלם פעמיים").intent != Intent.PAID_CLAIM
    assert _d("לא שילמתי פעמיים").intent != Intent.PAID_CLAIM
    assert _d("שילמתי 1200 ועוד 50 עמלה").paid_agorot == 125000
    assert "partial" in _d("שילמתי חצי פעמיים").tags
