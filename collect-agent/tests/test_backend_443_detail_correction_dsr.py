"""backend · מבקר 443 · ZZZZZZZ (🟡) — הכרעת ראש צוות 8.12: בקשה לתקן פרט **מסוים** = בקשת תיקון (סעיף 14).

היה: רק «תעדכנו את הפרטים שלי» הכללי נרשם; «הכתובת שלי אצלכם לא נכונה, תתקנו» לא נכנס למרשם ⇒ מועד 30 הימים לא רץ
ואין התראה. עכשיו: פרט (כתובת/טלפון/שם/מייל/ת״ז) + «שלי»/«my» + פועל תיקון/עדכון או «לא נכון/שגוי» ⇒ correction.
הרישום תלוי רק ב-`dsr.detect` (inbox, לא ב-intent של המנוע) — כך שהסיווג של גבי מנוע ל-YYYYYYY (תיקון פרטים ולא
מחלוקת) לא משנה את הרישום, מלבד «מספר שגוי» (זר — לא נרשם, critic 165).
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app import dsr

ADDR = "הכתובת שלי אצלכם לא נכונה, תתקנו"


def _rows(svc):
    return svc.db.q("SELECT customer_id, kind, received_at, due_at, status FROM dsr ORDER BY id")


@pytest.mark.parametrize("text", [ADDR, "המספר טלפון שלי אצלכם שגוי, תעדכנו",
                                  "please update my email address in your system"])
def test_inbound_detail_correction_opens_dsr_with_30_day_clock(svc, text):
    svc.sync()
    svc.inbound("sms", "972501234567", text)
    rows = _rows(svc)
    assert [(r["customer_id"], r["kind"], r["status"]) for r in rows] == [(1, "correction", "open")]
    got = datetime.fromisoformat(rows[0]["received_at"])
    due = datetime.fromisoformat(rows[0]["due_at"])
    assert due - got == timedelta(days=30)


def test_repeat_request_does_not_open_duplicate(svc):
    svc.sync()
    svc.inbound("sms", "972501234567", ADDR)
    svc.inbound("sms", "972501234567", "השם שלי מאוית לא נכון במערכת שלכם, תתקנו בבקשה")
    assert len(_rows(svc)) == 1


@pytest.mark.parametrize("text", [
    "הסכום לא נכון",                       # מחלוקת על החוב — לא תיקון פרטים
    "החשבונית שלי לא נכונה",
    "הכתובת שלכם לא נכונה",                 # הפרט של העסק, לא שלי
    "תעדכנו אותי במייל שלי",                # «תעדכנו אותי» = ספרו לי, לא תיקון
    "המייל שלי לא עובד",
    "אין צורך לתקן את הכתובת שלי",          # שלילה
    "I will update my address",              # הלקוח יעדכן בעצמו — לא בקשה
    "the amount is wrong",
    "זה לא המספר שלי",                      # מספר שגוי — מסלול אחר
])
def test_not_a_detail_correction(text):
    assert "correction" not in dsr.detect(text)


def test_wrong_person_message_not_registered_even_with_detail_words(svc):
    """critic 165 נשמר: זר («זה לא המספר שלי, הכתובת לא נכונה») ⇒ לא נפתחת בקשה בשם הלקוח."""
    svc.sync()
    svc.inbound("sms", "972501234567", "זה לא המספר שלי, אין לי קשר לדנה")
    assert _rows(svc) == []


@pytest.mark.parametrize("text", [ADDR, "המספר טלפון שלי אצלכם שגוי, תעדכנו"])
def test_engine_does_not_classify_detail_correction_as_wrong_person(text):
    """תיאום עם גבי מנוע (YYYYYYY): הרישום חסום רק כש-WRONG_PERSON בין הכוונות — תיקון פרט שלי ≠ מספר שגוי."""
    from app.conversation import Intent, detect
    assert Intent.WRONG_PERSON not in detect(text)
