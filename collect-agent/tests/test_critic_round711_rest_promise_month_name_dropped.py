"""מבקר 711 (DDDDDDDDDDDDDDDDDD 🟡): הבטחה ליתרה בשם-חודש ⇒ ההבטחה נבלעת בלי זכר.
חוב 1,200 ₪. «שילמתי 600, את השאר אשלם בשבוע הבא» ⇒ rest_promised + «התחייב/ה לשלם את היתרה עד 15.11»;
«… בחודש הבא» ⇒ rest_promise_over_limit + «מעל 14 הימים שמותר לי לאשר לבד»; והבטחה עצמאית «אשלם בפברואר» ⇒
vague_date. אבל «שילמתי 600, את השאר אשלם בפברואר / בדצמבר / בינואר», «I paid 600, will pay the rest in February» ⇒
רק partial — בלי rest_promised / over_limit / vague_date ובלי אזכור בסיכום: בעל העסק לא יודע שהלקוח התחייב (ולמועד
רחוק מהמותר), והתזכורות חוזרות ב-15.11 כאילו לא נאמר דבר.
בקרות: «… בשבוע הבא» ⇒ rest_promised; «… בחודש הבא» ⇒ rest_promise_over_limit; «אשלם בפברואר» ⇒ vague_date.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx

_SIGNAL = {"rest_promised", "rest_promise_over_limit", "vague_date"}


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDDDD: הבטחה ליתרה בשם-חודש נבלעת")
@pytest.mark.parametrize("text", ["שילמתי 600, את השאר אשלם בפברואר", "שילמתי 600, את השאר אשלם בדצמבר",
                                  "שילמתי 600, את השאר אשלם בינואר", "I paid 600, will pay the rest in February"])
def test_month_name_rest_promise_flagged(text):
    assert _SIGNAL & set(_d(text).tags)


@pytest.mark.parametrize("text,tag", [("שילמתי 600, את השאר אשלם בשבוע הבא", "rest_promised"),
                                      ("שילמתי 600, את השאר אשלם בחודש הבא", "rest_promise_over_limit"),
                                      ("אשלם בפברואר", "vague_date")])
def test_control(text, tag):
    assert tag in _d(text).tags


@pytest.mark.xfail(strict=True, reason="DDDDDDDDDDDDDDDDDD: מקצה לקצה")
def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי 600, את השאר אשלם בפברואר")
    assert _SIGNAL & set(out.get("tags") or [])
