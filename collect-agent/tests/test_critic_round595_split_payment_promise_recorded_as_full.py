"""critic סבב 595 · RRRRRRRRRRRRR 🟡 (גבי מנוע) — פיצול תשלום עם מועד לחלק הראשון נרשם כהבטחה מלאה.

הכוונה המוצהרת (mgr251/mgr260): «חלק עכשיו והשאר בחודש הבא» = בקשת פריסה (plan_request ⇒ כרטיס),
ו«אשלם חצי ב-15, ואת השאר ב-30» לא מקבע תאריך. אבל כשהלקוח *מצהיר* (לא שואל) — «מחר אעביר 300 שקל
ואת השאר בחודש הבא», «אשלם חצי מחר ואת היתרה בדצמבר», «היום אעביר 500 והשאר אחרי המשכורת»,
«I'll pay 100 tomorrow and the rest later» — המנוע מחזיר promise נקי עם תאריך החלק הראשון, escalate=none.
מקצה לקצה (אומת, SMS): needs_owner=0, השהיה promise:until=10.11, תקציר «התחייב/ה לשלם עד יום שני 9.11»
וטיוטה «רשמנו שהתשלום צפוי עד 9.11» — כלומר הסדר פריסה חד-צדדי אושר בלי בעל העסק, ובחלוף 9.11
התזכורות חוזרות על מלוא היתרה בניגוד למה שהלקוח הודיע.
בקרה: «can I pay part now and the rest next month?» ⇒ plan_request + needs_owner=1; «אשלם מחר» ⇒ promise.
"""
import pytest

from app.conversation import Escalation, Intent, respond
from evals.harness import build_ctx


def _d(t):
    return respond(t, build_ctx({"total": 120000, "name": "דנה כהן"}))


SPLIT = ["מחר אעביר 300 שקל ואת השאר בחודש הבא", "אשלם חצי מחר ואת היתרה בדצמבר",
         "היום אעביר 500 והשאר אחרי המשכורת", "I'll pay 100 tomorrow and the rest later"]


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRR: פיצול מוצהר ⇒ promise מלא בלי בעל העסק")
@pytest.mark.parametrize("t", SPLIT)
def test_declared_split_is_not_full_promise(t):
    d = _d(t)
    assert d.escalate != Escalation.NONE and d.intent != Intent.PROMISE, (d.intent, d.escalate, d.promise_date)


@pytest.mark.xfail(strict=True, reason="RRRRRRRRRRRRR: מקצה לקצה — needs_owner=0, השהיית הבטחה מלאה")
def test_inbound_split_reaches_owner(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "מחר אעביר 300 שקל ואת השאר בחודש הבא")
    row = svc.db.one("SELECT needs_owner FROM messages WHERE direction='in'")
    assert row["needs_owner"] == 1 and out["intent"] != "promise", (dict(row), out["intent"])


def test_controls():
    assert _d("can I pay part now and the rest next month?").intent == Intent.PLAN_REQUEST
    d = _d("אשלם מחר")
    assert d.intent == Intent.PROMISE and d.escalate == Escalation.NONE
