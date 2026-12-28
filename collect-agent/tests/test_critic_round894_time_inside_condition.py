"""מבקר 894 · gggggggggggggggggggggggg 🟠: מילת-זמן בתוך התנאי («אם תתקשרו אליי מחר אשלם») ⇒ «התחייב/ה» בלי תנאי.

תיקון 892 (f2bbab56): «אם תתקשרו אליי אשלם מחר» / «I will pay on Thursday if you call me» ⇒ conditional_promise עם
המועד (תקין); «אם תתקשרו אליי בבוקר אשלם» ⇒ conditional (תקין). אבל כשמילת-הזמן שייכת לתנאי עצמו: «אם תתקשרו אליי
מחר אשלם» / «אם תתקשרו אליי היום אשלם» / «if you call me tomorrow I will pay» / «if you call me today I will pay
tomorrow» ⇒ PROMISE «התחייב/ה לשלם עד…» בלי תנאי — הזמן של השיחה נקרא כמועד-תשלום מוחלט והתנאי נבלע.
בקרות: «אם תתקשרו אליי אשלם מחר» ⇒ conditional; «אם תתקשרו אליי בבוקר אשלם» ⇒ conditional.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

CASES = ["אם תתקשרו אליי מחר אשלם", "אם תתקשרו אליי היום אשלם", "if you call me tomorrow I will pay",
         "if you call me today I will pay tomorrow"]


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _cond(d):
    return any(t.startswith("conditional") for t in d.tags)


@pytest.mark.xfail(strict=True, reason="gggggggggggggggggggggggg: «אם תתקשרו אליי מחר אשלם» ⇒ התנאי נעלם")
@pytest.mark.parametrize("text", CASES)
def test_time_inside_condition(text):
    d = _d(text)
    assert _cond(d), (d.intent, d.tags, d.promise_date)


@pytest.mark.parametrize("text", ["אם תתקשרו אליי אשלם מחר", "אם תתקשרו אליי בבוקר אשלם"])
def test_control(text):
    assert _cond(_d(text))
