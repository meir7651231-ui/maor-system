"""מנהל 843 (מבקר 629 ZZZZZZZZZZZZZZ 🟡): אגורות שנאמרו במילים אחרי הסכום.

לפני התיקון, על חוב של 1,200 ₪:
- «שילמתי 1200 ו-50 אגורות» ⇒ 1,200 בלי אות (תשלום-יתר נעלם); «1199 ו-50 אגורות» ⇒ 1,199.
- «שילמתי 1200 ועוד 50 אגורות» / «1200 + 50 אגורות» ⇒ 1,250 ₪ — האגורות נספרו כשקלים.
- «שילמתי 2 אלף ו-50 אגורות» ⇒ 2,050 ₪; «שילמתי 50 אגורות» ⇒ 50 ₪.
עכשיו: זנב אגורות (1–99) מתווסף כאגורות, ומספר שאחריו «אגורות» לא נספר כשקלים.
"""
import pytest

from app.conversation import extract_paid_amount, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,paid", [
    ("שילמתי 1200 ו-50 אגורות", 120050),
    ("שילמתי 1200 ו50 אגורות", 120050),
    ("שילמתי 1200 ו 50 אגורות", 120050),
    ("שילמתי 1,200 שקל ו-50 אגורות", 120050),
    ("שילמתי 1200 ש\"ח ו 50 אג'", 120050),
    ("שילמתי 1200 ₪ ו-50 אג", 120050),
    ("שילמתי 1200 ו-5 אגורות", 120005),
    ("שילמתי 1200 ו-1 אגורה", 120001),
    ("שילמתי 1200 וחמישים אגורות", 120050),
    ("שילמתי אלף מאתיים שקל וחמישים אגורות", 120050),
    ("שילמתי 1200 ועוד 50 אגורות", 120050),
    ("שילמתי 1200 + 50 אגורות", 120050),
    ("שילמתי 600 ו-600 ו-50 אגורות", 120050),
    ("I paid 1200 and 50 agorot", 120050),
    ("I paid 1200 shekels and 50 agorot", 120050),
    ("I paid 1200 and fifty agorot", 120050),
])
def test_agorot_tail_counts_as_agorot_and_flags_overpayment(text, paid):
    d = _d(text)
    assert d.paid_agorot == paid and "overpaid_claim" in d.tags, (d.paid_agorot, d.tags)


@pytest.mark.parametrize("text,paid", [
    ("שילמתי 1199 ו-50 אגורות", 119950),
    ("שילמתי 1199 שקלים וחמישים אגורות", 119950),
    ("שילמתי 1199 ועוד 50 אגורות", 119950),
    ("שילמתי 600 ו-99 אגורות", 60099),
])
def test_agorot_tail_on_partial_payment(text, paid):
    d = _d(text)
    assert d.paid_agorot == paid and "partial" in d.tags, (d.paid_agorot, d.tags)


@pytest.mark.parametrize("text,paid", [
    ("שילמתי 2 אלף ו-50 אגורות", 200050),      # היה 2,050 ₪
    ("שילמתי 2 אלף וחמישים אגורות", 200050),
])
def test_agorot_after_thousand_multiplier(text, paid):
    assert _d(text, total=200000).paid_agorot == paid


def test_lone_agorot_amount_is_not_shekels():
    d = _d("שילמתי 50 אגורות")   # היה 50 ₪
    assert d.paid_agorot == 50 and "partial" in d.tags
    assert extract_paid_amount("i paid 50 agorot") == 50


# --- מה שבמכוון לא משתנה ---

@pytest.mark.parametrize("text,paid", [
    ("שילמתי 1199 ו-50 אגורות נשארו", 119900),        # האגורות = יתרה
    ("שילמתי 1199 ו-50 אגורות אשלם מחר", 119900),
    ("שילמתי 1199 ועוד 50 אגורות נשארו", 119900),     # גם לא 1,249 ₪
    ("שילמתי 1200.50 ו-50 אגורות", 120050),           # כבר יש אגורות בסכום — לא מוסיפים פעמיים
    ("שילמתי 1200 ו-1000 אגורות", 120000),            # מעל 999 — לא מנחשים (מנהל 845: עד 999 נספר)
    ("שילמתי 1200, ו-50 אגורות אשלם מחר", 120000),
    ("שילמתי 1200 ו-50 שקל", 125000),                 # מחובר בשקלים — כמו 842
    ("שילמתי 1200 ו-50", 125000),
    ("שילמתי 600 ו-600", 120000),
    ("שילמתי 2 אלף ו-500", 250000),                   # מנהל 530
    ("שילמתי 1200", 120000),
    ("שילמתי 1200.50", 120050),
])
def test_unchanged_readings(text, paid):
    assert _d(text).paid_agorot == paid


def test_agorot_tail_ignored_on_foreign_currency_debt():
    # חוב דולרי: «אגורות» אינן חלק מהמטבע — הקריאה נשארת הסכום השלם
    assert extract_paid_amount("שילמתי 1200 ו-50 אגורות", "USD") == 120000


def test_owner_card_shows_agorot_end_to_end(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 1200 ועוד 50 אגורות")
    summary = svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"]
    assert "1,200.5" in summary and "1,250" not in summary
