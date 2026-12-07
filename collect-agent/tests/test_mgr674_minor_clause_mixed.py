"""מנהל 674 («הבא» 2 של 673): קטין + פסוקית רגילה. «אני בן 14, אבא ישלם מחר» כבר זוהה, אבל הצורה הקצרה — «בן 14, אבא
ישלם מחר» / «קטין, אבא ישלם» / «אבא ישלם מחר. בת 15» — זוהתה רק כהודעה שלמה ⇒ promise בלבד: בלי השהיה, בלי כרטיס
«קטין», והתזכורות ממשיכות לקטין (ר-6). עכשיו גיל/«קטין» כפסוקית שלמה ⇒ קטין, וההבטחה נשמרת משנית. הורה שכותב על
ילד («הבן שלי, בן 14, לומד אצלכם»), שלילה («לא בן 14»), גיל בוגר ויחידות זמן («בן 14 ימים») — לא קטין."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import detect


def _iv(t):
    return [i.value for i in detect(t)]


@pytest.mark.parametrize("text", [
    "בן 14, אבא ישלם מחר", "בת 15. אמא תשלם", "רק בן 13, אשלם מחר", "קטין, אבא ישלם", "קטינה. אמא תשלם מחר",
    "אבא ישלם מחר. בן 14", "אבא ישלם מחר, בת 15", "שלום, בן 14, אבא ישלם", "בן 16 בסך הכל, אין לי כסף",
    "אני בן14, אבא ישלם מחר", "אני עוד ילד, אבא ישלם", "אני עדיין ילדה, אמא תשלם מחר",
    "i am a minor, my mom will pay", "I am just a kid, dad will pay tomorrow",
])
def test_minor_clause_in_mixed_message(text):
    assert _iv(text)[0] == "minor"


@pytest.mark.parametrize("text", ["בן 14, אבא ישלם מחר", "אבא ישלם מחר. בן 14", "קטין, אבא ישלם"])
def test_promise_kept_as_secondary(text):
    assert "promise" in _iv(text)


@pytest.mark.parametrize("text", [
    # נעול: כבר זוהו לפני 674 — לא נשבר
    "אני בן 14, אבא ישלם מחר", "אני בת 15, אמא תשלם בשבוע הבא", "שילמתי כבר, אני בן 15", "אני ילד, מה הסכום?",
    "i'm 14, my dad will pay tomorrow", "בן 14", "אני רק בן 14, הסר",
])
def test_already_detected_unchanged(text):
    assert "minor" in _iv(text)


@pytest.mark.parametrize("text", [
    "הבן שלי, בן 14, לומד אצלכם. אשלם מחר",   # הורה שכותב על ילד
    "הבת שלי קטינה, אני אשלם",
    "יש לי בן 14, אשלם מחר", "הוא בן 14, אשלם מחר",
    "לא בן 14, אשלם מחר", "לא קטין, אשלם מחר", "אני לא קטין, אשלם מחר", "הלקוח קטין, אשלם מחר",
    "בן 14 ימים באיחור, אשלם מחר", "בת 15 שנה בעסק, אשלם מחר",
    "בן 40, אשלם מחר", "בן 18, אשלם מחר", "אני בן 40, אשלם מחר",
])
def test_no_false_minor(text):
    assert "minor" not in _iv(text)


def test_mixed_message_pauses_and_no_auto_reply(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())
    svc.sync()
    res = svc.inbound("sms", "050-1234567", "בן 14, אבא ישלם מחר")
    assert res["intent"] == "minor"
    c = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")
    assert (c["paused_reason"] or "").startswith("minor")
