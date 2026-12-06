"""מבקר סבב 430 · בסיס `c3486131` (סבב עשור 420–429).

✓ אימות: EEEEEEE ✓ (מנהל 660, «🔁 שלח שוב») · NNNNNNN ✓ (מנוע, «לא חייבת אותה» / «1003 לא נכונה»).
FFFFFFF / GGGGGGG — עדיין פתוחים.

OOOOOOO 🟠 [בעלים: backend] · `app/inbox.py` → `ConversationInbox._reopen_send_error`: «🔁 שלח שוב» בודק רק
שלא **יצאה** תשובה חדשה יותר — לא שהלקוחה **כתבה** משהו חדש. במסלול הרגיל הודעה חדשה מהלקוחה מחליפה טיוטה
מאושרת (`superseded`, `system:customer_replied`); טיוטה שנכשלה בשליחה (`rejected`) לא מוחלפת, ובשליחה החוזרת
יוצא קישור תשלום של 1,200 ₪ ללקוחה שבינתיים כתבה «כבר העביר בהעברה בנקאית» (הטיוטה החדשה ממתינה לבעל העסק).
הצעה: לסרב לשליחה חוזרת אם יש הודעה נכנסת מהלקוח אחרי יצירת הטיוטה (כמו `system:customer_replied`).

PPPPPPP 🟡 [בעלים: מנוע AI] · `app/conversation.py` → `RX[Intent.DISPUTE]` (התבנית החדשה של NNNNNNN):
זיהוי-יתר. «אני לא חייבת אותה **עכשיו/עדיין/היום** …» = עיתוי, לא מחלוקת; «הקוד 123456 לא נכון» = קוד, לא מספר
מסמך. התוצאה: הלקוחה מסומנת `disputed=1` (הגבייה נעצרת, הכרטיס אומר «מחלוקת»), וב«…, אשלם בסוף החודש» ההבטחה
לא נרשמת כהבטחה. הצעה: אחרי «אותה/אותו» — לא תואר-זמן (עכשיו|עדיין|היום|כרגע|עד); מספר מסמך — לא אחרי «קוד/סיסמה».
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.channels import sent_mark, sent_since
from app.conversation import detect
from tests.test_mgr660_send_error_resend import _failed, api  # noqa: F401 — fixture

TIMING = ["אני לא חייבת אותה עכשיו, אשלם בסוף החודש",
          "אני לא חייבת אותה עדיין, המועד עוד לא הגיע",
          "הקוד 123456 לא נכון, שלחו שוב קישור"]


@pytest.mark.parametrize("text", ["אני לא חייבת אותה", "1003 לא נכונה", "אני לא חייבת אותה בכלל"])
def test_nnnnnnn_fix_holds_control(text):
    assert "dispute" in [i.value for i in detect(text)]


@pytest.mark.xfail(strict=True, reason="PPPPPPP — עיתוי / קוד מזוהים כמחלוקת")
@pytest.mark.parametrize("text", TIMING)
def test_timing_or_code_is_not_dispute(text):
    assert "dispute" not in [i.value for i in detect(text)]


@pytest.mark.xfail(strict=True, reason="PPPPPPP — לקוחה שהבטיחה מסומנת במחלוקת")
def test_timing_promise_not_marked_disputed(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    svc.inbound("sms", "050-1234567", TIMING[0])
    assert not svc.db.one("SELECT disputed FROM customers WHERE id=1")["disputed"]


def test_resend_without_new_message_still_works_control(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    st["down"] = False
    mark = sent_mark(svc.sender.sent)
    assert api.post(f"/conversation/drafts/{did}/approve", json={}).status_code == 200
    assert len(sent_since(svc.sender.sent, mark)) == 1


@pytest.mark.xfail(strict=True, reason="OOOOOOO — שליחה חוזרת אחרי הודעה חדשה מהלקוחה")
def test_resend_refused_after_customer_wrote_again(api, svc, clock):  # noqa: F811
    did, st = _failed(api, svc, clock)
    svc.inbound("sms", "050-1234567", "עזבו, הבעל שלי כבר העביר בהעברה בנקאית אתמול")
    st["down"] = False
    mark = sent_mark(svc.sender.sent)
    api.post(f"/conversation/drafts/{did}/approve", json={})
    assert sent_since(svc.sender.sent, mark) == []
