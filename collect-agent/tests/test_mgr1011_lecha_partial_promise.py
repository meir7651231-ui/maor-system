"""מנהל 1011 · מבקר 826 🟠 נסגר: הבטחה חלקית עם נמען / מועד בין הפועל לסכום ⇒ partial_promise.

היה: «אשלח לך מחר 300» / «אעביר לך מחר 300» / «אשלם מחר 300» ⇒ PROMISE בלי partial_promise — בעל העסק קרא
«התחייב/ה לשלם עד…» וציפה לכל 1,200 ₪. עכשיו הכרטיס נוקב «300 ₪ (חלק מתוך 1,200 ₪; היתרה 900 ₪ נשארת פתוחה)».
"""
import pytest

from app.conversation import Intent, _promised_amount_760, respond
from evals.harness import build_ctx


def _d(text, total=120000):
    return respond(text, build_ctx({"total": total, "name": "דנה כהן"}))


PARTIAL = [
    ("אשלח לך מחר 300", 300), ("אשלח לך את ה-300 ביום שישי", 300), ("אעביר לך מחר 300", 300),
    ("אשלם לך מחר 300", 300), ("אשלם מחר 300", 300), ("אשלם לך 300 ש\"ח ביום ראשון", 300),
    ("נעביר לכם השבוע 400", 400), ("אשלם לך ביום שישי 500 שקל", 500), ("אעביר לך היום רק 250", 250),
    ("אשלם לך מחר 300 והיתרה בשבוע הבא", 300), ("אשלם מחרתיים 1,000", 1000),
]


@pytest.mark.parametrize("text,amt", PARTIAL)
def test_partial_tagged_with_amount(text, amt):
    d = _d(text)
    assert d.intent == Intent.PROMISE, (d.intent, d.tags)
    assert "partial_promise" in d.tags, d.tags
    assert _promised_amount_760(text.translate(str.maketrans("ךםןףץ", "כמנפצ"))) == amt * 100


def test_owner_card_names_amount_and_remainder():
    d = _d("אשלח לך מחר 300")
    card = getattr(d, "owner_summary", None) or getattr(d, "summary", "")
    assert "300 ₪ (חלק מתוך 1,200 ₪; היתרה 900 ₪ נשארת פתוחה)" in card


# ננעל שלא השתנה: סכום מלא, תאריך, שעה, אחוז, מטבע אחר, פריסה חודשית, שלילה
NOT_PARTIAL = [
    "אשלח לך מחר 1200", "אשלם לך מחר 1200", "אשלם לך ביום שישי 13", "אשלם לך מחר ב-15:00",
    "אעביר לך מחר 500 דולר", "אשלם לך מחר 300 בחודש", "לא אשלם לך מחר 300",
    "אשלם לך מחר", "אשלם לך ביום שישי 13.11", "אשלם מחר 13/11",
]


@pytest.mark.parametrize("text", NOT_PARTIAL)
def test_not_partial(text):
    assert "partial_promise" not in _d(text).tags


def test_refusal_stays_dispute():
    assert _d("לא אשלם לך מחר 300").intent == Intent.DISPUTE


def test_day_number_after_weekday_is_not_amount():
    assert _promised_amount_760("אשלמ לכ ביומ שישי 13") is None
    assert _promised_amount_760("אשלמ לכ מחר 15") is None


def test_no_recipient_no_timing_left_to_760():
    # בלי נמען ובלי מועד — המסלול הישן של 760, ללא שינוי
    assert _promised_amount_760("אשלמ 300") == 30000
    assert _promised_amount_760("אשלח 300") is None


def test_percent_after_lecha_is_share_of_debt_1026():
    # מנהל 1026 (מבקר 839): «אשלם לך מחר 50%» — חצי מהיתרה, לא 50 ₪ ולא «הכול»
    d = _d("אשלם לך מחר 50%")
    assert "partial_promise" in d.tags and d.promised_agorot == 60000
