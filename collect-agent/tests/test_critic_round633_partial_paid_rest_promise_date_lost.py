"""מבקר 633 (DDDDDDDDDDDDDDD 🟡): תשלום חלקי + הבטחה ליתרה עם מועד — המועד נבלע.
חוב 1,200 ₪. «שילמתי 600 ואשלם 600 מחר», «שילמתי 600, את היתרה אשלם מחר», «שילמתי 600 ואת השאר אשלם
ב-20.11», «I paid 600 and will pay the rest tomorrow» ⇒ PAID_CLAIM partial + secondary PROMISE, אבל
promise_date=None, ההשהיה = ברירת-מחדל 15.11 (שבוע), וכרטיס הבעלים «טוען/ת ששילם/ה חלק (600 ₪)… לבדוק ולעדכן
יתרה» (המועד רק בציטוט ההודעה) —
בלי מילה על המועד שהלקוח התחייב אליו. «אשלם 600 מחר» לבד ⇒ promise_date 9.11 (תקין).
שונה מ-595 (פיצול *הבטחה* בלי תשלום). בקרות: «אשלם מחר» ⇒ 2026-11-09; «שילמתי 600» ⇒ partial.
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CASES = [
    ("שילמתי 600 ואשלם 600 מחר", "2026-11-09"),
    ("שילמתי 600, את היתרה אשלם מחר", "2026-11-09"),
    ("שילמתי 600 ואת השאר אשלם ב-20.11", "2026-11-20"),
    ("I paid 600 and will pay the rest tomorrow", "2026-11-09"),
]


def _card(summary):
    return (summary or "").split("ההודעה:")[0]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDD: מועד היתרה לא נרשם ולא מופיע בכרטיס")
@pytest.mark.parametrize("text,date", CASES)
def test_rest_promise_date_kept(text, date):
    d = _d(text)
    short = date[8:].lstrip("0") + "." + date[5:7].lstrip("0")
    assert str(d.promise_date) == date or short in _card(d.owner_summary), (
        d.promise_date, d.pause_until, d.owner_summary)


def test_control_plain_promise():
    assert str(_d("אשלם מחר").promise_date) == "2026-11-09"


def test_control_partial_detected():
    d = _d("שילמתי 600 ואשלם 600 מחר")
    assert d.intent == Intent.PAID_CLAIM and "partial" in d.tags and Intent.PROMISE in d.secondary


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDD: מקצה לקצה — הכרטיס בלי המועד שהובטח")
def test_end_to_end_card_mentions_date(svc):
    svc.sync()
    svc.inbound("sms", "050-1234567", "שילמתי 600 ואת השאר אשלם ב-20.11")
    assert "20.11" in _card(svc.db.one("SELECT owner_summary FROM drafts LIMIT 1")["owner_summary"])
