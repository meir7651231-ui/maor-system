"""מנהל 850 (מבקר 636 GGGGGGGGGGGGGGG): אחוז ושבר בטענת תשלום.
הבאג: חוב 1,200 ₪, «שילמתי 100%» ⇒ partial 100 ₪ (הלקוח קיבל «חלק מהסכום (100 ₪)»); «50%» ⇒ 50 ₪;
«שילמתי שליש / רבע / 3/4» ⇒ בלי partial וכרטיס «שילם/ה 1,200 ₪».
עכשיו: אחוז צמוד לפועל התשלום אינו סכום — 100% ⇒ טענת תשלום מלאה (paid=None); 1–99% ⇒ חלקי בלי סכום ללקוח,
אומדן רק בכרטיס (תג percent_claim); שבר ⇒ חלקי כמו «חצי».
תאריך («ב-3/4», «3/4/26»), «רבע שעה», ואחוז שאינו צמוד לפועל — ללא שינוי.
"""
import pytest

from app.conversation import PERCENT_CLAIM_TAG, _percent_claim_850, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text", [
    "שילמתי 100%", "שילמתי 100 אחוז", "שילמתי מאה אחוז", "שילמתי כבר 100% מהסכום",
    "I paid 100% of it", "I already paid 100 percent",
])
def test_hundred_percent_is_full(text):
    d = _d(text)
    assert d.paid_agorot is None and "partial" not in d.tags and PERCENT_CLAIM_TAG not in d.tags
    assert "חלק מהסכום" not in d.reply and "1,200 ₪" in d.owner_summary


@pytest.mark.parametrize("text,pct,est", [
    ("שילמתי 50%", 50, "600 ₪"), ("שילמתי 75%", 75, "900 ₪"), ("שילמתי 50 אחוז מהחוב", 50, "600 ₪"),
    ("שילמתי חמישים אחוז", 50, "600 ₪"), ("שילמתי כבר כ-30%", 30, "360 ₪"), ("paid 50%", 50, "600 ₪"),
    ("I paid about 25 percent", 25, "300 ₪"),
])
def test_percent_is_partial_without_invented_amount(text, pct, est):
    d = _d(text)
    assert d.paid_agorot is None and "partial" in d.tags and PERCENT_CLAIM_TAG in d.tags
    assert "₪" not in d.reply                      # ללקוח לא נאמר סכום שהוא לא נקב בו
    assert f"{pct}%" in d.owner_summary and est in d.owner_summary


def test_percent_estimate_follows_the_debt():
    assert "כ-250 ₪" in _d("שילמתי 50%", total=50000).owner_summary


@pytest.mark.parametrize("text", [
    "שילמתי שליש", "שילמתי רבע", "שילמתי 3/4", "שילמתי 1/3", "שילמתי שני שליש", "שילמתי שלושה רבעים",
    "העברתי את השליש הראשון", "paid a third", "I paid three quarters", "I paid two thirds",
])
def test_fraction_is_partial(text):
    d = _d(text)
    assert "partial" in d.tags and d.paid_agorot is None and PERCENT_CLAIM_TAG not in d.tags
    assert "חלק מתוך 1,200 ₪" in d.owner_summary


@pytest.mark.parametrize("text", ["שילמתי ב-3/4", "שילמתי 3/4/26", "שילמתי לפני רבע שעה", "שילמתי רבע שעה אחרי ההודעה"])
def test_date_and_duration_are_not_fractions(text):
    d = _d(text)
    assert "partial" not in d.tags and d.paid_agorot is None


@pytest.mark.parametrize("text,paid,tags", [
    ("שילמתי 1200, 100% בטוח", 120000, ()),          # אחוז שאינו צמוד לפועל — ודאות, לא סכום
    ("שילמתי 600 שזה 50%", 60000, ("partial",)),     # הסכום המפורש קובע
    ("שילמתי 100", 10000, ("partial",)),             # בלי אחוז — 100 ₪, כמו קודם
    ("שילמתי 1200", 120000, ()),
    ("שילמתי חצי", None, ("partial",)),
])
def test_unchanged(text, paid, tags):
    d = _d(text)
    assert (d.paid_agorot, d.tags) == (paid, tags)


def test_discount_percent_is_not_a_claimed_share():
    assert _percent_claim_850("שילמתי 50% הנחה")[0] is None
    assert PERCENT_CLAIM_TAG not in _d("שילמתי 50% הנחה").tags


def test_over_100_percent_does_not_invent_amount():
    d = _d("שילמתי 120%")
    assert d.paid_agorot is None and "partial" not in d.tags


def test_mask_keeps_length_and_hides_number():
    pct, frac, masked = _percent_claim_850("שילמתי 50% אתמול")
    assert (pct, frac) == (50, False) and len(masked) == len("שילמתי 50% אתמול") and "50" not in masked


def test_end_to_end_partial_percent(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 50%")
    body = svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
    assert "חלק מהסכום" in body and "50 ₪" not in body
