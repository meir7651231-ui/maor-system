"""מבקר סבב 413 — מיילי-בעלים + יומן הפעולות (634/635) · תקיפת תיקון 412 (HHHHHH/IIIIII/JJJJJJ ✓).

בקרות (מחזיקות): (1) מייל דחוף לבעל העסק על קטין/מצוקה/משפטי/פטירה/אשפוז — **בלי** שם, טלפון, סכום או טקסט הלקוח,
רק קטגוריה + מונה + קישור; (2) פרטי היומן (audit.detail) אחרי שיחה עם קטין/מצוקה/זר — בלי טלפון/מייל/שם/תוכן
(היומן שמוצג לעובד/ת ב-/audit ובמסך «📜 יומן פעולות» = 200 אחרונות).

LLLLLL 🟠 · `app/conversation.py` → `RX[Intent.DISTRESS]` (התבניות המעוגנות
`^\\W*אני …במצוקה…\\W*$` ו-`^\\W*אני …בדיכאון`, מנהל 289):
«אני במצוקה» / «אני בדיכאון» לבד ⇒ מצוקה ✓, אבל **כל פתיח** שובר את הזיהוי — «שלום, אני בדיכאון», «היי אני
במצוקה», «דחוף אני במצוקה», «בבקשה אני במצוקה», «תעזרו לי אני במצוקה» ⇒ `unknown`: בלי השהיה, בלי כרטיס דחוף, בלי מייל
לבעל העסק — והתזכורות ממשיכות לאדם שכתב שהוא בדיכאון. אנשים במצוקה כמעט תמיד פותחים בברכה/«דחוף». (גם: עם LLM פעיל
ההודעה יוצאת לסיווג בחו״ל — הלקוח לא בהשהיה, כך ששער IIIIII לא חל.) הצעה: לאפשר פתיח קצר לפני «אני» (ברכה / «דחוף» /
«בבקשה» / «תעזרו לי», עד ~3 מילים) בשתי התבניות, תוך שמירה על «הצילו, עוד תזכורת?» כלא-מצוקה."""
import re
from dataclasses import replace
from datetime import timedelta

import pytest

from app.conversation import detect


def _trial(svc):
    svc.s = replace(svc.s, trial_start=(svc.clock().date() - timedelta(days=5)).isoformat())


def test_owner_urgent_mail_has_no_customer_details_control(svc, clock):
    svc.sync()
    for t in ("אני בן 15", "אני במצב נפשי קשה ואין לי כסף לאוכל", "עורך הדין שלי יפנה אליכם", "אבא שלי נפטר"):
        svc.inbound("sms", "050-1234567", t)
        clock.now += timedelta(hours=1)
    mails = [m for m in svc.sender.sent if m["channel"] == "email" and "פנייה דחופה" in (m.get("body") or "")]
    assert len(mails) == 4
    for m in mails:
        assert not re.search(r"דנה|כהן|05\d|972|1,?200|נפשי|בן 15|עורך|נפטר", m["body"] + (m.get("subject") or ""))


def test_audit_details_have_no_pii_control(svc, fake_gi):
    svc.sync()
    _trial(svc)
    for t in ("איך משלמים?", "אני בן 15", "הסר"):
        svc.inbound("sms", "050-1234567", t)
    svc.inbound("sms", "054-9999999", "מי אתם? תפסיקו")
    svc.set_hold(2, "minor", "הילד בן 14, האמא בטיפול")
    for r in svc.db.q("SELECT detail FROM audit"):
        assert not re.search(r"05\d|972|@|דנה|יוסי|כהן|לוי|בן 1[45]|הילד|תפסיקו", r["detail"] or "")


def test_bare_distress_detected_control():
    for t in ("אני במצוקה", "אני בדיכאון", "אני בדיכאון ולא מצליח לשלם"):
        assert [i.value for i in detect(t)] == ["distress"], t


@pytest.mark.parametrize("text", ["שלום, אני בדיכאון", "היי אני במצוקה", "דחוף אני במצוקה", "בבקשה אני במצוקה",
                                  "תעזרו לי אני במצוקה", "היי אני בדיכאון קשה"])
@pytest.mark.xfail(strict=True, reason="LLLLLL: פתיח («שלום», «דחוף», «היי») מבטל זיהוי מצוקה/דיכאון")
def test_distress_with_greeting_detected(text):
    assert "distress" in [i.value for i in detect(text)]


@pytest.mark.xfail(strict=True, reason="LLLLLL: «שלום, אני בדיכאון» ⇒ בלי השהיה ובלי מייל דחוף")
def test_greeting_distress_pauses_and_alerts(svc, fake_gi):
    svc.sync()
    _trial(svc)
    svc.inbound("sms", "050-1234567", "שלום, אני בדיכאון")
    paused = svc.db.one("SELECT paused_reason FROM customers WHERE id=1")["paused_reason"]
    mails = [m for m in svc.sender.sent if m["channel"] == "email" and "פנייה דחופה" in (m.get("body") or "")]
    assert paused and mails
