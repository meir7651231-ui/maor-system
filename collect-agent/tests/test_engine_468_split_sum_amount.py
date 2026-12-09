"""גבי מנוע · מבקר 468 DDDDDDDDD (תוקן במנהל 717; כאן כיסוי נוסף):
«העברתי 600+600» / «600 ועוד 600» / «I paid 600+600» נרשמו כ-600 ₪ (חלקי)
על חוב 1,200 ₪ — המחובר השני נבלע. עכשיו שרשרת חיבור מפורשת (+ / ועוד / plus) במטבע החוב ⇒ הסכום.
שמירה: מטבע זר בשרשרת, «+972…» (טלפון), «ועוד 3 תשלומים», «נשאר» ⇒ כמו קודם."""
from datetime import date

import pytest

from app.conversation import Context, OpenInvoice, OwnerPolicy, respond

CTX = Context(today=date(2026, 12, 7), business="סטודיו נוגה", customer_name="דנה לוי",
              payment_link="https://pay.example/x", policy=OwnerPolicy(approval_mode="safe_auto"),
              invoices=(OpenInvoice("1001", 120000, "ILS", date(2026, 11, 20)),))


@pytest.mark.parametrize("text,want", [
    ("העברתי 600+600", 120000), ("שילמתי 600 ועוד 600", 120000), ("I paid 600+600", 120000),
    ("שילמתי 600 ₪ + 600 ₪", 120000), ("שילמתי ₪600+₪600", 120000), ("שילמתי 600 שקל ועוד 600 שקל", 120000),
    ("I paid 400 plus 300", 70000), ("העברתי 300+300+600", 120000), ("העברתי 1,000+200", 120000),
])
def test_explicit_sum_chain_is_summed(text, want):
    d = respond(text, CTX)
    assert d.paid_agorot == want
    assert "(600 ₪)" not in (d.reply or "")


@pytest.mark.parametrize("text,want", [
    ("שילמתי 600", 60000), ("שילמתי 600 +972501234567", 60000), ("שילמתי 300 דולר + 500 שקל", 50000),
    ("שילמתי 600 ועוד 3 תשלומים", 60000), ("שילמתי 600 ועוד 600 נשאר", 60000),
])
def test_non_chains_unchanged(text, want):
    assert respond(text, CTX).paid_agorot == want
