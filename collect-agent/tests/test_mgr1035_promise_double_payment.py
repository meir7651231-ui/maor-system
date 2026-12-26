"""מנהל 1035 · מבקר 847 🟠: «אשלם … בתשלום כפול» היא הבטחה, לא מחלוקת.

היה: 🔴 «חולק/ת על החוב. התזכורות הושהו» — «תשלום כפול» נתפס בכללי החיוב הכפול, והמועד (מחר) אבד.
עכשיו: ההודעה נקראת בלי «כפול», ואם יצאה הבטחה / בקשת פריסה ⇒ אותה החלטה + תג `promise_double_payment` + הערה בכרטיס.
הבקרות נועלות שחיוב כפול אמיתי, שלילה, שאלה, תנאי ומחלוקת נוספת נשארים DISPUTE.
"""
from datetime import date

import pytest

from app.conversation import PROMISE_DOUBLE_PAYMENT_TAG_1035, Intent, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,when", [
    ("אשלם מחר בתשלום כפול", date(2026, 11, 9)),
    ("אשלם מחר תשלום כפול", date(2026, 11, 9)),
    ("נשלם מחר בתשלום כפול", date(2026, 11, 9)),
    ("אעביר מחר בתשלום כפול", date(2026, 11, 9)),
    ("אשלם מחר בתשלום כפול, תודה", date(2026, 11, 9)),
    ("אני אשלם ביום שישי בתשלום כפול", date(2026, 11, 13)),
    ("אשלם בתשלום כפול", None),
])
def test_promise_keeps_date(text, when):
    d = _d(text)
    assert d.intent is Intent.PROMISE and not d.secondary, (d.intent, d.secondary)
    assert d.promise_date == when
    assert PROMISE_DOUBLE_PAYMENT_TAG_1035 in d.tags
    assert "חולק/ת" not in d.owner_summary and "🔴" not in d.owner_summary
    assert text in d.owner_summary                       # ההודעה המקורית, לא הנוסח המקוצר
    assert "זו לא טענה לחיוב כפול" in d.owner_summary


def test_partial_amount_survives():
    d = _d("אשלם מחר 600 בתשלום כפול")
    assert d.intent is Intent.PROMISE and d.promise_date == date(2026, 11, 9)
    assert "partial_promise" in d.tags and PROMISE_DOUBLE_PAYMENT_TAG_1035 in d.tags
    assert "600 ₪" in d.owner_summary


@pytest.mark.parametrize("text", ["אשלם בתשלומים כפולים", "אשלם בשני תשלומים כפולים"])
def test_plural_is_plan_request(text):
    d = _d(text)
    assert d.intent is Intent.PLAN_REQUEST and Intent.DISPUTE not in d.secondary
    assert PROMISE_DOUBLE_PAYMENT_TAG_1035 in d.tags and text in d.owner_summary


def test_two_installments_draft():
    assert "2 תשלומים" in _d("אשלם בשני תשלומים כפולים").owner_summary


@pytest.mark.parametrize("text", [
    "חייבו אותי בתשלום כפול",
    "יש לי תשלום כפול",
    "קיבלתי חיוב כפול",
    "לא אשלם בתשלום כפול",
    "שילמתי בתשלום כפול",
    "אשלם בתשלום כפול?",
    "אשלם מחר, אבל חייבתם אותי בתשלום כפול",
    "אשלם בתשלום כפול כי חייבתם אותי",
    "אשלם בתשלום כפול אם תחזירו לי",
    "אשלם מחר בתשלום כפול. התקלקל לי המוצר",
])
def test_controls_stay_dispute(text):
    d = _d(text)
    assert d.intent is Intent.DISPUTE, (text, d.intent)
    assert PROMISE_DOUBLE_PAYMENT_TAG_1035 not in d.tags


@pytest.mark.parametrize("text", ["אשלם כפול מחר", "אשלם את התשלום הכפול מחר", "אשלם מחר", "אשלם בשני תשלומים"])
def test_neighbours_unchanged(text):
    d = _d(text)
    assert d.intent in (Intent.PROMISE, Intent.PLAN_REQUEST)
    assert PROMISE_DOUBLE_PAYMENT_TAG_1035 not in d.tags


def test_over_balance_multiplier_still_flagged():
    assert "promise_over_balance" in _d("אשלם כפול מחר").tags
