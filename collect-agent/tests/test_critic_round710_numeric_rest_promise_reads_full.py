"""מבקר 710 (CCCCCCCCCCCCCCCCCC 🟠): הבטחה ליתרה לפי סכום / בלי פועל ⇒ «שילמתי» נרשם 1,200 מלא.
חוב 1,200 ₪. 847/904 קבעו ש-«שילמתי, את השאר אשלם מחר», «שילמתי, היתרה תגיע בשבוע הבא», «I paid, I'll pay the
remaining 300 tomorrow» ⇒ partial + rest_promised. אבל כשהיתרה נקובה כסכום («ה-300 האחרונים / הנותרים», «the last /
other 300», «300 אשלם») או בלי פועל («השאר בסוף החודש») — ההודעה נקראת כתשלום מלא: «שילמתי, ה-300 האחרונים בשבוע
הבא», «שילמתי, את ה-300 הנותרים אשלם מחר», «שילמתי, 300 אשלם בשבוע הבא», «I paid, the last 300 next week», «I paid,
will send the other 300 on Sunday», «שילמתי, השאר בסוף החודש» ⇒ «ששילם/ה 1,200 ₪. התזכורות הושהו» — הלקוח אמר
במפורש שחסר, והתזכורות מושהות על חוב שלא שולם.
בקרות: «שילמתי, את השאר אשלם מחר» / «שילמתי, היתרה תגיע בשבוע הבא» / «I paid, I'll pay the remaining 300 tomorrow»
⇒ partial + rest_promised.
"""
import pytest

from app.conversation import respond
from evals.harness import build_ctx


def _d(text):
    return respond(text, build_ctx({"total": 120000, "name": "דנה כהן"}))


def _pre(d):
    return (d.owner_summary or "").split("ההודעה:")[0]


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCCC: הבטחה ליתרה נקובה ⇒ 1,200 מלא")
@pytest.mark.parametrize("text", ["שילמתי, ה-300 האחרונים בשבוע הבא", "שילמתי, את ה-300 הנותרים אשלם מחר",
                                  "שילמתי, 300 אשלם בשבוע הבא", "I paid, the last 300 next week",
                                  "I paid, will send the other 300 on Sunday", "שילמתי, השאר בסוף החודש"])
def test_rest_promise_not_full(text):
    d = _d(text)
    assert "partial" in d.tags and "1,200 ₪. התזכורות הושהו" not in _pre(d)


@pytest.mark.parametrize("text", ["שילמתי, את השאר אשלם מחר", "שילמתי, היתרה תגיע בשבוע הבא",
                                  "I paid, I'll pay the remaining 300 tomorrow"])
def test_control_rest_promised(text):
    d = _d(text)
    assert "partial" in d.tags and "rest_promised" in d.tags


@pytest.mark.xfail(strict=True, reason="CCCCCCCCCCCCCCCCCC: מקצה לקצה")
def test_end_to_end(svc):
    svc.sync()
    out = svc.inbound("sms", "050-1234567", "שילמתי, את ה-300 הנותרים אשלם מחר")
    assert "1,200 ₪. התזכורות הושהו" not in (out.get("owner_summary") or "").split("ההודעה:")[0]
