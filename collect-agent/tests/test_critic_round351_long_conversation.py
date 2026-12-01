"""מבקר סבב 351: שיחה ארוכה עם לקוח (10+ הודעות) — עקביות מצב, תקרת bot_turns, הבטחה שמתקצרת.

נבדק [מאומת] (svc.inbound + אישור טיוטות):
  ✓ הבטחה ⇒ דחייה ⇒ «אפשר ב-3 תשלומים?» ⇒ «כן מתאים» ⇒ הסדר proposed (3×400, ממתין לבעל העסק) ⇒
    «שילמתי את הראשון» ⇒ awaiting_owner + השהיה paid_claim; כל ההמשך («בעצם לא שילמתי», «מתי התשלום הבא?»,
    «לדחות את השני?») ⇒ כרטיס לבעל העסק.
  ✓ מחלוקת באמצע ⇒ disputed=1, מכאן הכול לבעל העסק (גם בקשת פריסה ו«כן מתאים» — בלי הסדר אוטומטי);
    «תפסיקו» ⇒ opted_out, טיוטה שנוסחה לפני ⇒ לא נשלחת + כרטיס; «בעצם אני רוצה תזכורות» ⇒ כרטיס (אין חידוש אוטומטי).
  ✓ רוסית/ערבית ⇒ foreign_language (לבעל העסק); תקרת bot_turns=4 ⇒ מהחמישית הטיוטות needs_owner.
  ℹ️ «בעצם לא שילמתי עדיין» אחרי «שילמתי» ⇒ ההשהיה paid_claim נשארת עד שבעל העסק מטפל (שמרני).
  🟡 NNN · app/conversation.py → _decide (ענף «הבטחה בלי תאריך»: pause_until = today+3, State.AWAITING_DATE) —
    אחרי הבטחה מפורשת («אשלם בעוד 10 ימים» ⇒ promise:until=19.11), הודעת הרגעה בלי תאריך — «אשלם בקרוב»,
    «אני אשלם, אל דאגה», «אשלם אחרי החגים» (נובמבר) — **מקצרת** את ההשהיה ל-11.11 ושואלת שוב «עד איזה תאריך בערך?»:
    תזכורת יכולה לצאת 8 ימים לפני המועד שהלקוח התחייב אליו, דווקא אחרי שהרגיע.
    («אשלם מחר» = מועד חדש מפורש ⇒ קיצור לגיטימי; «תודה» ⇒ נשמר.)
"""
from __future__ import annotations

from datetime import timedelta

import pytest


def _promise_then(svc, clock, second):
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם בעוד 10 ימים")
    clock.now += timedelta(hours=1)
    svc.inbound("sms", "050-1234567", second)
    return svc.db.one("SELECT paused_reason FROM customers WHERE external_id='cl1'")["paused_reason"]


@pytest.mark.parametrize(("second", "expected"), [
    ("תודה", "promise:until=2026-11-19"), ("אשלם מחר", "promise:until=2026-11-10"),
])
def test_promise_followups_controls(svc, fake_gi, clock, second, expected):
    assert _promise_then(svc, clock, second) == expected


def test_bot_turns_cap_hands_to_owner(svc, fake_gi, clock):
    svc.sync()
    cid = svc.db.one("SELECT id FROM customers WHERE external_id='cl1'")["id"]
    for t in ["אשלם מחר", "אשלם מחרתיים", "אשלם ביום ראשון", "אשלם ביום שני", "אשלם ביום שלישי"]:
        clock.now += timedelta(hours=2)
        svc.inbound("sms", "050-1234567", t)
        for d in svc.db.q("SELECT id FROM drafts WHERE status='pending_approval'"):
            svc.inbox.approve_draft(d["id"])
    last = svc.db.one("SELECT status FROM drafts WHERE customer_id=? ORDER BY id DESC LIMIT 1", (cid,))["status"]
    assert last == "needs_owner"


@pytest.mark.parametrize("second", ["אשלם בקרוב", "אני אשלם, אל דאגה", "אשלם אחרי החגים"])
def test_vague_followup_keeps_existing_promise(svc, fake_gi, clock, second):
    # מנהל 549: תוקן — ההבטחה הקיימת נשמרת, בלי «עד איזה תאריך?» חוזר
    assert _promise_then(svc, clock, second) == "promise:until=2026-11-19"
    assert svc.db.one("SELECT state, pause_until FROM conversations")["pause_until"] == "2026-11-19"
    last = svc.db.one("SELECT body FROM drafts ORDER BY id DESC LIMIT 1")["body"]
    assert "עד איזה תאריך" not in last and "בתוקף" in last


def test_vague_followup_near_promise_still_asks(svc, fake_gi, clock):
    """מנהל 549: הבטחה קרובה (מחר) ⇒ הרגעה בלי תאריך — אין מה לשמור מעבר ל-3 ימים ⇒ ההתנהגות הקודמת."""
    svc.sync()
    svc.inbound("sms", "050-1234567", "אשלם מחר")
    clock.now += timedelta(hours=1)
    svc.inbound("sms", "050-1234567", "אשלם בקרוב")
    assert svc.db.one("SELECT state FROM conversations")["state"] == "awaiting_date"
