"""מנהל 851 (מבקר 637 · HHHHHHHHHHHHHHH): שלושה קצוות של תיקון האחוזים (850). חוב 1,200 ₪.
(א) אחוז של הנחה / ריבית / מע״מ / עמלה צמוד לפועל התשלום («שילמתי 50% הנחה») — ממוסך, אינו שקלים ואינו חלק מהחוב;
    הכרטיס מציין אותו (percent_not_amount).
(ב) «שילמתי 0%» / «אפס אחוז» — לא טענת תשלום: בלי תשובה, בלי השהיה, כרטיס לבעל העסק (zero_percent_claim).
(ג) מעל 100% — overpaid_claim בלי להמציא סכום.
"""
import pytest

from app.conversation import PERCENT_OTHER_TAG, ZERO_PERCENT_TAG, Intent, Stop, _percent_claim_850, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,quote", [
    ("שילמתי 50% הנחה", "50% הנחה"),
    ("שילמתי 17% מעמ", "17% מעמ"),
    ("שילמתי 10 אחוז ריבית", "10 אחוז ריבית"),
    ("I paid 20% discount", "20% discount"),
])
def test_percent_of_something_else_is_not_shekels(text, quote):
    d = _d(text)
    assert d.paid_agorot is None and "partial" not in d.tags and "percent_claim" not in d.tags
    assert PERCENT_OTHER_TAG in d.tags and f"«{quote}»" in d.owner_summary
    assert "50 ₪" not in (d.reply or "") and "₪)" not in (d.reply or "")


def test_mask_hides_the_discount_percent():
    pct, frac, masked = _percent_claim_850("שילמתי 50% הנחה")
    assert (pct, frac) == (None, False) and "50" not in masked and len(masked) == len("שילמתי 50% הנחה")


@pytest.mark.parametrize("text", ["שילמתי 0%", "שילמתי 0 אחוז", "שילמתי אפס אחוז", "paid 0%", "I paid 0 percent"])
def test_zero_percent_is_not_a_payment_claim(text):
    d = _d(text)
    assert d.intent == Intent.UNKNOWN and Intent.PAID_CLAIM not in d.secondary
    assert d.reply is None and d.stop == Stop.NONE and d.pause_until is None and d.paid_agorot is None
    assert ZERO_PERCENT_TAG in d.tags and "0%" in d.owner_summary and "לא הושהו" in d.owner_summary


def test_zero_percent_with_promise_keeps_the_promise():
    d = _d("שילמתי 0% אבל אשלם מחר")
    assert d.intent == Intent.PROMISE and ZERO_PERCENT_TAG in d.tags and "עצרנו את התזכורות" not in (d.reply or "")


@pytest.mark.parametrize("text,pct", [("שילמתי 110%", 110), ("שילמתי 200%", 200), ("שילמתי 120 אחוז", 120),
                                      ("paid 150 percent", 150)])
def test_over_hundred_percent_flags_owner_without_amount(text, pct):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and "overpaid_claim" in d.tags and "partial" not in d.tags
    assert d.paid_agorot is None and f"{pct}% מהחוב הפתוח" in d.owner_summary and d.owner_summary.startswith("⚠️")
    assert any("כמה התקבל בפועל" in a for a in d.owner_actions)


@pytest.mark.parametrize("text,paid,tags", [
    ("שילמתי 50%", None, ("partial", "percent_claim")),
    ("שילמתי 100%", None, ()),
    ("שילמתי מאה אחוז", None, ()),
    ("שילמתי 1%", None, ("partial", "percent_claim")),
    # מנהל 888 (מבקר 669): שתי השורות הבאות נעלו «הנחה ⇒ כרטיס תשלום רגיל» — זה הממצא עצמו. האחוז עדיין אינו סכום
    # ששולם (851); נוסף אות ההנחה לבעל העסק, ובטענה «מלאה» הסכום שהועבר לא ידוע.
    ("שילמתי 1200 עם 10% הנחה", None, ("discount_claim",)),
    ("שילמתי 600 אחרי 50% הנחה", 60000, ("partial", "discount_claim")),
    ("שילמתי 1300", 130000, ("overpaid_claim",)),
])
def test_unchanged(text, paid, tags):
    d = _d(text)
    assert (d.paid_agorot, d.tags) == (paid, tags)


def test_discount_received_is_still_not_a_payment():
    assert _d("קיבלתי 20% הנחה").intent != Intent.PAID_CLAIM


def test_end_to_end_zero_percent_does_not_pause(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 0%")
    assert svc.db.one("SELECT COUNT(*) AS n FROM drafts WHERE body LIKE '%עצרנו את התזכורות%'")["n"] == 0
