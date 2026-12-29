"""מנהל 1063 (מבקר 872 🔴): «לא אשלם <אמצעי / חלקיות>, אשלם … <מועד>» ⇒ הבטחה עם מועד, לא «חולק/ת על החוב».

הפסוקית שנשללה חייבת להיות כולה אמצעי תשלום / חלקיות (רשימה סגורה), וההמשך — פועל תשלום בגוף ראשון, בלי שלילה /
ספק / תנאי / שאלה, שנקרא לבדו כהבטחה **עם מועד**. כל השאר נשאר כמו שהיה (נעול כאן).
"""
from datetime import date

import pytest

from app.conversation import Intent, Stop, respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


PROMISES = [
    ("לא אשלם באשראי, אשלם מחר בהעברה", date(2026, 11, 9)),
    ("לא אשלם בצ'ק, אשלם מחר במזומן", date(2026, 11, 9)),
    ("לא אשלם רק חלק, אשלם הכל מחר", date(2026, 11, 9)),
    ("לא אשלם חצי, אשלם הכל מחר", date(2026, 11, 9)),
    ("לא אשלם רק 300, אשלם הכל מחר", date(2026, 11, 9)),
    ("לא אשלם בתשלומים, אשלם הכל מחר", date(2026, 11, 9)),
    ("לא אשלם בחלקים, אשלם הכל מחר", date(2026, 11, 9)),
    ("אני לא אשלם חלקי, אשלם הכל ביום שלישי", date(2026, 11, 10)),
    ("לא אשלם באשראי אבל אשלם מחר בהעברה", date(2026, 11, 9)),
    ("I won't pay by card, I'll pay tomorrow by transfer", date(2026, 11, 9)),
    ("I won't pay just part, I'll pay it all tomorrow", date(2026, 11, 9)),
]


@pytest.mark.parametrize("text,when", PROMISES)
def test_manner_refusal_then_promise(text, when):
    d = _d(text)
    assert d.intent == Intent.PROMISE and d.promise_date == when, (d.intent, d.promise_date, d.tags)
    assert "partial_promise" not in d.tags
    assert "חולק" not in (d.owner_summary or "")
    assert text[:30] in (d.owner_summary or "")   # הציטוט לבעל העסק — במילים של הלקוח, כולל האופן שנשלל


@pytest.mark.parametrize("text", ["לא אשלם הכל בבת אחת, אשלם 300 מחר", "לא אשלם באשראי, אשלם מחר 300"])
def test_rest_with_amount_stays_partial(text):
    d = _d(text)
    assert d.intent == Intent.PROMISE and d.promise_date == date(2026, 11, 9)
    assert "partial_promise" in d.tags and d.promised_agorot == 30000


@pytest.mark.parametrize("text", [
    # «לא אשלם באשראי» לבדו: מנהל 1107 (מבקר 906) — דחיית אמצעי, לא מחלוקת (tests/test_mgr1107_refuse_online_only.py)
    "לא אשלם כלום",
    "לא אשלם באשראי, אשלם בהעברה",              # המשך בלי מועד
    "לא אשלם באשראי, אשלם מחר אם יהיה לי",      # תנאי
    "לא אשלם באשראי, אולי אשלם מחר",            # ספק
    "לא אשלם באשראי, לא אשלם בכלל",             # שלילה בהמשך
    "לא אשלם בתשלומים, אשלם מחר?",              # שאלה
    "לא אשלם לכם, אשלם מחר",                    # הפסוקית שנשללה אינה אופן
    "לא אשלם את זה, אשלם מחר",
])
def test_stays_dispute(text):
    d = _d(text)
    assert d.intent == Intent.DISPUTE and d.promise_date is None


def test_legal_in_rest_still_wins():
    d = _d("לא אשלם בצ'ק, אשלם לעורך דין שלי מחר")
    assert d.intent == Intent.LEGAL and d.stop is not Stop.NONE
