"""מנהל 1026 (מבקר 839 · CCCCCCCCCCCCCCCCCCCCCCC): הבטחה באחוזים היא הבטחה חלקית עם סכום.

היה: «אשלם 50% מחר» ⇒ PROMISE בלי partial_promise — בעל העסק קרא «התחייב/ה לשלם עד 9.11» כאילו כל ה-1,200 ₪.
עכשיו: partial_promise + הסכום (אחוז מהיתרה, מעוגל למטה לאגורה) + «לברר מתי תשולם היתרה».
ננעל שלא השתנה: 100% / 0% / מעל 100%, אחוז של הנחה / ריבית, היסוס, שאלה, שני אחוזים, אחוז + «השאר».
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,amt,label", [
    ("אשלם 50% מחר", 60000, "50%"),
    ("אשלם חמישים אחוז מחר", 60000, "50%"),
    ("אשלם 25% ביום שישי", 30000, "25%"),
    ("אשלם 10 אחוז מחר", 12000, "10%"),
    ("אשלם 50 אחוז מהחוב מחר", 60000, "50%"),
    ("נעביר לכם רק 40 אחוז ביום ראשון", 48000, "40%"),
    ("אשלם מחר 33.3%", 39960, "33.3%"),
    ("I'll pay 50% tomorrow", 60000, "50%"),
    ("I'll pay 25 percent on Friday", 30000, "25%"),
])
def test_percent_promise_is_partial_with_amount(text, amt, label):
    d = _d(text)
    assert d.intent == Intent.PROMISE
    assert "partial_promise" in d.tags, d.tags
    assert d.promised_agorot == amt
    assert f"({label} מתוך 1,200 ₪" in d.owner_summary, d.owner_summary
    assert "נשארת פתוחה" in d.owner_summary
    assert "לברר מתי תשולם היתרה" in d.owner_actions


def test_rounds_down_to_agora():
    d = _d("אשלם 33% מחר", total=100001)
    assert d.promised_agorot == 33000  # 330.0033 ₪ ⇒ 330.00 ₪


@pytest.mark.parametrize("text", [
    "אשלם 100% מחר",
    "אשלם מאה אחוז מחר",
    "אשלם 0% מחר",
    "אשלם 150% מחר",
    "אשלם 50% הנחה מחר",
    "אשלם 50% מהריבית מחר",
    "I'll pay 10% of the interest tomorrow",
    "אולי אשלם 50% מחר",
    "אשלם 50% מחר?",
    "אשלם מחר אבל רק אם תתנו 10% הנחה",
    # «אשלם 50% מחר ו-50% ביום שישי» עבר למנהל 1027 (שארית 1026 (ב)): partial + rest_promised — tests/test_mgr1027_*
    # הוצא: מבקר 843 (גבי מנוע 26.12) — שני חלקים שאינם מכסים ⇒ partial + התשלום השני בכרטיס
    # (נבדק ב-test_engine_843_s19_leftovers)
    "אשלם 50% מחר וחצי אחר כך",
])
def test_not_touched(text):
    d = _d(text)
    assert "partial_promise" not in d.tags, d.tags
    assert d.promised_agorot is None


def test_explicit_amount_unchanged():
    d = _d("אשלם 600 מחר")
    assert d.promised_agorot == 60000 and "(חלק מתוך 1,200 ₪" in d.owner_summary


def test_fraction_unchanged():
    d = _d("אשלם רבע מחר")
    assert d.promised_agorot == 30000 and "(רבע מתוך 1,200 ₪" in d.owner_summary


def test_paid_percent_unchanged():
    d = _d("שילמתי 50%")
    assert d.intent == Intent.PAID_CLAIM and "percent_claim" in d.tags


def test_customer_reply_same_as_plain_promise():
    assert _d("אשלם 50% מחר").reply == _d("אשלם מחר").reply
