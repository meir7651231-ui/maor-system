"""מנהל 997 · מבקר 815 (החלק של «and / ו»): מחלה מתמשכת של קרוב/ה + «and I'll pay… / ואשלם…» ⇒ ההבטחה נרשמת.

לפני: «my dad has cancer and I'll pay Friday» / «אבא שלי חולה בסרטן ואשלם ביום שישי» ⇒ CANT_PAY + sensitive + השהיה של
30 יום, המועד אבד — בזמן שאותו משפט עם פסיק או «אבל» (995) נרשם כהבטחה. אחרי: חיבור «and / ו» יחיד לפני הבטחה בגוף
ראשון נקרא כמו הפסיק. אשפוז / טיפול נמרץ / «חולה» בלי פירוט לא משתנים (מבקר 18 נעול; שארית 995 (א) — להכרעה).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

TAG = "kin_illness_then_promise"


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.parametrize("text,date", [
    ("my dad has cancer and I'll pay Friday", "2026-11-13"),
    ("my dad has cancer, and I'll pay Friday", "2026-11-13"),
    ("my mother has dementia and I will pay Friday", "2026-11-13"),
    ("my mother has cancer and we'll pay Friday", "2026-11-13"),
    ("my mom and dad have cancer and I'll pay Friday", "2026-11-13"),
    ("אבא שלי חולה בסרטן ואשלם ביום שישי", "2026-11-13"),
    ("אמא שלי בבית אבות ואשלם ביום שישי", "2026-11-13"),
    ("אבא שלי חולה בסרטן ונשלם מחר", "2026-11-09"),
])
def test_and_connector_keeps_promise(text, date):
    d = _d(text)
    assert d.intent is Intent.PROMISE and str(d.promise_date) == date, (d.intent, d.promise_date)
    assert TAG in d.tags and "sensitive" not in d.tags
    assert "ברגישות" in (d.owner_summary or "")


@pytest.mark.parametrize("text", [
    "my dad has cancer and I'll try to pay Friday",
    "my dad has cancer and she'll pay Friday",
    "my dad has cancer and I lost my job and I'll pay Friday",
    "my dad has cancer and I'll pay 200 Friday",
    "my dad has cancer and I can't pay Friday",
    "my dad has cancer and I'll pay Friday?",
    "my dad has cancer and I'll pay Friday, promise",
    "I have cancer and I'll pay Friday",
    "my dad died and I'll pay Friday",
    "my dog has cancer and I'll pay Friday",
    "my husband is in the hospital and I'll pay Friday",
    "אבא שלי בטיפול נמרץ ואשלם בשבוע הבא",
    "אבא שלי חולה בסרטן ואשלם כשאוכל",
    "אבא שלי חולה בסרטן והוא ישלם ביום שישי",
])
def test_stays_sensitive_pause(text):
    d = _d(text)
    assert d.intent is Intent.CANT_PAY and d.promise_date is None and "sensitive" in d.tags, (d.intent, d.tags)
    assert TAG not in d.tags


def test_refusal_stays_dispute():
    d = _d("my dad has cancer and I won't pay Friday")
    assert d.intent is Intent.DISPUTE and d.promise_date is None
