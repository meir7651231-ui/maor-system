"""מנהל 1009 (מבקר 824 · MMMMMMMMMMMMMMMMMMMMMM 🟠): «אשלח» + סכום / אמצעי תשלום + מועד ⇒ הבטחה עם מועד.

היה: «אשלח לך מחר 1200» / «אשלח 300 בביט מחר» / «אשלח לך בביט ביום שישי» ⇒ UNKNOWN — בלי מועד, בלי מעקב, התזכורות
ממשיכות מול מי שהתחייב/ה. «אעביר לך מחר 1200» / «אשלח לך את הכסף מחר» כבר היו הבטחה. עכשיו: אותה החלטה כמו «אעביר».
ננעל גם מה שלא משתנה: מסמך, שלילה, שאלה, תנאי, מספר שאינו סכום, סכום + שם עצם אחר, ובלי מועד.
"""
import pytest

from app.conversation import WILL_SEND_AMOUNT_TAG_1009, Intent, Stop, respond
from evals.harness import build_ctx

PROMISES = [
    ("אשלח לך מחר 1200", "2026-11-09"),
    ("אשלח לך 1200 מחר", "2026-11-09"),
    ("אשלח 300 בביט מחר", "2026-11-09"),
    ("אשלח לך בביט ביום שישי", "2026-11-13"),
    ("אשלח לך את ה-1200 ביום שישי", "2026-11-13"),
    ("נשלח לכם 1,200 ₪ ביום ראשון", "2026-11-15"),
    ("אני אשלח בפייבוקס מחר", "2026-11-09"),
    ("היי, אשלח לך מחר 500 שקל", "2026-11-09"),
    ("אשלח בהעברה בנקאית עד יום חמישי", "2026-11-12"),
    ('אשלח לך 50 ש"ח מחר', "2026-11-09"),
    ("מחר אשלח 1200", "2026-11-09"),
    ("מחר אשלח לך 1200", "2026-11-09"),
    ("ביום שישי אשלח לך בביט", "2026-11-13"),
]

UNCHANGED_UNKNOWN = [
    "אשלח לך מחר את המסמך",
    # «אשלח לך 1200» / «אשלח לך בביט» (בלי מועד) הוצאו מכאן: הכרעת ראש-הצוות 25.12 (שארית 1009 א) — PROMISE בלי מועד,
    # כמו «אעביר לך 1200». נבדק ב-tests/test_engine_827_s15_1009a.py.
    "לא אשלח לך מחר 1200",
    "אשלח לך מחר 1200?",
    "אשלח לך מחר 1200 אם תתקנו את החשבונית",
    "אשלח בביט את האסמכתא מחר",
    "אשלח לך מחר 1200 מסמכים",
    "אשלח לך מחר 1200 חולצות",
    "אשלח לך ב-15",
    "אשלח לך ב-2027",
    "אשלח לך מחר ב-1200",
    "אשלח לך מחר 0501234567",
    "אשלח לך מחר 1200 אבל זה לא הכל",
    "אשלח מחר 50%",
    "מחר אשלח לך את המסמך",
    "מחר לא אשלח 1200",
    "מחר אשלח 1200?",
]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize(("text", "want"), PROMISES)
def test_will_send_amount_is_promise_with_date(text, want):
    d = _d(text)
    assert d.intent is Intent.PROMISE, (d.intent, d.tags)
    assert str(d.promise_date) == want
    assert d.stop is Stop.PAUSE
    assert WILL_SEND_AMOUNT_TAG_1009 in d.tags
    # בעל העסק רואה את הציטוט המקורי («אשלח»), לא את הנוסח הפנימי («אעביר»)
    assert "אעביר" not in (d.owner_summary or "") and "נעביר" not in (d.owner_summary or "")


@pytest.mark.parametrize("text", UNCHANGED_UNKNOWN)
def test_not_a_promise_stays_unknown(text):
    d = _d(text)
    assert d.intent is Intent.UNKNOWN, (d.intent, d.tags)
    assert d.promise_date is None and d.stop is Stop.NONE


def test_partial_amount_keeps_partial_promise():
    d = _d("אשלח 300 בביט מחר")
    assert "partial_promise" in d.tags and "300" in (d.owner_summary or "")


def test_sensitive_still_wins():
    d = _d("אשלח לך מחר 1200, אני בבית חולים")
    assert d.intent is not Intent.PROMISE and "sensitive" in d.tags


def test_opt_out_still_wins():
    d = _d("אשלח לך מחר 1200 ותפסיקו לשלוח לי הודעות")
    assert d.intent is Intent.OPT_OUT and d.stop is Stop.PERMANENT


def test_lawyer_still_wins():
    assert _d("אשלח את עורך הדין שלי מחר עם 1200").intent is Intent.LEGAL


@pytest.mark.parametrize("text", ["אעביר לך מחר 1200", "אשלח לך את הכסף מחר"])
def test_existing_promises_not_retagged(text):
    d = _d(text)
    assert str(d.promise_date) == "2026-11-09" and WILL_SEND_AMOUNT_TAG_1009 not in d.tags
