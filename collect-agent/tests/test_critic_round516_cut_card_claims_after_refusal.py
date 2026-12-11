"""מבקר סבב 516 · PPPPPPPPPP (תוקף את מנהל 775).

775 מוסיף לכרטיס «שליחה נקטעה באמצע» את הטענה «לפי הרישום של גבי, ברגע הקטיעה נמסר לספק: הודעת SMS (..) —
בלי אישור שיצא. זו ההודעה לחפש ביומן של הספק», לפי שורות ה«בדרך» שקיימות **ברגע יצירת הכרטיס**.

תרחיש (469/471 — קריאה איטית לספק): התזכורת ב-sending, הקריאה לספק נמשכת מעל CLAIM_STALE ⇒ _recover_stuck_sends
מסמן send_unknown ופותח את הכרטיס עם הטענה. ואז הספק עונה בסירוב (IntegrationError) ⇒ `_log_out_abort` מוחק את
שורת ה«בדרך» (גבי עכשיו **יודעת** שההודעה לא יצאה), 471 משאיר את התזכורת send_unknown — אבל הכרטיס הפתוח
ממשיך לטעון שההודעה נמסרה לספק ולשלוח את בעל העסק לחפש ביומן הספק הודעה שהספק סירב לה; שום דבר לא
מעדכן אותו. (לפני 775 הכרטיס אמר רק «ייתכן שיצאה» — עכשיו הוא טוען עובדה שגבי יודעת שהיא שגויה.)

מצופה: סירוב של הספק אחרי שנפתח כרטיס הקטיעה ⇒ הכרטיס לא ממשיך לטעון «נמסר לספק» (מעודכן ל«הספק סירב — לא
יצאה» או נסגר בהתאם), כפי ש-469 מטפל בכרטיס כשהשליחה חזרה בהצלחה.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from app.integrations.base import IntegrationError

PENDING = "out_pending"


@pytest.mark.xfail(strict=True, reason="PPPPPPPPPP: כרטיס «נקטעה» ממשיך לטעון «נמסר לספק» אחרי שהספק סירב")
def test_cut_card_stops_claiming_handoff_after_provider_refusal(svc, clock):
    svc.sync()
    rid = svc.plan()[0]
    svc.approve(rid, confirm_open=True)
    real = svc.sender.send
    state = {"recovered": False}

    def slow_then_refuse(msg):
        if not state["recovered"]:
            state["recovered"] = True
            # הקריאה לספק נמשכת מעל CLAIM_STALE — ריצה אחרת משחזרת את התזכורת התקועה
            svc._recover_stuck_sends(clock.now + timedelta(minutes=31))
        raise IntegrationError("כל הספקים נכשלו")

    svc.sender.send = slow_then_refuse
    try:
        svc.dispatch()
    finally:
        svc.sender.send = real
    assert state["recovered"]
    assert svc._reminder(rid)["status"] == "send_unknown"            # 471: לא חוזרת לשליחה אוטומטית
    assert svc.db.q("SELECT id FROM messages WHERE direction=?", (PENDING,)) == []   # גבי יודעת: לא יצאה
    card = svc.db.one("SELECT body, needs_owner FROM messages WHERE message_id=? AND intent='send_unknown'",
                      (f"sendunk:{rid}",))
    assert card is not None
    assert not (card["needs_owner"] and "נמסר לספק" in card["body"]), card["body"]
