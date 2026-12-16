"""מבקר 628 (YYYYYYYYYYYYYY 🟠, תקיפת 839/625): תשלום כפול ותשלום בכמה חלקים לא נספרים.
חוב 1,200 ₪.
(א) תשלום כפול בלי סכום כפול מפורש: «שילמתי פעמיים», «שילמתי בטעות פעמיים», «שילמתי כפול», «שילמתי פעמיים 1200»,
«I paid twice» ⇒ PAID_CLAIM בלי תג, סיכום «טוען/ת ששילם/ה 1,200 ₪» — בקשת החזר על תשלום כפול נבלעת כתשלום רגיל.
באנגלית «I paid 1200 twice» ⇒ 2,400 + overpaid_claim (תקין).
(ב) כמה סכומים עם «ו-»: «שילמתי 600 ו-600» ⇒ partial 600, והלקוח מקבל «רשמנו שהעברתם חלק מהסכום (600 ₪)» על תשלום
מלא; «שילמתי 1200 ₪ ו-1200 ₪» / «שילמתי 1200 ואז עוד 1200» ⇒ 1,200 בלי תג. «1200 ועוד 50 עמלה» כן נסכם ל-1,250.
בקרות: «שילמתי 1200» בלי תג; «I paid 1200 twice» ⇒ overpaid_claim; «חויבתי פעמיים» ⇒ DISPUTE (מבקר 100).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TWICE = ["שילמתי פעמיים", "שילמתי בטעות פעמיים", "שילמתי כפול", "שילמתי פעמיים 1200", "I paid twice"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYY: תשלום כפול ⇒ בלי תג, «1,200 ₪» בסיכום")
@pytest.mark.parametrize("text", TWICE)
def test_double_payment_flagged(text):
    d = _d(text)
    assert d.intent == Intent.PAID_CLAIM and d.tags and set(d.tags) - {"en_free_text"}, (d.tags, d.owner_summary)


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYY: «600 ו-600» ⇒ partial 600")
def test_split_payment_summed_full():
    d = _d("שילמתי 600 ו-600")
    assert "partial" not in d.tags and d.paid_agorot == 120000, (d.tags, d.paid_agorot)


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYY: «1200 ו-1200» ⇒ 1,200 בלי תג")
@pytest.mark.parametrize("text", ["שילמתי 1200 ₪ ו-1200 ₪", "שילמתי 1200 ואז עוד 1200"])
def test_split_overpayment_summed(text):
    d = _d(text)
    assert "overpaid_claim" in d.tags and "2,400" in d.owner_summary, (d.tags, d.owner_summary)


def test_control_exact_payment():
    assert _d("שילמתי 1200").tags == ()


def test_control_english_twice_with_amount():
    assert "overpaid_claim" in _d("I paid 1200 twice").tags


def test_control_double_charge_dispute():
    assert _d("חויבתי פעמיים").intent == Intent.DISPUTE


@pytest.mark.xfail(strict=True, reason="YYYYYYYYYYYYYY: מקצה לקצה — הלקוח מקבל «חלק מהסכום (600 ₪)»")
def test_end_to_end_split_reply(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 ו-600")
    assert "חלק מהסכום" not in svc.db.one("SELECT body FROM drafts LIMIT 1")["body"]
