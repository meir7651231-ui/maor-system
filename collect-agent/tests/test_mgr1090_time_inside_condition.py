"""מנהל 1090 (מבקר 894 · gggggggggggggggggggggggg 🟠): מילת-זמן בתוך התנאי ⇒ הבטחה מותנית, לא «התחייב/ה לשלם עד…».

היה: «אם תתקשרו אליי מחר אשלם» / «if you call me tomorrow I will pay» ⇒ PROMISE עם מועד, התזכורות הושהו, והתנאי נבלע —
זמן השיחה נקרא כמועד-תשלום מוחלט. עכשיו: הבטחה מותנית (הבעלים מכריע), התנאי כפי שנכתב בכרטיס, בלי מועד מאושר.
«if you call me today I will pay tomorrow» ⇒ מותנית, והמועד שבכרטיס הוא זה שצמוד לפועל התשלום (מחר).
"""
import pytest

from app.conversation import Intent, respond
from evals.harness import build_ctx

CTX = {"total": 120000, "name": "דנה כהן"}


def _d(text):
    return respond(text, build_ctx(CTX))


CRITIC = ["אם תתקשרו אליי מחר אשלם", "אם תתקשרו אליי היום אשלם", "if you call me tomorrow I will pay",
          "if you call me today I will pay tomorrow"]
MORE = ["אם תתקשרו אליי ביום ראשון אשלם", "if you call me this evening I will pay", "אשלם אם תתקשרו אליי מחר",
        "I will pay if you call me tomorrow", "I will pay when you call me tomorrow", "אם תתקשרו אליי היום אשלם מחר"]


@pytest.mark.parametrize("text", CRITIC + MORE)
def test_time_inside_condition_is_conditional(text):
    d = _d(text)
    assert d.intent is Intent.PROMISE and "conditional_promise" in d.tags, (d.intent, d.tags, d.promise_date)
    assert d.promise_date is None                       # שום מועד לא אושר אוטומטית
    assert "התחייב/ה" not in d.owner_summary and "בתנאי" in d.owner_summary and text in d.owner_summary


@pytest.mark.parametrize("text,cond", [("אם תתקשרו אליי מחר אשלם", "«אם תתקשרו אליי מחר»"),
                                       ("if you call me tomorrow I will pay", "«if you call me tomorrow»")])
def test_condition_shown_as_written_without_date(text, cond):
    s = _d(text).owner_summary
    assert cond in s and "לשלם עד" not in s


@pytest.mark.parametrize("text", ["if you call me today I will pay tomorrow", "אם תתקשרו אליי היום אשלם מחר"])
def test_two_times_card_shows_the_payment_date(text):
    want = _d("אשלם מחר").promise_date
    assert f"לשלם עד {want.strftime('%d/%m/%Y')}" in _d(text).owner_summary


# ── בקרות (תיקון 892 / 1085 / 1087) ──
@pytest.mark.parametrize("text", ["אם תתקשרו אליי אשלם מחר", "אם תתקשרו אליי בבוקר אשלם",
                                  "I will pay on Thursday if you call me"])
def test_control_still_conditional(text):
    assert "conditional_promise" in _d(text).tags


# ── לא חל: ארכה עם «עד», נימוס, קישור, הבטחה רגילה עם הערת-אגב ──
@pytest.mark.parametrize("text", ["אם תתנו לי עד יום ראשון אשלם", "if you give me until friday I will pay",
                                  "אם תרצו מחר אשלם", "אשלם מחר, אם יש שאלות תתקשרו אליי",
                                  "אם תשלחו לי קישור מחר אשלם", "אשלם מחר"])
def test_not_touched(text):
    assert not any(t.startswith("conditional") for t in _d(text).tags)
