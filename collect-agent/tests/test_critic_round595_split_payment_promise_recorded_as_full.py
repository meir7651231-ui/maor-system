"""critic סבב 595 · RRRRRRRRRRRRR 🟡 (גבי מנוע) — פיצול תשלום עם מועד לחלק הראשון נרשם כהבטחה מלאה.

הכוונה המוצהרת (mgr251/mgr260): «חלק עכשיו והשאר בחודש הבא» = בקשת פריסה (plan_request ⇒ כרטיס),
ו«אשלם חצי ב-15, ואת השאר ב-30» לא מקבע תאריך. אבל כשהלקוח *מצהיר* (לא שואל) — «מחר אעביר 300 שקל
ואת השאר בחודש הבא», «אשלם חצי מחר ואת היתרה בדצמבר», «היום אעביר 500 והשאר אחרי המשכורת»,
«I'll pay 100 tomorrow and the rest later» — המנוע מחזיר promise נקי עם תאריך החלק הראשון, escalate=none.
מקצה לקצה (אומת, SMS): needs_owner=0, השהיה promise:until=10.11, תקציר «התחייב/ה לשלם עד יום שני 9.11»
וטיוטה «רשמנו שהתשלום צפוי עד 9.11» — כלומר הסדר פריסה חד-צדדי אושר בלי בעל העסק, ובחלוף 9.11
התזכורות חוזרות על מלוא היתרה בניגוד למה שהלקוח הודיע.
בקרה: «can I pay part now and the rest next month?» ⇒ plan_request + needs_owner=1; «אשלם מחר» ⇒ promise.

נסגר (גבי backend 24.12, הוראת Grok): חלק (סכום קטן מהיתרה / חצי / חלק) + היתרה במועד שאינו בסמכות הסוכן — רחוק
מ-max_defer_days, עמום או חסר ⇒ בקשת פריסה + כרטיס (`declared_split`), אותו מסלול כמו צורת השאלה. פיצול שכולו
בתוך max_defer_days עם מועד מפורש («אשלם חצי ביום שלישי ואת השאר בשבוע הבא», בקרת מבקר 664) נשאר הבטחה לתאריך החלק
הראשון. לא נוגע: טענת תשלום + יתרה (847), פשרה «אם תוותרו על השאר» (757), סכום חלקי בלי אזכור היתרה (760).
"""
from datetime import date

import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


SPLIT = ["מחר אעביר 300 שקל ואת השאר בחודש הבא", "אשלם חצי מחר ואת היתרה בדצמבר",
         "היום אעביר 500 והשאר אחרי המשכורת", "I'll pay 100 tomorrow and the rest later"]


@pytest.mark.parametrize("t", SPLIT)
def test_declared_split_is_not_full_promise(t):
    d = _d(t)
    assert d.escalate != Escalation.NONE and d.intent != Intent.PROMISE, (d.intent, d.escalate, d.promise_date)


def test_inbound_split_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "מחר אעביר 300 שקל ואת השאר בחודש הבא")
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and out["intent"] != "promise", (dict(row), out["intent"])


def test_controls():
    assert _d("can I pay part now and the rest next month?").intent == Intent.PLAN_REQUEST
    d = _d("אשלם מחר")
    assert d.intent == Intent.PROMISE and d.escalate == Escalation.NONE


MORE_SPLIT = ["אשלם 300 מחר ואת היתרה אחרי החגים", "אשלם חלק השבוע והשאר כשאוכל",
              "אשלם 400 ביום חמישי, את היתר בינואר", "I will send 300 tomorrow, the balance next month",
              "אשלם חצי ב-15, ואת השאר ב-30"]
# כבר בקשת פריסה לפי הכללים הקיימים («חצי היום ו…השאר», מנהל 251) — נעול כאן שהתיקון לא שינה אותם
ALREADY_PLAN = ["אעביר חצי היום ואת השאר בעוד חודשיים", "I'll pay half today and the remainder in January"]


@pytest.mark.parametrize("t", ALREADY_PLAN)
def test_half_now_rest_later_was_and_stays_plan_request(t):
    d = _d(t)
    assert d.intent == Intent.PLAN_REQUEST and d.escalate != Escalation.NONE and d.promise_date is None


@pytest.mark.parametrize("t", MORE_SPLIT)
def test_more_declared_splits_reach_owner_as_plan_request(t):
    d = _d(t)
    assert d.intent == Intent.PLAN_REQUEST and d.escalate != Escalation.NONE, (d.intent, d.escalate, d.tags)
    assert "declared_split" in d.tags and d.promise_date is None and not d.auto_send
    assert "לא רשמתי הבטחה" in d.owner_summary


NEAR = [("אשלם חצי ביום שלישי ואת השאר בשבוע הבא", date(2026, 11, 10)),   # בקרת מבקר 664
        # שני החלקים בתוך יומיים. מנהל 1033 (מבקר 845): מועד ההבטחה = החלק הראשון (מחר, 9.11), כמו בשורה שמעל —
        # היה 10.11 (מחרתיים בלע את מחר)
        ("אשלם חצי מחר ואת השאר מחרתיים", date(2026, 11, 9))]


@pytest.mark.parametrize("t,until", NEAR)
def test_split_fully_inside_defer_window_stays_promise(t, until):
    d = _d(t)
    assert d.intent == Intent.PROMISE and d.promise_date == until and "declared_split" not in d.tags, (d.intent, d.tags)


NOT_SPLIT = ["אשלם 500 היום", "אשלם 1000 אם תוותרו על השאר", "שילמתי 600 ואת השאר אשלם ב-20.11",
             "I paid 600 and will pay the rest tomorrow", "אשלם את היתרה מחר", "I'll pay the rest tomorrow",
             "אשלם 300 מחר ואת השאר לא אשלם"]


@pytest.mark.parametrize("t", NOT_SPLIT)
def test_not_a_declared_split(t):
    assert "declared_split" not in _d(t).tags


def test_inbound_split_pauses_as_plan_request_without_promise_release(svc):
    """מקצה לקצה: ההשהיה היא של בקשת פריסה (בלי שחרור אוטומטי בתאריך החלק הראשון) והכרטיס אומר שלא נרשמה הבטחה."""
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "אשלם חצי מחר ואת היתרה בדצמבר")
    cust = svc.db.one("SELECT paused_reason FROM customers WHERE phone LIKE '%1234567'")
    assert out["intent"] == "plan_request" and "declared_split" in out["tags"]
    assert (cust["paused_reason"] or "").startswith("plan_request") and "until=" not in (cust["paused_reason"] or "")
    assert not svc.db.q("SELECT 1 FROM audit WHERE action='promise_said'")
