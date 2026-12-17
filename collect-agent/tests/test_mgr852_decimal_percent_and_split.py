"""מנהל 852 (מבקר 638 · IIIIIIIIIIIIIII): אחוז עשרוני וחלוקת אחוזים בטענת תשלום. חוב 1,200 ₪.
(א) «שילמתי 99.9%» נקרא 99.90 ₪ חלקי, «100.5%» ⇒ 100.50 ₪. עכשיו אחוז עשרוני הוא אחוז.
(ב) «שילמתי 50% בביט ו-50% במזומן» / «60% ו-40%» ⇒ partial על תשלום מלא. עכשיו האחוזים מסתכמים.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", ["שילמתי 99.9%", "שילמתי 99,9%", "שילמתי 99.9 אחוז", "שילמתי 0.5%", "paid 12.5%"])
def test_decimal_percent_is_partial_without_amount(text):
    d = _d(text)
    assert d.paid_agorot is None
    assert {"partial", "percent_claim"} <= set(d.tags)
    assert "₪)" not in d.reply.split("חלק")[-1][:30]


def test_decimal_percent_card_estimate():
    s = _d("שילמתי 99.9%").owner_summary
    assert "99.9%" in s and "1,198" in s


@pytest.mark.parametrize("text", ["שילמתי 100.5%", "שילמתי 150.25%"])
def test_decimal_over_hundred_is_overpaid(text):
    d = _d(text)
    assert d.paid_agorot is None and "overpaid_claim" in d.tags and "partial" not in d.tags


def test_zero_point_zero_is_zero_percent():
    assert "zero_percent_claim" in _d("שילמתי 0.0%").tags


@pytest.mark.parametrize("text", [
    "שילמתי 50% בביט ו-50% במזומן", "שילמתי 60% ו-40%", "שילמתי 50% ועוד 50%", "שילמתי 50% + 50%",
    "שילמתי 30% בביט, 30% בהעברה ו-40% במזומן", "שילמתי 50 אחוז בביט ו-50 אחוז במזומן",
    "paid 50% by bit and 50% in cash", "שילמתי 49.5% ו-50.5%"])
def test_percent_split_summing_to_100_is_full(text):
    d = _d(text)
    assert "partial" not in d.tags and "percent_claim" not in d.tags and "overpaid_claim" not in d.tags
    assert "percent_split" in d.tags and d.paid_agorot is None


def test_percent_split_below_100_is_partial_with_sum():
    d = _d("שילמתי 30% בביט ו-40% במזומן")
    assert {"partial", "percent_claim", "percent_split"} <= set(d.tags) and "70%" in d.owner_summary


def test_percent_split_above_100_is_overpaid():
    d = _d("שילמתי 60% ו-60%")
    assert "overpaid_claim" in d.tags and "120%" in d.owner_summary


@pytest.mark.parametrize("text", [
    "שילמתי 50% ו-50% אשלם מחר", "שילמתי 50% ו-50% נשארו", "שילמתי 50% ועוד 50% בשבוע הבא",
    "שילמתי 50%, 50% עוד לא שילמתי", "paid 50% and 50% later", "שילמתי 50% ו-50% הנחה", "שילמתי 50%. 50% אחר כך"])
def test_split_not_summed_when_rest_is_future_or_other(text):
    d = _d(text)
    assert "percent_split" not in d.tags and "partial" in d.tags


@pytest.mark.parametrize("text,tag", [("שילמתי 50%", "percent_claim"), ("שילמתי 110%", "overpaid_claim"),
                                      ("שילמתי 0%", "zero_percent_claim"), ("שילמתי 50% הנחה", "percent_not_amount")])
def test_unchanged_850_851(text, tag):
    assert tag in _d(text).tags


@pytest.mark.parametrize("text,paid", [("שילמתי 1200", 120000), ("שילמתי 99.90", 9990), ("שילמתי 600 שזה 50%", 60000)])
def test_plain_amounts_unchanged(text, paid):
    assert _d(text).paid_agorot == paid
